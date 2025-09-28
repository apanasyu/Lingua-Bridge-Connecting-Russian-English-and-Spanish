from __future__ import annotations

import os
import shutil
import subprocess
from typing import Iterable, List, Tuple
from app.config import ASSETS_AUDIO_DIR

VOICE_PREF = os.getenv("LB_TTS_LANG_PREF", "es").lower()  # e.g., 'es-mx', 'es-es', or 'es'


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _slugify(text: str) -> str:
    import unicodedata

    t = unicodedata.normalize("NFKD", text)
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    safe = []
    for ch in t:
        if ch.isalnum():
            safe.append(ch.lower())
        elif ch.isspace() or ch in ["-", "_"]:
            safe.append("_")
    return "".join(safe).strip("_")


def _pick_spanish_voice(engine) -> Tuple[str | None, str]:
    """Return (voice_id, debug_info). Prefers voices matching LB_TTS_LANG_PREF.

    On Windows SAPI5, voices expose .languages like [b'\x05es-mx'] or ['es-ES'].
    """
    debug = []
    try:
        voices = engine.getProperty("voices")
    except Exception as e:
        return None, f"pyttsx3 voices error: {e}"
    # Two-pass selection: exact/weighted match on preference first, then any 'es'
    def score_voice(v) -> int:
        name = (getattr(v, "name", "") or "").lower()
        idv = (getattr(v, "id", "") or "").lower()
        langs = getattr(v, "languages", []) or []
        lang_str = " ".join([(x.decode(errors='ignore') if isinstance(x, (bytes, bytearray)) else str(x)) for x in langs]).lower()
        s = 0
        if VOICE_PREF and VOICE_PREF in lang_str:
            s += 3
        if VOICE_PREF and VOICE_PREF in name:
            s += 2
        if "es" in lang_str:
            s += 2
        if "spanish" in name:
            s += 1
        if "es-" in idv or "spanish" in idv:
            s += 1
        return s

    best_id = None
    best_score = -1
    for v in voices:
        lang = None
        try:
            lang = getattr(v, "languages", None)
        except Exception:
            lang = None
        name = getattr(v, "name", "") or ""
        idv = getattr(v, "id", "") or ""
        debug.append(f"{name} | {idv} | {lang}")
        s = score_voice(v)
        if s > best_score:
            best_score = s
            best_id = idv
    return best_id if best_score > 0 else None, "; ".join(debug)


def _generate_with_espeak(words: Iterable[str], out_dir: str, overwrite: bool = False) -> Tuple[int, int, int, str]:
    """Fallback: use espeak-ng/espeak if available."""
    engine = shutil.which("espeak-ng") or shutil.which("espeak")
    if not engine:
        raise RuntimeError(
            "No Spanish TTS voice (SAPI5) and no espeak/espeak-ng found in PATH. "
            "Install a Spanish voice in Windows settings or install espeak-ng."
        )

    _ensure_dir(out_dir)
    generated = skipped = failed = 0
    for w in words:
        if not w:
            continue
        slug = _slugify(w)
        out_path = os.path.join(out_dir, f"{slug}.wav")
        if os.path.exists(out_path) and not overwrite:
            skipped += 1
            continue
        cmd = [engine, "-v", "es", "-w", out_path, w]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            generated += 1
        except Exception:
            failed += 1
    return generated, skipped, failed, f"engine={engine}"


def generate_audio_for_words(words: Iterable[str], out_dir: str = ASSETS_AUDIO_DIR, overwrite: bool = False) -> Tuple[int, int, int, str]:
    """
    Generate per-word audio files (Spanish TTS) using pyttsx3 (offline).
    Returns (generated, skipped, failed, debug_info).
    Files are saved as WAV: <slug>.wav
    """
    try:
        import pyttsx3  # type: ignore
    except Exception:
        # Fallback to espeak-ng if pyttsx3 missing
        return _generate_with_espeak(words, out_dir, overwrite)

    _ensure_dir(out_dir)
    engine = pyttsx3.init()
    voice_id, dbg = _pick_spanish_voice(engine)
    if not voice_id:
        # Fallback to espeak-ng/espeak
        return _generate_with_espeak(words, out_dir, overwrite)
    engine.setProperty("voice", voice_id)
    # Slightly slower rate improves clarity for single words
    try:
        rate = engine.getProperty("rate")
        engine.setProperty("rate", int(rate * 0.9))
    except Exception:
        pass

    generated = skipped = failed = 0
    tasks: List[Tuple[str, str]] = []
    for w in words:
        if not w:
            continue
        slug = _slugify(w)
        out_path = os.path.join(out_dir, f"{slug}.wav")
        if os.path.exists(out_path) and not overwrite:
            skipped += 1
            continue
        tasks.append((w, out_path))

    # Queue saves
    for word, out_path in tasks:
        try:
            engine.save_to_file(word, out_path)
            generated += 1
        except Exception:
            failed += 1

    # Execute
    if generated > 0:
        try:
            engine.runAndWait()
        except Exception:
            # If engine failed, mark all as failed
            failed += generated
            generated = 0

    return generated, skipped, failed, dbg
