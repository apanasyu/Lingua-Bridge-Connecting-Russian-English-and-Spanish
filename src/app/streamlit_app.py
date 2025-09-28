from __future__ import annotations

import os
import sys
from typing import List

import streamlit as st

# Ensure 'src' is on sys.path for absolute imports like 'app', 'core', 'games'
_HERE = os.path.dirname(__file__)
_SRC = os.path.abspath(os.path.join(_HERE, ".."))
if _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from app.config import APP_NAME, UI_LANG, NUM_STAGES, REVIEW_MIX_RATIO
from core.curriculum import load_words, split_by_stage
from core.models import Word
from core.scheduler import load_progress, select_review_items
from games import flash_match, pronounce_it, word_builder, quick_choice, sentence_puzzle
from app.learn import render_learn


def _get_strings():
    base = os.path.join(os.path.dirname(__file__), "..", "i18n")
    lang = (st.session_state.get("ui_lang") or UI_LANG or "en").lower()
    fname = "strings_ru.json" if lang.startswith("ru") else "strings_en.json"
    path = os.path.abspath(os.path.join(base, fname))
    import json
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _sidebar_controls(strings, stages_words: List[List[Word]]):
    st.sidebar.markdown(f"### {strings['ui_language']}")
    ui = st.sidebar.radio(" ", [strings['english'], strings['russian']], index=(0 if UI_LANG == 'en' else 1))
    st.session_state["ui_lang"] = 'en' if ui == strings['english'] else 'ru'

    st.sidebar.markdown(f"### {strings['stage']}")
    stage_idx = st.sidebar.slider(" ", min_value=1, max_value=NUM_STAGES, value=1, step=1)
    st.session_state["stage_idx"] = stage_idx

    review = st.sidebar.checkbox(strings['review_mode'], value=True)
    st.session_state["review_mode"] = review

    st.sidebar.markdown(f"### {strings['games']}")
    game = st.sidebar.radio(
        " ",
        [
            strings["flash_match"],
            strings["pronounce_it"],
            strings["word_builder"],
            strings["quick_choice"],
            strings["sentence_puzzle"],
        ],
    )
    st.session_state["game"] = game


def _stage_progress(strings, stage_words: List[Word]):
    st.markdown(f"### {strings['progress']}")
    st.caption(f"{strings['words_in_stage']}: {len(stage_words)}")


def _pick_playset(stage_words: List[Word], all_words: List[Word]) -> List[Word]:
    playset = list(stage_words)
    if st.session_state.get("review_mode"):
        prog = load_progress()
        k = max(1, int(len(stage_words) * REVIEW_MIX_RATIO))
        review_items = select_review_items(all_words, prog, k)
        # avoid duplicates
        seen = {w.spanish for w in playset}
        for w in review_items:
            if w.spanish not in seen:
                playset.append(w)
                seen.add(w.spanish)
    return playset


def main():
    st.set_page_config(page_title=APP_NAME, layout="wide")

    strings = _get_strings()
    st.title(strings["title"])

    # Load data
    words = load_words()
    stages_words = split_by_stage(words)

    # Sidebar controls
    _sidebar_controls(strings, stages_words)
    stage_idx = st.session_state.get("stage_idx", 1)
    stage_words = stages_words[stage_idx - 1] if 1 <= stage_idx <= len(stages_words) else []

    # Progress
    _stage_progress(strings, stage_words)

    # Tabs: Learn first, then Games
    tab_learn, tab_games = st.tabs([strings.get("learn_tab", "Learn"), strings.get("games", "Games")])

    with tab_learn:
        render_learn(strings, stage_words)

    with tab_games:
        # Prepare playset
        playset = _pick_playset(stage_words, words)
        # Route to mini-game
        game = st.session_state.get("game")
        if game == strings["flash_match"]:
            flash_match.play(playset)
        elif game == strings["pronounce_it"]:
            pronounce_it.play(playset)
        elif game == strings["word_builder"]:
            word_builder.play(playset)
        elif game == strings["quick_choice"]:
            quick_choice.play(playset)
        elif game == strings["sentence_puzzle"]:
            sentence_puzzle.play(playset)
        else:
            st.info("Select a game from the sidebar.")


if __name__ == "__main__":
    main()
