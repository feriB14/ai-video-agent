#!/usr/bin/env python3
"""buatvideo.py — form interaktif untuk trigger & unduh video dari GitHub Actions.

Pemakaian:
    python scripts/buatvideo.py                       # form interaktif
    python scripts/buatvideo.py "AI di 2025" 30       # cepat: topic + durasi
    python scripts/buatvideo.py --topic "..." -d 45 --style comic
    python scripts/buatvideo.py --run 50044074176     # unduh run tertentu
    python scripts/buatvideo.py --list                # lihat 10 run terakhir
"""
import argparse, json, os, re, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path

class C:
    RESET="\033[0m"; BOLD="\033[1m"; DIM="\033[2m"
    RED="\033[31m"; GREEN="\033[32m"; YELLOW="\033[33m"
    BLUE="\033[34m"; MAGENTA="\033[35m"; CYAN="\033[36m"

if not sys.stdout.isatty():
    for k in list(vars(C)):
        if not k.startswith("__"): setattr(C, k, "")

WORKFLOW = "render.yml"
ARTIFACT = "video"

def run(cmd):
    return subprocess.run(cmd, text=True, capture_output=True)

def check_gh():
    if shutil.which("gh") is None:
        sys.exit(f"{C.RED}gh CLI tidak ditemukan.{C.RESET} Install: pkg install gh")
    if run(["gh","auth","status"]).returncode != 0:
        sys.exit(f"{C.RED}Belum login gh.{C.RESET} Jalankan: gh auth login")

def storage_downloads() -> Path:
    base = Path(os.environ.get("HOME","~")).expanduser()
    p = base / "storage" / "downloads"
    if not p.exists():
        print(f"{C.YELLOW}⚠ {p} belum ada.{C.RESET}")
        print(f"  Jalankan dulu: {C.BOLD}termux-setup-storage{C.RESET} lalu izinkan popup.")
        alt = base / "Downloads"; alt.mkdir(parents=True, exist_ok=True)
        print(f"  Fallback ke: {alt}")
        return alt
    return p

def slugify(text, max_len=40):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text or "").strip("-").lower()
    return s[:max_len] or "video"

def latest_run_id():
    r = run(["gh","run","list","--workflow",WORKFLOW,"--limit","1",
             "--json","databaseId,status"])
    if r.returncode != 0: return None
    try:
        d = json.loads(r.stdout or "[]")
        return str(d[0]["databaseId"]) if d else None
    except Exception:
        return None

def trigger(topic, duration, style) -> str:
    baseline = latest_run_id()
    print(f"{C.CYAN}▶ Trigger workflow...{C.RESET}")
    r = run(["gh","workflow","run",WORKFLOW,
             "-f", f"topic={topic}",
             "-f", f"duration={str(duration)}",
             "-f", f"style={style}"])
    if r.returncode != 0:
        print(r.stderr); sys.exit(f"{C.RED}gagal trigger{C.RESET}")
    print(f"{C.DIM}  menunggu run baru terdaftar...{C.RESET}")
    for _ in range(20):
        time.sleep(1.5)
        cur = latest_run_id()
        if cur and cur != baseline:
            return cur
    sys.exit(f"{C.RED}run baru tidak muncul. Cek: gh run list{C.RESET}")

def watch(run_id):
    print(f"{C.CYAN}▶ Run ID: {run_id}{C.RESET}")
    print(f"{C.DIM}  gh run watch {run_id} --compact --exit-status{C.RESET}\n")
    rc = subprocess.run(["gh","run","watch",run_id,"--compact","--exit-status"]).returncode
    if rc != 0:
        print(f"\n{C.RED}✗ Run gagal.{C.RESET} Ambil log:")
        print(f"    gh run view {run_id} --log-failed")
        sys.exit(1)

def download(run_id, dst_dir: Path, name: str) -> Path:
    tmp = dst_dir / f"_tmp_{run_id}"
    if tmp.exists(): shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    print(f"{C.CYAN}⬇ Mengunduh artifact...{C.RESET}")
    r = run(["gh","run","download",run_id,"-n",ARTIFACT,"-D",str(tmp)])
    if r.returncode != 0:
        print(r.stderr); shutil.rmtree(tmp, ignore_errors=True)
        sys.exit(f"{C.RED}gagal unduh artifact{C.RESET}")
    src = tmp / "video.mp4"
    if not src.exists():
        cands = list(tmp.rglob("*.mp4"))
        if not cands:
            sys.exit(f"{C.RED}video.mp4 tidak ditemukan di artifact{C.RESET}")
        src = cands[0]
    dst = dst_dir / name
    if dst.exists():
        dst = dst_dir / f"{dst.stem}-{datetime.now().strftime('%H%M%S')}{dst.suffix}"
    shutil.move(str(src), str(dst))
    shutil.rmtree(tmp, ignore_errors=True)
    return dst

def media_scan(path: Path):
    if shutil.which("termux-media-scan"):
        run(["termux-media-scan", str(path)])
    else:
        run(["am","broadcast","-a","android.intent.action.MEDIA_SCANNER_SCAN_FILE",
             "-d", f"file://{path}"])

def open_file(path: Path):
    if shutil.which("termux-open"):
        subprocess.Popen(["termux-open", str(path)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def make_filename(topic):
    ts = datetime.now().strftime("%Y%m%d-%H%M")
    return f"{slugify(topic)}-{ts}.mp4"

def show_list(n=10):
    r = run(["gh","run","list","--workflow",WORKFLOW,"--limit",str(n),
             "--json","databaseId,status,conclusion,createdAt"])
    if r.returncode != 0: print(r.stderr); return
    data = json.loads(r.stdout or "[]")
    if not data: print("Belum ada run."); return
    print(f"{'ID':<14} {'STATUS':<12} {'CONCLUSION':<12} CREATED")
    for d in data:
        print(f"{d['databaseId']:<14} {d.get('status','?'):<12} "
              f"{(d.get('conclusion') or '—'):<12} {d.get('createdAt','')[:19]}")

def ask(prompt, default=""):
    suffix = f" [{default}]" if default else ""
    try: v = input(f"{prompt}{suffix}: ").strip()
    except (EOFError, KeyboardInterrupt): print(); sys.exit(1)
    return v or default

def form_interaktif() -> dict:
    print()
    print(f"{C.MAGENTA}{C.BOLD}╭─────────────────────────────────────────────╮{C.RESET}")
    print(f"{C.MAGENTA}{C.BOLD}│  🎬  AI Video Agent — Buat Video Baru       │{C.RESET}")
    print(f"{C.MAGENTA}{C.BOLD}╰─────────────────────────────────────────────╯{C.RESET}")
    print(f"{C.DIM}  Kosongkan untuk default. Ctrl+C untuk batal.{C.RESET}\n")

    while True:
        topic = ask("  📝 Judul topik")
        if topic: break
        print(f"  {C.RED}Judul tidak boleh kosong.{C.RESET}")

    duration = ask("  ⏱  Durasi (detik)", "30")
    if not duration.isdigit() or int(duration) < 5:
        print(f"  {C.YELLOW}Durasi tidak valid, pakai 30.{C.RESET}"); duration = "30"

    style = ask("  🎨 Style (comic/tech/edu)", "comic").lower()
    if style not in ("comic","tech","edu"): style = "comic"

    name_def = make_filename(topic)
    name = ask("  💾 Nama file", name_def)
    if not name.endswith(".mp4"): name += ".mp4"

    print(f"\n  {C.BOLD}Ringkasan:{C.RESET}")
    print(f"    Judul  : {topic}")
    print(f"    Durasi : {duration} detik")
    print(f"    Style  : {style}")
    print(f"    File   : {name}")
    ans = ask("\n  ▶ Jalankan? (Y/n)", "Y").lower()
    if ans not in ("","y","ya","yes"):
        print("  Dibatalkan."); sys.exit(0)

    return {"topic": topic, "duration": duration, "style": style, "name": name}

def main():
    p = argparse.ArgumentParser(description="Buat video AI (trigger + unduh otomatis)")
    p.add_argument("pos", nargs="*", help="[judul] [durasi]")
    p.add_argument("--topic")
    p.add_argument("-d","--duration", default="30")
    p.add_argument("--style", default="comic")
    p.add_argument("--name")
    p.add_argument("--run", help="Unduh run ID tertentu saja")
    p.add_argument("--list", action="store_true", help="Lihat daftar run")
    p.add_argument("--no-open", action="store_true")
    p.add_argument("--no-wait", action="store_true")
    args = p.parse_args()

    check_gh()

    if args.list:
        show_list(); return

    # positional: judul [durasi]
    if not args.topic and args.pos:
        args.topic = args.pos[0]
    if len(args.pos) >= 2 and args.pos[1].isdigit() and args.duration == "30":
        args.duration = args.pos[1]

    dl = storage_downloads()

    if args.run:
        name = args.name or f"{slugify(args.topic or 'video')}-{args.run}.mp4"
        if not name.endswith(".mp4"): name += ".mp4"
        dst = download(args.run, dl, name)
        media_scan(dst)
        print(f"{C.GREEN}✅ Tersimpan: {dst}{C.RESET}")
        if not args.no_open: open_file(dst)
        return

    if args.topic:
        cfg = {"topic": args.topic, "duration": str(args.duration),
               "style": args.style, "name": args.name or make_filename(args.topic)}
        if not cfg["name"].endswith(".mp4"): cfg["name"] += ".mp4"
    else:
        cfg = form_interaktif()

    print()
    run_id = trigger(cfg["topic"], cfg["duration"], cfg["style"])
    if args.no_wait:
        print(f"{C.GREEN}✅ Ter-trigger. Run ID: {run_id}{C.RESET}")
        print(f"   Pantau : gh run watch {run_id}")
        print(f"   Unduh  : python scripts/buatvideo.py --run {run_id}")
        return

    watch(run_id)
    dst = download(run_id, dl, cfg["name"])
    media_scan(dst)
    print(f"\n{C.GREEN}{C.BOLD}✅ Tersimpan: {dst}{C.RESET}")
    print(f"   📁 Folder : {dl}")
    if not args.no_open: open_file(dst)

if __name__ == "__main__":
    try: main()
    except KeyboardInterrupt:
        print(f"\n{C.YELLOW}Dibatalkan.{C.RESET}"); sys.exit(130)
