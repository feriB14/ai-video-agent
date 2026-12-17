import os, json, re, sys, requests

TOPIC    = os.environ.get("TOPIC", "AI di 2025")
DURATION = int(os.environ.get("DURATION", "30"))
STYLE    = os.environ.get("STYLE", "comic")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-latest")
GROQ_MODEL   = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")

PROMPT = f"""Kamu adalah sutradara motion graphic KOMIK vertikal 9:16 untuk edukasi.

Buat storyboard JSON untuk video komik motion graphic edukasi berdurasi ~{DURATION} detik
tentang: "{TOPIC}". Style: {STYLE} (komik modern, halftone, garis tebal, panel).

=== ATURAN ===
- 5 sampai 7 scene, total duration ≈ {DURATION} detik.
- Setiap scene pilih layout dari: splash, split-2, comic-grid, flow-3,
  timeline, stat-burst, compare, quote.
- 1-4 panel per scene. Panel type: character, icon, text-card, stat, image-card, scene-bg.
- Karakter: 1-3 karakter BERBEDA per project, sesuai topik.
  Setiap karakter punya: id (c1/c2/...), name, role, visual_prompt (English, deskriptif),
  emoji_fallback (1 emoji).
- Panel type "character" merujuk character_id. isi needs_ai_image: true.
- Panel type "scene-bg" (opsional) needs_ai_image: true jika perlu latar AI.
- Panel type lain: icon pakai field "icon" (emoji), text-card pakai "text",
  stat pakai "value" (angka) + "label", image-card pakai "text" + "image_prompt".
- Bubbles (balon kata) opsional: target = panel id, style = speech/thought/shout.
- Connections (panah) opsional: from/to = panel id, style = arrow/curve/dashed.
- Cues untuk sinkron narasi: trigger = kata/frasa yang akan diucapkan,
  action = pop/pulse/zoom/draw-arrow/counter/highlight, target = panel id.
- heading_font: pilih dari [Anton, Bebas Neue, Montserrat].
- body_font: pilih dari [Inter, Poppins, Playfair Display].
- bgm_mood: pilih dari [upbeat, calm, tech, mystery].
- palette_base: 2 hex warna sesuai topik.
- Field "vo" = narasi untuk TTS (1-2 kalimat Bahasa Indonesia natural, ~2.5 kata/detik).

Balas HANYA JSON valid, tanpa markdown.

=== SKEMA ===
{{
  "title": str, "angle": str, "target_audience": str, "hook_technique": str,
  "tone": str, "palette_base": [str, str], "comic_style": str,
  "heading_font": str, "body_font": str, "bgm_mood": str,
  "characters": [
    {{"id": "c1", "name": str, "role": str, "visual_prompt": str, "emoji_fallback": str}}
  ],
  "scenes": [
    {{
      "id": int, "duration": number, "layout": str,
      "vo": str, "palette": [str, str],
      "panels": [
        {{"id": "p1", "type": "character|icon|text-card|stat|image-card|scene-bg",
          "character_id": "c1", "icon": "💡", "text": str, "value": str, "label": str,
          "image_prompt": str, "needs_ai_image": bool}}
      ],
      "bubbles": [{{"target": "p1", "text": str, "style": "speech|thought|shout"}}],
      "connections": [{{"from": "p1", "to": "p2", "style": "arrow|curve|dashed"}}],
      "cues": [{{"trigger": str, "action": str, "target": "p1"}}]
    }}
  ]
}}
"""

def call_gemini():
    key = os.environ.get("GEMINI_API_KEY")
    if not key: raise RuntimeError("GEMINI_API_KEY belum di-set")
    r = requests.post(
        f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
        params={"key": key},
        json={"contents":[{"parts":[{"text": PROMPT}]}],
              "generationConfig":{"temperature":0.85, "responseMimeType":"application/json"}},
        timeout=120)
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]

def call_groq():
    key = os.environ.get("GROQ_API_KEY")
    if not key: raise RuntimeError("GROQ_API_KEY belum di-set")
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}"},
        json={"model": GROQ_MODEL,
              "messages":[{"role":"user","content": PROMPT}],
              "temperature":0.85,
              "response_format":{"type":"json_object"}},
        timeout=120)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]

def extract_json(raw: str):
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.M).strip()
    i, j = raw.find("{"), raw.rfind("}")
    if i == -1 or j == -1: raise ValueError("Tidak ada JSON dalam respons LLM")
    return json.loads(raw[i:j+1])

VALID_LAYOUTS = {"splash","split-2","comic-grid","flow-3","timeline","stat-burst","compare","quote"}
VALID_PANELS  = {"character","icon","text-card","stat","image-card","scene-bg"}
VALID_HEAD_F  = {"Anton","Bebas Neue","Montserrat"}
VALID_BODY_F  = {"Inter","Poppins","Playfair Display"}
VALID_MOOD    = {"upbeat","calm","tech","mystery"}

def normalize(data):
    scenes = data.get("scenes") or []
    if not scenes: raise ValueError("Storyboard tidak berisi scene")
    base = data.get("palette_base") or ["#0f172a","#f59e0b"]
    if not isinstance(base,list) or len(base)<2: base = ["#0f172a","#f59e0b"]
    data["palette_base"] = [str(base[0]), str(base[1])]

    total = sum(float(s.get("duration",0) or 0) for s in scenes) or 1.0
    scale = DURATION / total

    chars = data.get("characters") or []
    for i, c in enumerate(chars, 1):
        c["id"] = c.get("id") or f"c{i}"
        c.setdefault("name", f"Karakter {i}")
        c.setdefault("role", "narrator")
        c.setdefault("visual_prompt", c["name"])
        c.setdefault("emoji_fallback", "🧑")
    data["characters"] = chars

    for i, s in enumerate(scenes, 1):
        s["id"] = i
        s["duration"] = round(float(s.get("duration",1) or 1) * scale, 2)
        if s.get("layout") not in VALID_LAYOUTS: s["layout"] = "splash"
        s["body"] = s.get("vo") or s.get("body") or ""
        p = s.get("palette")
        if not isinstance(p,list) or len(p)<2: s["palette"] = list(data["palette_base"])
        else: s["palette"] = [str(p[0]), str(p[1])]

        panels = s.get("panels") or []
        if not panels:
            panels = [{"id":"p1","type":"text-card","text": s.get("title") or "Scene"}]
        for k, pnl in enumerate(panels, 1):
            pnl["id"] = pnl.get("id") or f"p{k}"
            if pnl.get("type") not in VALID_PANELS: pnl["type"] = "text-card"
            pnl.setdefault("needs_ai_image", pnl["type"] in ("character","scene-bg"))
        s["panels"] = panels

        for b in s.get("bubbles") or []:
            b.setdefault("style", "speech")
        for c in s.get("connections") or []:
            c.setdefault("style", "arrow")
        for cue in s.get("cues") or []:
            cue.setdefault("action", "pulse")
        s.setdefault("bubbles", [])
        s.setdefault("connections", [])
        s.setdefault("cues", [])

    data["scenes"] = scenes
    if data.get("heading_font") not in VALID_HEAD_F: data["heading_font"] = "Anton"
    if data.get("body_font")    not in VALID_BODY_F: data["body_font"]    = "Inter"
    if data.get("bgm_mood")     not in VALID_MOOD:   data["bgm_mood"]     = "calm"
    data.setdefault("title", TOPIC)
    data.setdefault("comic_style", "modern halftone comic")
    return data

def main():
    print(f"[storyboard] topic={TOPIC!r} duration={DURATION}s")
    raw, src = None, None
    try:
        raw = call_gemini(); src = "Gemini"
    except Exception as e:
        print(f"[storyboard] Gemini gagal: {e}")
        raw = call_groq(); src = "Groq"
    print(f"[storyboard] LLM: {src}")
    data = normalize(extract_json(raw))
    os.makedirs("public", exist_ok=True)
    with open("public/storyboard.json","w",encoding="utf-8") as f:
        json.dump(data,f,ensure_ascii=False,indent=2)
    total = sum(s["duration"] for s in data["scenes"])
    print(f"[storyboard] OK {len(data['scenes'])} scene {total:.1f}s chars={len(data['characters'])}")

if __name__ == "__main__":
    main()
