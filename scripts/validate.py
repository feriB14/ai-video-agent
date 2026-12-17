import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SB   = ROOT / "public" / "storyboard.json"
VM   = ROOT / "src" / "generated" / "voice-manifest.json"

def fail(m): print(f"[validate] FAIL: {m}"); sys.exit(1)

def main():
    if not SB.exists(): fail("storyboard.json tidak ada")
    if not VM.exists(): fail("voice-manifest.json tidak ada")
    sb = json.loads(SB.read_text(encoding="utf-8"))
    vm = json.loads(VM.read_text(encoding="utf-8"))
    scenes = sb.get("scenes") or []
    vscenes = vm.get("scenes") or []
    if not scenes: fail("scenes kosong")
    if len(vscenes) != len(scenes): fail(f"jumlah scene beda: {len(scenes)} vs {len(vscenes)}")
    for s in scenes:
        for k in ("id","layout","panels","palette","duration"):
            if k not in s: fail(f"scene {s.get('id')} tidak punya {k}")
        if not s["panels"]: fail(f"scene {s['id']} panels kosong")
    for v in vscenes:
        a = ROOT / "public" / v["audio"]
        if not a.exists(): fail(f"audio tidak ada: {a}")
    print(f"[validate] OK {len(scenes)} scene, {vm['totalDurationSec']}s, "
          f"chars={len(sb.get('characters') or [])}, mood={sb.get('bgm_mood')}")

if __name__ == "__main__":
    main()
