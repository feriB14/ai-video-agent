import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SB   = ROOT / "public" / "storyboard.json"
VM   = ROOT / "src" / "generated" / "voice-manifest.json"

def fail(msg):
    print(f"[validate] FAIL: {msg}"); sys.exit(1)

def main():
    if not SB.exists(): fail(f"{SB} tidak ada")
    if not VM.exists(): fail(f"{VM} tidak ada")
    sb = json.loads(SB.read_text(encoding="utf-8"))
    vm = json.loads(VM.read_text(encoding="utf-8"))

    scenes = sb.get("scenes") or []
    if not scenes: fail("storyboard.scenes kosong")

    vscenes = vm.get("scenes") or []
    if len(vscenes) != len(scenes):
        fail(f"jumlah scene beda: {len(scenes)} vs {len(vscenes)}")

    for s in scenes:
        for k in ("id", "title", "body", "image_prompt", "palette", "duration"):
            if k not in s: fail(f"scene {s.get('id')} tidak punya {k}")
        if not isinstance(s["palette"], list) or len(s["palette"]) < 2:
            fail(f"scene {s['id']} palette invalid")

    for v in vscenes:
        audio = ROOT / "public" / v["audio"]
        if not audio.exists(): fail(f"audio tidak ada: {audio}")
        if v["durationSec"] <= 0: fail(f"scene {v['id']} durationSec invalid")

    for s in scenes:
        img = ROOT / "public" / "images" / f"scene-{s['id']:02d}.png"
        if not img.exists():
            print(f"[validate] WARN gambar scene {s['id']} tidak ada (pakai palette)")

    print(f"[validate] OK {len(scenes)} scene, {vm['totalDurationSec']}s")

if __name__ == "__main__":
    main()
