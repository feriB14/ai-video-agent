import json, os, sys, time
from pathlib import Path
import requests

ROOT   = Path(__file__).resolve().parent.parent
SB     = ROOT / "public" / "storyboard.json"
IMG    = ROOT / "public" / "images"

HF_TOKEN     = os.environ.get("HF_TOKEN", "")
HF_MODEL     = os.environ.get("HF_IMAGE_MODEL", "black-forest-labs/FLUX.1-schnell")
HF_URLS      = [
    f"https://router.huggingface.co/hf-inference/models/{HF_MODEL}",
    f"https://api-inference.huggingface.co/models/{HF_MODEL}",
]
AI_HORDE_KEY = os.environ.get("AI_HORDE_KEY", "0000000000")
AI_HORDE_URL = "https://aihorde.net/api/v2/generate/async"
W, H = 1024, 576
TIMEOUT = 180

def placeholder(out_path: Path, palette):
    c0 = palette[0] if palette and len(palette) > 0 else "#0f172a"
    c1 = palette[1] if palette and len(palette) > 1 else "#1e293b"
    os.system(
        f'ffmpeg -y -loglevel error -f lavfi -i '
        f'"gradients=s={W}x{H}:c0={c0}:c1={c1}:x0=0:y0=0:x1={W}:y1={H}" '
        f'-frames:v 1 "{out_path}"')

def fetch_hf(prompt: str, out_path: Path) -> bool:
    if not HF_TOKEN: return False
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    payload = {"inputs": prompt, "parameters": {"width": W, "height": H}}
    for url in HF_URLS:
        for attempt in range(2):
            try:
                r = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT)
                if r.status_code == 200 and len(r.content) > 1024:
                    out_path.write_bytes(r.content); return True
                if r.status_code == 429:
                    time.sleep(5); continue
                print(f"  HF {url.split('//')[1].split('/')[0]} status={r.status_code}")
                break
            except Exception as e:
                print(f"  HF error: {e}")
    return False

def fetch_horde(prompt: str, out_path: Path) -> bool:
    headers = {"apikey": AI_HORDE_KEY, "Content-Type": "application/json"}
    payload = {"prompt": prompt,
               "params": {"width": W, "height": H, "steps": 20,
                          "cfg_scale": 7, "sampler_name": "k_euler"},
               "models": ["stable_diffusion"], "nsfw": False, "r2": True}
    try:
        r = requests.post(AI_HORDE_URL, headers=headers, json=payload, timeout=60)
        r.raise_for_status(); job_id = r.json()["id"]
    except Exception as e:
        print(f"  Horde submit error: {e}"); return False
    for _ in range(60):
        time.sleep(5)
        try:
            s = requests.get(f"https://aihorde.net/api/v2/generate/status/{job_id}",
                             headers={"apikey": AI_HORDE_KEY}, timeout=30)
            data = s.json()
            if data.get("done"):
                img = requests.get(data["generations"][0]["img"], timeout=60)
                if img.status_code == 200 and len(img.content) > 1024:
                    out_path.write_bytes(img.content); return True
                return False
        except Exception:
            continue
    return False

def main():
    if not SB.exists():
        print(f"[images] ERROR: {SB} belum ada"); sys.exit(1)
    sb = json.loads(SB.read_text(encoding="utf-8"))
    IMG.mkdir(parents=True, exist_ok=True)
    print(f"[images] scenes={len(sb['scenes'])} model={HF_MODEL}")
    hf = horde = ph = 0
    for s in sb["scenes"]:
        sid = s["id"]
        out = IMG / f"scene-{sid:02d}.png"
        prompt = (s.get("image_prompt") or s.get("title") or "abstract gradient").strip()
        if out.exists() and out.stat().st_size > 1024:
            print(f"[images] scene {sid:02d} skip (ada)"); hf += 1; continue
        print(f"[images] scene {sid:02d} → HF...")
        if fetch_hf(prompt, out):
            print(f"[images] scene {sid:02d} HF OK"); hf += 1
            time.sleep(1.2); continue
        print(f"[images] scene {sid:02d} → Horde...")
        if fetch_horde(prompt, out):
            print(f"[images] scene {sid:02d} Horde OK"); horde += 1; continue
        print(f"[images] scene {sid:02d} → placeholder")
        placeholder(out, s.get("palette", [])); ph += 1
    print(f"[images] selesai: HF={hf}, Horde={horde}, placeholder={ph}")

if __name__ == "__main__":
    main()
