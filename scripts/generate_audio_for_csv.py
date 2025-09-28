import os
import sys

# Make src importable
ROOT = os.path.dirname(os.path.dirname(__file__))
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

from core.curriculum import load_words
from tools.audio import generate_audio_for_words
from app.config import ASSETS_AUDIO_DIR


def main():
    words = load_words()
    spanish_words = [w.spanish for w in words if w.spanish]
    made, skipped, failed, dbg = generate_audio_for_words(spanish_words, out_dir=ASSETS_AUDIO_DIR)
    print(f"Generated: {made}, Skipped: {skipped}, Failed: {failed} → {ASSETS_AUDIO_DIR}")
    if failed > 0:
        print("Voice debug:", dbg)


if __name__ == "__main__":
    main()
