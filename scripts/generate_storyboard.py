import os, json, re, sys
import requests

TOPIC    = os.environ.get("TOPIC", "AI di 2025")
DURATION = int(os.environ.get("DURATION", "30"))
STYLE    = os.environ.get("STYLE", "tech")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

PROMPT = f"""Kamu adalah sutradara video motion graphic berpengalaman.

Ubah topik berikut menjadi storyboard lengkap untuk video motion graphic
berdurasi ~{DURATION} detik.

TOPIK: "{TOPIC}"
GAYA VISUAL: {STYLE}

=== PROSES BERPIKIR (internal, jangan ditulis di output) ===

1. BEDAH JUDUL: angle paling menarik, target audiens, "janji" utama video.
2. RANCANG HOOK (3 detik pertama): pilih satu teknik (pertanyaan mengejutkan,
   fakta kontra-intuitif, pernyataan provokatif, angka spesifik). Tulis
   nama tekniknya di hook_technique.
3. ALUR CERITA (5-8 scene):
   - Scene 1: role=hook
   - Scene 2-3: role=setup (konteks, mengapa penting)
   - Scene 4-5: role=point (1 ide per scene)
   - Scene 6-7: role=reveal (klimaks/twist/insight)
   - Terakhir: role=cta (kesan penutup)
4. NASKAH VO (field body): 1-2 kalimat Bahasa Indonesia natural, santai.
   Mudah diucapkan TTS: hindari singkatan aneh, tulis angka dengan kata.
   ~2.5 kata/detik, target total ≈ {DURATION} detik.
5. VISUAL: image_prompt Bahasa Inggris 15-25 kata, deskriptif (subjek,
   suasana, warna dominan, style). JANGAN minta teks di gambar.
6. KONSISTENSI: palette semua scene selaras dengan palette_base; transition
   bervariasi (fade | slide | zoom).

=== ATURAN TEKNIS ===
- Total duration semua scene ≈ {DURATION}
- Scene 1 durasi 2.5-4 detik (hook cepat)
- Balas HANYA JSON valid, tanpa markdown, tanpa penjelasan

=== SKEMA ===
{{
  "title": str,
  "angle": str,
  "target_audience": str,
  "hook_technique": str,
  "tone": str,
  "palette_base": [str, str],
  "style": str,
  "scenes": [
    {{
      "id": int,
      "role": "hook|setup|point|reveal|cta",
      "duration": number,
      "title": str,
      "body": str,
      "image_prompt": str,
      "palette": [str, str],
      "transition": "fade|slide|zoom"
    }}
  ]
}}
"""

def call_gemini():
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY belum di-set")
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
        params={"key": key},
        json={
            "contents": [{"parts": [{"text": PROMPT}]}],
            "generationConfig": {
                "temperature": 0.85,
                "responseMimeType": "application/json",
            },
        },
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]

def call_groq():
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY belum di-set")
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={
            "model": "llama-3.3-70b-versatile",
            "messages": [{"role": "user", "content": PROMPT}],
            "temperature": 0.85,
            "response_format": {"type": "json_object"},
        },
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

def extract_json(raw: str) -> dict:
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.M).strip()
    i, j = raw.find("{"), raw.rfind("}")
    if i == -1 or j == -1:
        raise ValueError("Tidak ada JSON dalam respons LLM")
    return json.loads(raw[i:j + 1])

def normalize(data: dict) -> dict:
    scenes = data.get("scenes") or []
    if not scenes:
        raise ValueError("Storyboard tidak berisi scene")

    base = data.get("palette_base") or ["#0f172a", "#1e293b"]
    if not isinstance(base, list) or len(base) < 2:
        base = ["#0f172a", "#1e293b"]

    total = sum(float(s.get("duration", 0) or 0) for s in scenes) or 1.0
    scale = DURATION / total

    for i, s in enumerate(scenes, start=1):
        s["id"] = i
        s["duration"] = round(float(s.get("duration", 1) or 1) * scale, 2)
        s.setdefault("role", "point")
        s.setdefault("title", f"Scene {i}")
        s.setdefault("body", "")
        s.setdefault("image_prompt", s["title"])
        p = s.get("palette")
        if not isinstance(p, list) or len(p) < 2:
            s["palette"] = list(base)
        else:
            s["palette"] = [str(p[0]), str(p[1])]
        if s.get("transition") not in ("fade", "slide", "zoom"):
            s["transition"] = "fade"

    data["scenes"] = scenes
    data.setdefault("title", TOPIC)
    data.setdefault("style", STYLE)
    data.setdefault("palette_base", list(base))
    return data

def main():
    print(f"[storyboard] topic={TOPIC!r} duration={DURATION}s style={STYLE!r}")
    raw = None
    try:
        raw = call_gemini()
        print("[storyboard] LLM: Gemini 2.0 Flash")
    except Exception as e:
        print(f"[storyboard] Gemini gagal: {e}")
        if os.environ.get("GROQ_API_KEY"):
            raw = call_groq()
            print("[storyboard] LLM: Groq (fallback)")
        else:
            sys.exit(1)

    data = normalize(extract_json(raw))
    os.makedirs("public", exist_ok=True)
    out = "public/storyboard.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    total = sum(s["duration"] for s in data["scenes"])
    print(f"[storyboard] OK → {out} ({len(data['scenes'])} scene, {total:.1f}s)")

if __name__ == "__main__":
    main()
