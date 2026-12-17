import json, os, re, sys, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
SB   = ROOT / "public" / "storyboard.json"
IMG  = ROOT / "public" / "images"

def sanitize(t):
    return re.sub(r"\s+","",t or "")

HF_TOKEN     = sanitize(os.environ.get("HF_TOKEN",""))
HF_MODEL     = os.environ.get("HF_IMAGE_MODEL","black-forest-labs/FLUX.1-schnell")
HF_URLS      = [
    f"https://router.huggingface.co/hf-inference/models/{HF_MODEL}",
    f"https://api-inference.huggingface.co/models/{HF_MODEL}",
]
AI_HORDE_KEY = sanitize(os.environ.get("AI_HORDE_KEY","")) or "0000000000"
AI_HORDE_URL = "https://aihorde.net/api/v2/generate/async"
W, H = 768, 768
TIMEOUT = 180

def make_gradient(out, palette):
    c0 = (palette or ["#0f172a"])[0]
    c1 = (palette or ["#0f172a","#1e293b"])[1] if len(palette or [])>1 else "#1e293b"
    os.system(f'ffmpeg -y -loglevel error -f lavfi -i "gradients=s={W}x{H}:c0={c0}:c1={c1}:x0=0:y0=0:x1={W}:y1={H}" -frames:v 1 "{out}"')

def fetch_hf(prompt, out):
    if not HF_TOKEN:
        print("  [HF] skip (token kosong)"); return False
    headers = {"Authorization": f"Bearer {HF_TOKEN}",
               "Content-Type": "application/json"}
    payload = {"inputs": prompt, "parameters": {"width": W, "height": H}}
    for url in HF_URLS:
        for attempt in range(2):
            try:
                r = requests.post(url, headers=headers, json=payload, timeout=TIMEOUT)
                if r.status_code == 200 and len(r.content) > 1024:
                    out.write_bytes(r.content); return True
                if r.status_code == 429:
                    time.sleep(5); continue
                print(f"  [HF] {url.split('//')[1].split('/')[0]} status={r.status_code} {r.text[:120]}")
                break
            except Exception as e:
                print(f"  [HF] error: {e}")
        continue
    return False

def fetch_horde(prompt, out):
    headers = {"apikey": AI_HORDE_KEY, "Content-Type": "application/json"}
    payload = {"prompt": prompt,
               "params": {"width": W, "height": H, "steps": 20,
                          "cfg_scale": 7, "sampler_name": "k_euler"},
               "models": ["stable_diffusion"], "nsfw": False, "r2": True}
    try:
        r = requests.post(AI_HORDE_URL, headers=headers, json=payload, timeout=60)
        r.raise_for_status(); jid = r.json()["id"]
    except Exception as e:
        print(f"  [Horde] submit error: {e}"); return False
    for _ in range(120):  # 10 menit
        time.sleep(5)
        try:
            s = requests.get(f"https://aihorde.net/api/v2/generate/status/{jid}",
                             headers={"apikey": AI_HORDE_KEY}, timeout=30)
            d = s.json()
            if d.get("done"):
                img = requests.get(d["generations"][0]["img"], timeout=60)
                if img.status_code == 200 and len(img.content) > 1024:
                    out.write_bytes(img.content); return True
                return False
        except Exception:
            continue
    return False

def try_fetch(prompt, out, palette):
    if out.exists() and out.stat().st_size > 1024:
        print(f"  sudah ada, skip"); return "skip"
    if fetch_hf(prompt, out): return "hf"
    if fetch_horde(prompt, out): return "horde"
    make_gradient(out, palette); return "placeholder"

def main():
    if not SB.exists(): print(f"[images] ERROR: {SB} belum ada"); sys.exit(1)
    sb = json.loads(SB.read_text(encoding="utf-8"))
    IMG.mkdir(parents=True, exist_ok=True)
    print(f"[images] HF_TOKEN={'YES' if HF_TOKEN else 'NO'} HORDE_KEY={'set' if AI_HORDE_KEY!='0000000000' else 'anon'}")

    # 1) Karakter dulu
    chars = sb.get("characters") or []
    stats = {"hf":0,"horde":0,"placeholder":0,"skip":0}
    for c in chars:
        out = IMG / f"char-{c['id']}.png"
        prompt = (c.get("visual_prompt") or c.get("name") or "character portrait").strip()
        print(f"[images] char-{c['id']} → {prompt[:60]}")
        res = try_fetch(prompt, out, sb.get("palette_base",[]))
        stats[res] = stats.get(res,0)+1
        print(f"  → {res}")
        if res in ("hf","horde"): time.sleep(1.2)

    # 2) Panel dengan needs_ai_image (non-character)
    for s in sb["scenes"]:
        for p in s.get("panels") or []:
            if not p.get("needs_ai_image"): continue
            if p.get("type") == "character": continue
            out = IMG / f"scene-{s['id']:02d}-panel-{p['id']}.png"
            prompt = (p.get("image_prompt") or p.get("text") or "abstract scene").strip()
            print(f"[images] scene {s['id']:02d} panel {p['id']} → {prompt[:60]}")
            res = try_fetch(prompt, out, s.get("palette", sb.get("palette_base",[])))
            stats[res] = stats.get(res,0)+1
            print(f"  → {res}")
            if res in ("hf","horde"): time.sleep(1.2)

    print(f"[images] selesai: {stats}")

if __name__ == "__main__":
    main()
