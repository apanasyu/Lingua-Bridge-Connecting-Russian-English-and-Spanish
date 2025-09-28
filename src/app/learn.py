from __future__ import annotations

import os
import unicodedata
from typing import List, Dict, Optional, Tuple

import streamlit as st

from core.models import Word
from app.config import ASSETS_AUDIO_DIR
from tools.audio import generate_audio_for_words


EXAMPLE_MAP: Dict[str, str] = {
    "y": "Manzana y naranja.",
    "o": "Té o café.",
    "en": "El libro está en la mesa.",
    "a": "Voy a casa.",
    "de": "La casa de Ana.",
    "con": "Juego con mi amigo.",
    "por": "Gracias por todo.",
    "para": "Es para ti.",
    "no": "No quiero eso.",
    "como": "Como pan.",
    "es": "Es bonito.",
    "lo": "Lo sé.",
    "se": "Se llama Ana.",
    "al": "Voy al parque.",
    "del": "Vengo del trabajo.",
    "un": "Tengo un perro.",
    "una": "Es una casa.",
    "los": "Los niños juegan.",
    "las": "Las flores son rojas.",
    "el": "El gato duerme.",
    "la": "La mesa es grande.",
    "le": "Le doy un regalo.",
    "su": "Su casa es grande.",
    "sus": "Sus amigos son amables.",
    "ya": "Ya voy.",
    "fue": "Fue a la escuela.",
    "más": "Quiero más agua.",
    "mas": "Quiero más agua.",
    "pero": "Quiero ir, pero no puedo.",
    "sí": "Sí, gracias.",
    "si": "Si llueve, no vamos.",
}


def simple_example(word: str) -> str:
    w = (word or "").strip()
    wl = w.lower()
    if wl in EXAMPLE_MAP:
        return EXAMPLE_MAP[wl]
    # Safe, simple fallback
    return f"Yo veo {w}."


def _slugify(text: str) -> str:
    t = unicodedata.normalize("NFKD", text)
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    safe = []
    for ch in t:
        if ch.isalnum():
            safe.append(ch.lower())
        elif ch.isspace() or ch in ["-", "_"]:
            safe.append("_")
    return "".join(safe).strip("_")


def _audio_candidates(spanish: str) -> List[str]:
    base = ASSETS_AUDIO_DIR
    stems = [spanish, _slugify(spanish)]
    stems = [s for s in stems if s]
    exts = [".mp3", ".wav", ".ogg", ".m4a"]
    candidates = []
    for stem in stems:
        for ext in exts:
            candidates.append(os.path.join(base, f"{stem}{ext}"))
    return candidates


def _find_audio(spanish: str) -> Optional[Tuple[str, str]]:
    cache: Dict[str, Optional[Tuple[str, str]]] = st.session_state.setdefault("learn_audio_cache", {})
    if spanish in cache:
        return cache[spanish]
    for path in _audio_candidates(spanish):
        if os.path.exists(path):
            # Guess MIME from extension
            ext = os.path.splitext(path)[1].lower()
            mime = {
                ".mp3": "audio/mp3",
                ".wav": "audio/wav",
                ".ogg": "audio/ogg",
                ".m4a": "audio/mp4",
            }.get(ext, "audio/mpeg")
            cache[spanish] = (path, mime)
            return cache[spanish]
    cache[spanish] = None
    return None


def render_learn(strings, stage_words: List[Word]) -> None:
    st.subheader(strings.get("learn_title", "Learn: Stage Words"))
    st.caption(strings.get("learn_desc", "Browse words with pronunciation and simple examples."))

    # Generate audio button for current stage
    gen_col1, gen_col2 = st.columns([1, 3])
    if gen_col1.button(strings.get("learn_generate_audio", "Generate audio for this stage")):
        try:
            words = [w.spanish for w in stage_words]
            made, skipped, failed, dbg = generate_audio_for_words(words)
            # Clear cached audio lookups so new files are detected immediately
            st.session_state["learn_audio_cache"] = {}
            st.success(strings.get("learn_audio_summary", "Audio summary:") + f" generated={made}, skipped={skipped}, failed={failed} → {ASSETS_AUDIO_DIR}")
            if failed > 0:
                st.info("Voice debug: " + dbg)
        except Exception as e:
            st.error(f"{strings.get('learn_audio_error', 'Audio error')}: {e}")
    else:
        # Provide a quick manual refresh if files were added externally
        if gen_col2.button(strings.get("learn_audio_refresh", "Refresh audio")):
            st.session_state["learn_audio_cache"] = {}

    # Cache examples per session
    examples = st.session_state.setdefault("learn_examples", {})

    # Header row
    # Show columns exactly as in CSV, plus Example and Audio
    h1, h2, h3, h4, h5, h6, h7, h8 = st.columns([1, 2, 2, 2, 2, 3, 2, 2])
    h1.markdown("**Rank**")
    h2.markdown("**Spanish**")
    h3.markdown("**Pronunciation**")
    h4.markdown("**English**")
    h5.markdown("**RussianPronunciation**")
    h6.markdown("**RussianTranslation**")
    h7.markdown(f"**{strings.get('learn_example_col', 'Example')}**")
    h8.markdown(f"**{strings.get('learn_audio_col', 'Audio')}**")

    for w in stage_words:
        ex = examples.get(w.spanish)
        if not ex:
            ex = simple_example(w.spanish)
            examples[w.spanish] = ex

        c1, c2, c3, c4, c5, c6, c7, c8 = st.columns([1, 2, 2, 2, 2, 3, 2, 2])
        c1.write(w.rank)
        c2.write(w.spanish)
        c3.write(w.spanish_pron or "")
        c4.write(w.english)
        c5.write(w.russian_pron or "")
        c6.write(w.russian)
        c7.write(ex)

        audio_info = _find_audio(w.spanish)
        play_key = f"learn_play_{w.spanish}"
        if audio_info:
            path, mime = audio_info
            if c8.button(strings.get("learn_play", "Play"), key=play_key):
                try:
                    with open(path, "rb") as f:
                        data = f.read()
                    c8.audio(data, format=mime)
                except Exception as e:
                    c8.error(f"{strings.get('learn_audio_error', 'Audio error')}: {e}")
        else:
            c8.caption(strings.get("learn_audio_missing", "No audio"))
