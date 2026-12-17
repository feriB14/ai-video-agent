import asyncio, json, os, re, subprocess, sys
from pathlib import Path
import edge_tts

VOICE          = os.environ.get("TTS_VOICE", "id-ID-ArdiNeural")
FALLBACK_VOICE = os.environ.get("TTS_FALLBACK_VOICE", "id-ID-GadisNeural")
MAX_RETRIES    = 3
RETRY_DELAYS   = [2, 4, 8]

ROOT          = Path(__file__).resolve().parent.parent
SB_PATH       = ROOT / "public" / "storyboard.json"
AUDIO_DIR     = ROOT / "public" / "audio"
GEN_DIR       = ROOT / "src" / "generated"
MANIFEST_PATH = GEN_DIR / "voice-manifest.json"

def ffprobe_duration(path: str) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path], text=True)
    return float(out.strip())

def silence_audio(out_path: str, seconds: float = 1.0) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
         "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{seconds:.2f}",
         "-q:a", "9", "-acodec", "libmp3lame", out_path], check=True)

def ticks_to_ms(ticks: int) -> int:
    return int(round(ticks / 10_000))

def group_boundaries(boundaries, max_words=6, max_chars=48):
    caps, buf_text, buf_start, buf_end = [], [], None, None
    def flush():
        nonlocal buf_text, buf_start, buf_end
        if not buf_text: return
        caps.append({"startMs": buf_start, "endMs": buf_end,
                     "text": " ".join(buf_text).strip()})
        buf_text, buf_start, buf_end = [], None, None
    for b in boundaries:
        text = (b.get("text") or "").strip()
        if not text: continue
        start = ticks_to_ms(b["offset"])
        end = start + ticks_to_ms(b["duration"])
        cand = " ".join(buf_text + [text])
        if buf_text and (len(buf_text) >= max_words or len(cand) > max_chars):
            flush()
        if buf_start is None: buf_start = start
        buf_text.append(text); buf_end = end
        if re.search(r"[.!?]$", text): flush()
    flush()
    return caps

def estimate_captions_from_text(text: str, duration_sec: float):
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    if not sentences:
        sentences = [text.strip()] if text.strip() else []
    total = sum(len(s) for s in sentences) or 1
    caps, cursor = [], 0
    for s in sentences:
        dur_ms = int(round((len(s) / total) * duration_sec * 1000))
        caps.append({"startMs": cursor, "endMs": cursor + dur_ms, "text": s})
        cursor += dur_ms
    return caps

async def synth_edge(text, voice, out_path):
    communicate = edge_tts.Communicate(text, voice, boundary="WordBoundary")
    audio_chunks, boundaries = [], []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio": audio_chunks.append(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            boundaries.append({"offset": chunk["offset"],
                               "duration": chunk["duration"],
                               "text": chunk["text"]})
    with open(out_path, "wb") as f:
        for c in audio_chunks: f.write(c)
    dur = ffprobe_duration(out_path)
    caps = group_boundaries(boundaries) or estimate_captions_from_text(text, dur)
    return dur, caps

def synth_gtts(text, out_path):
    from gtts import gTTS
    gTTS(text=text, lang="id", slow=False).save(out_path)
    dur = ffprobe_duration(out_path)
    return dur, estimate_captions_from_text(text, dur)

async def synth_scene(scene):
    sid = scene["id"]
    text = (scene.get("body") or "").strip()
    out_path = AUDIO_DIR / f"scene-{sid:02d}.mp3"

    for attempt in range(MAX_RETRIES):
        voice = VOICE if attempt < MAX_RETRIES - 1 else FALLBACK_VOICE
        try:
            dur, caps = await synth_edge(text, voice, str(out_path))
            print(f"[voice] scene {sid:02d} edge-tts({voice}) {dur:.2f}s {len(caps)} caps")
            return {"id": sid, "audio": f"audio/scene-{sid:02d}.mp3",
                    "durationSec": dur, "captions": caps, "source": "edge"}
        except Exception as e:
            wait = RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)]
            print(f"[voice] scene {sid:02d} edge gagal ({e}), tunggu {wait}s")
            await asyncio.sleep(wait)

    try:
        dur, caps = synth_gtts(text, str(out_path))
        print(f"[voice] scene {sid:02d} gTTS {dur:.2f}s")
        return {"id": sid, "audio": f"audio/scene-{sid:02d}.mp3",
                "durationSec": dur, "captions": caps, "source": "gtts"}
    except Exception as e:
        print(f"[voice] scene {sid:02d} gTTS gagal: {e}")

    dur = float(scene.get("duration") or 1.0)
    silence_audio(str(out_path), seconds=dur)
    print(f"[voice] scene {sid:02d} silence fallback {dur:.2f}s")
    return {"id": sid, "audio": f"audio/scene-{sid:02d}.mp3",
            "durationSec": dur, "captions": [], "source": "silence"}

async def main():
    if not SB_PATH.exists():
        print(f"[voice] ERROR: {SB_PATH} belum ada"); sys.exit(1)
    sb = json.loads(SB_PATH.read_text(encoding="utf-8"))
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    GEN_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[voice] voice={VOICE} scenes={len(sb['scenes'])}")

    sem = asyncio.Semaphore(3)
    async def worker(scene):
        async with sem: return await synth_scene(scene)
    results = await asyncio.gather(*(worker(s) for s in sb["scenes"]))

    total = sum(r["durationSec"] for r in results)
    MANIFEST_PATH.write_text(json.dumps(
        {"scenes": results, "totalDurationSec": round(total, 2)},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[voice] manifest → {MANIFEST_PATH} ({total:.2f}s)")

if __name__ == "__main__":
    asyncio.run(main())
