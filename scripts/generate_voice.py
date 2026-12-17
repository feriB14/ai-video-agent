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
BGM_DIR       = ROOT / "public" / "bgm"
GEN_DIR       = ROOT / "src" / "generated"
MANIFEST_PATH = GEN_DIR / "voice-manifest.json"

MOOD_CHORDS = {
    "upbeat":  [261.63, 329.63, 392.00, 523.25],
    "calm":    [220.00, 261.63, 329.63, 392.00],
    "tech":    [293.66, 369.99, 440.00, 554.37],
    "mystery": [146.83, 174.61, 220.00, 261.63],
}

def ffprobe_duration(path):
    out = subprocess.check_output(
        ["ffprobe","-v","error","-show_entries","format=duration",
         "-of","default=nw=1:nk=1", path], text=True)
    return float(out.strip())

def silence_audio(out_path, seconds=1.0):
    subprocess.run(
        ["ffmpeg","-y","-loglevel","error","-f","lavfi",
         "-i","anullsrc=r=44100:cl=stereo","-t",f"{seconds:.2f}",
         "-q:a","9","-acodec","libmp3lame", out_path], check=True)

def generate_bgm(mood: str, out_path: str, duration_sec: float):
    freqs = MOOD_CHORDS.get(mood, MOOD_CHORDS["calm"])
    n = len(freqs)
    d = max(duration_sec + 1, 5)
    inputs = []
    for f in freqs:
        inputs += ["-f","lavfi","-i",f"sine=f={f}:d={d:.2f}"]
    mix = "".join(f"[{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0"
    fc = f"{mix},volume=0.14,afade=t=in:st=0:d=2,afade=t=out:st={max(0,d-3):.2f}:d=3"
    cmd = ["ffmpeg","-y","-loglevel","error", *inputs,
           "-filter_complex", fc, "-c:a","libmp3lame","-q:a","9", out_path]
    subprocess.run(cmd, check=True)
    print(f"[bgm] mood={mood} dur={d:.1f}s → {out_path}")

def ticks_to_ms(t): return int(round(t / 10_000))

def group_boundaries(boundaries, max_words=6, max_chars=48):
    caps, bt, bs, be = [], [], None, None
    def flush():
        nonlocal bt, bs, be
        if not bt: return
        caps.append({"startMs":bs,"endMs":be,"text":" ".join(bt).strip()})
        bt, bs, be = [], None, None
    for b in boundaries:
        text = (b.get("text") or "").strip()
        if not text: continue
        start = ticks_to_ms(b["offset"]); end = start + ticks_to_ms(b["duration"])
        cand = " ".join(bt + [text])
        if bt and (len(bt) >= max_words or len(cand) > max_chars): flush()
        if bs is None: bs = start
        bt.append(text); be = end
        if re.search(r"[.!?]$", text): flush()
    flush(); return caps

def estimate_captions(text, dur):
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()] or ([text] if text.strip() else [])
    tot = sum(len(s) for s in sents) or 1
    caps, cur = [], 0
    for s in sents:
        d = int(round((len(s)/tot)*dur*1000))
        caps.append({"startMs":cur,"endMs":cur+d,"text":s}); cur += d
    return caps

async def synth_edge(text, voice, out_path):
    comm = edge_tts.Communicate(text, voice, boundary="WordBoundary")
    audio, bounds = [], []
    async for c in comm.stream():
        if c["type"] == "audio": audio.append(c["data"])
        elif c["type"] == "WordBoundary":
            bounds.append({"offset":c["offset"],"duration":c["duration"],"text":c["text"]})
    with open(out_path,"wb") as f:
        for ch in audio: f.write(ch)
    dur = ffprobe_duration(out_path)
    return dur, (group_boundaries(bounds) or estimate_captions(text, dur))

def synth_gtts(text, out_path):
    from gtts import gTTS
    gTTS(text=text, lang="id").save(out_path)
    dur = ffprobe_duration(out_path)
    return dur, estimate_captions(text, dur)

async def synth_scene(scene):
    sid = scene["id"]
    text = (scene.get("body") or scene.get("vo") or "").strip()
    out = AUDIO_DIR / f"scene-{sid:02d}.mp3"
    for attempt in range(MAX_RETRIES):
        voice = VOICE if attempt < MAX_RETRIES - 1 else FALLBACK_VOICE
        try:
            dur, caps = await synth_edge(text, voice, str(out))
            print(f"[voice] scene {sid:02d} edge({voice}) {dur:.2f}s")
            return {"id":sid,"audio":f"audio/scene-{sid:02d}.mp3","durationSec":dur,"captions":caps,"source":"edge"}
        except Exception as e:
            await asyncio.sleep(RETRY_DELAYS[min(attempt,len(RETRY_DELAYS)-1)])
    try:
        dur, caps = synth_gtts(text, str(out))
        print(f"[voice] scene {sid:02d} gTTS {dur:.2f}s")
        return {"id":sid,"audio":f"audio/scene-{sid:02d}.mp3","durationSec":dur,"captions":caps,"source":"gtts"}
    except Exception:
        dur = float(scene.get("duration") or 1.0)
        silence_audio(str(out), dur)
        print(f"[voice] scene {sid:02d} silence {dur:.2f}s")
        return {"id":sid,"audio":f"audio/scene-{sid:02d}.mp3","durationSec":dur,"captions":[],"source":"silence"}

async def main():
    if not SB_PATH.exists(): print(f"[voice] ERROR: {SB_PATH} belum ada"); sys.exit(1)
    sb = json.loads(SB_PATH.read_text(encoding="utf-8"))
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    BGM_DIR.mkdir(parents=True, exist_ok=True)
    GEN_DIR.mkdir(parents=True, exist_ok=True)
    print(f"[voice] voice={VOICE} scenes={len(sb['scenes'])}")
    sem = asyncio.Semaphore(3)
    async def worker(s):
        async with sem: return await synth_scene(s)
    results = await asyncio.gather(*(worker(s) for s in sb["scenes"]))
    total = sum(r["durationSec"] for r in results)
    MANIFEST_PATH.write_text(json.dumps(
        {"scenes":results,"totalDurationSec":round(total,2)}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print(f"[voice] manifest → {MANIFEST_PATH} ({total:.2f}s)")
    mood = sb.get("bgm_mood", "calm")
    try:
        generate_bgm(mood, str(BGM_DIR / "loop.mp3"), total)
    except Exception as e:
        print(f"[bgm] GAGAL: {e}")

if __name__ == "__main__":
    asyncio.run(main())
