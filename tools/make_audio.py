"""Generate narration audio with Kokoro (open-source, Apache-2.0) for every block that lacks it.

Usage:
  python build.py                                  # writes _site/narration-needed.json
  python tools/make_audio.py [--budget-minutes 330] [--prune]

Audio goes to assets/audio/<id>.mp3 (mono, 24 kHz, 40 kbps). Existing files are never redone.
--prune deletes audio files no page uses any more (old versions of edited paragraphs).
The GitHub workflow "Generate narration" runs this after every content change.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from narration import SPEED, VOICE  # noqa: E402

AUDIO = ROOT / "assets" / "audio"
MODEL_DIR = Path(os.environ.get("KOKORO_DIR", Path.home() / ".cache" / "kokoro"))
FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}


def fetch_model():
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        dest = MODEL_DIR / name
        if not dest.exists():
            print("downloading", name, flush=True)
            urllib.request.urlretrieve(url, dest)
    return MODEL_DIR / "kokoro-v1.0.onnx", MODEL_DIR / "voices-v1.0.bin"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget-minutes", type=float, default=0, help="stop after this long (0 = no limit)")
    ap.add_argument("--prune", action="store_true")
    args = ap.parse_args()

    needed = json.loads((ROOT / "_site" / "narration-needed.json").read_text(encoding="utf-8"))
    AUDIO.mkdir(parents=True, exist_ok=True)
    have = {p.stem for p in AUDIO.glob("*.mp3")}
    if args.prune:
        for stale in have - set(needed):
            (AUDIO / f"{stale}.mp3").unlink()
        print("pruned", len(have - set(needed)), flush=True)
    todo = [(k, v) for k, v in needed.items() if k not in have]
    print(f"{len(needed)} blocks, {len(todo)} need audio", flush=True)
    if not todo:
        (ROOT / ".narration-remaining").write_text("0")
        return

    import soundfile as sf
    from kokoro_onnx import Kokoro
    model, voices = fetch_model()
    kokoro = Kokoro(str(model), str(voices))
    start, done = time.time(), 0
    for aid, text in todo:
        if args.budget_minutes and time.time() - start > args.budget_minutes * 60:
            break
        samples, rate = kokoro.create(text, voice=VOICE, speed=SPEED, lang="en-us")
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            sf.write(tmp.name, samples, rate)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp.name, "-ac", "1", "-ar", "24000",
                        "-b:a", "40k", str(AUDIO / f"{aid}.mp3")], check=True)
        os.unlink(tmp.name)
        done += 1
        if done % 25 == 0:
            print(f"  {done}/{len(todo)} in {(time.time() - start) / 60:.1f} min", flush=True)
    remaining = len(todo) - done
    (ROOT / ".narration-remaining").write_text(str(remaining))
    print(f"generated {done}, remaining {remaining}", flush=True)


if __name__ == "__main__":
    main()
