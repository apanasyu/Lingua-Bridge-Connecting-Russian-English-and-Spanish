from __future__ import annotations

import os
import json
import random
from typing import List
import unicodedata

import streamlit as st

from core.models import Word
from core.scheduler import load_progress, record_result, save_progress
from app.config import UI_LANG


def _get_strings():
    # Prefer session-selected UI language, fallback to env/default
    lang = (st.session_state.get("ui_lang") or UI_LANG or "en").lower()
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "i18n"))
    fname = "strings_ru.json" if lang.startswith("ru") else "strings_en.json"
    path = os.path.join(base, fname)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        # Minimal fallbacks
        return {
            "flash_match": "Flash Match",
            "flash_match_tagline": "Match Spanish → Russian → English",
            "flash_match_howto_title": "How to Play",
            "flash_match_howto": (
                "Goal: pick the correct Russian and English translations for the shown Spanish word.\n\n"
                "- You’ll see a Spanish word at the top.\n"
                "- Choose its Russian translation and English translation from the options.\n"
                "- Click 'Check' to see if both choices are correct.\n"
                "- Your results update progress and drive review scheduling."
            ),
        }


def _init_state():
    ss = st.session_state
    ss.setdefault("flash_round", 0)
    ss.setdefault("flash_score_total", 0)
    ss.setdefault("flash_score_correct", 0)
    ss.setdefault("flash_checked", False)
    # placeholders for current round
    ss.setdefault("flash_target_spanish", None)
    ss.setdefault("flash_target_pron", None)
    ss.setdefault("flash_correct_ru", None)
    ss.setdefault("flash_correct_en", None)
    ss.setdefault("flash_options_pairs", [])  # list of (en, ru)
    ss.setdefault("flash_validated", False)
    ss.setdefault("flash_validation_error", "")


def _new_round(words: List[Word]):
    ss = st.session_state
    # Choose a target that has both EN and RU
    candidates = [w for w in words if _norm(w.english) and _norm(w.russian)]
    if not candidates:
        ss.flash_validation_error = "No words with both English and Russian translations."
        return
    target = random.choice(candidates)

    # Build 3 distractor pairs (EN, RU) from other words
    others = [w for w in candidates if _norm(w.spanish) != _norm(target.spanish)]
    random.shuffle(others)
    pairs = [(target.english, target.russian)]
    seen = {(_norm(target.english), _norm(target.russian))}
    for w in others:
        key = (_norm(w.english), _norm(w.russian))
        if key in seen:
            continue
        pairs.append((w.english, w.russian))
        seen.add(key)
        if len(pairs) == 4:
            break
    # If fewer than 4 unique pairs exist, pad by sampling (still unique if possible)
    if len(pairs) < 4 and others:
        for w in others:
            key = (_norm(w.english), _norm(w.russian))
            if key in seen:
                continue
            pairs.append((w.english, w.russian))
            seen.add(key)
            if len(pairs) == 4:
                break
    random.shuffle(pairs)

    # Save state
    ss.flash_round += 1
    ss.flash_score_total += 1  # count words shown
    ss.flash_checked = False
    ss.flash_target_spanish = target.spanish
    ss.flash_target_pron = target.spanish_pron
    ss.flash_correct_ru = target.russian
    ss.flash_correct_en = target.english
    ss.flash_options_pairs = pairs

    # Reset prior selection by using round-suffixed key
    ss[f"flash_pair_{ss.flash_round}"] = _format_pair(*pairs[0]) if pairs else ""


def _preflight_validate(words: List[Word]) -> tuple[bool, str]:
    """Run a few iterations to ensure correct pair appears among options."""
    if not words:
        return False, "Empty word list."
    valids = [w for w in words if _norm(w.english) and _norm(w.russian)]
    if not valids:
        return False, "No words with both English and Russian translations."
    import random as _r
    for _ in range(min(50, len(valids))):
        t = _r.choice(valids)
        others = [w for w in valids if _norm(w.spanish) != _norm(t.spanish)]
        _r.shuffle(others)
        pairs = [(t.english, t.russian)]
        seen = {(_norm(t.english), _norm(t.russian))}
        for w in others:
            key = (_norm(w.english), _norm(w.russian))
            if key in seen:
                continue
            pairs.append((w.english, w.russian))
            seen.add(key)
            if len(pairs) == 4:
                break
        labels = [_format_pair(en, ru) for en, ru in pairs]
        correct_label = _format_pair(t.english, t.russian)
        if not any(_norm(lbl) == _norm(correct_label) for lbl in labels):
            return False, f"Preflight PAIR missing for {repr(t.spanish)}"
    return True, ""


def _norm(s: str | None) -> str:
    if s is None:
        return ""
    # Normalize unicode, trim whitespace, lowercase for robust equality
    return unicodedata.normalize("NFC", str(s)).strip().lower()


def _format_pair(en: str | None, ru: str | None) -> str:
    en = en or ""
    ru = ru or ""
    return f"{en} | {ru}"


def _validate_state() -> tuple[bool, str]:
    """Sanity checks for current round; returns (ok, message)."""
    ss = st.session_state
    if not ss.flash_target_spanish:
        return False, "No active target word."
    if not ss.flash_options_pairs:
        return False, "Options (pairs) not generated."
    if ss.flash_correct_ru is None or ss.flash_correct_en is None:
        return False, "Correct answers not set."
    correct_label = _format_pair(ss.flash_correct_en, ss.flash_correct_ru)
    ok_pair = any(_norm(_format_pair(en, ru)) == _norm(correct_label) for en, ru in ss.flash_options_pairs)
    if not ok_pair:
        return False, (
            f"PAIR mismatch: correct={repr(correct_label)} not in options="
            f"{repr([_format_pair(en, ru) for en, ru in ss.flash_options_pairs])}"
        )
    return True, ""


def play(words: List[Word]) -> None:
    strings = _get_strings()
    _init_state()

    st.subheader(strings.get("flash_match", "Flash Match"))
    st.caption(strings.get("flash_match_tagline", "Match Spanish → Russian → English"))

    with st.expander(strings.get("flash_match_howto_title", "How to Play"), expanded=False):
        st.markdown(strings.get("flash_match_howto", ""))

    if not words:
        st.info("No words available.")
        return

    # One-time preflight validation
    if not st.session_state.flash_validated:
        ok, err = _preflight_validate(words)
        st.session_state.flash_validated = ok
        st.session_state.flash_validation_error = err
        if not ok:
            st.error("Flash Match preflight failed: " + err)
            return

    # If no active target, start first round
    if not st.session_state.flash_target_spanish:
        _new_round(words)

    # Scoreboard
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Shown", st.session_state.flash_score_total)
    with col2:
        st.metric("Correct", st.session_state.flash_score_correct)

    # Current round identifiers
    round_id = st.session_state.flash_round
    options_pairs = st.session_state.flash_options_pairs

    # Prompt
    st.write(f"Spanish: `{st.session_state.flash_target_spanish}`")
    if st.session_state.flash_target_pron:
        st.caption(f"Pronunciation: {st.session_state.flash_target_pron}")

    labels = [_format_pair(en, ru) for en, ru in options_pairs]
    choice_pair = st.radio("Translation (EN | RU):", labels, key=f"flash_pair_{round_id}")

    # Sanity checks; if fail, show error and stop interaction for this round
    ok, msg = _validate_state()
    if not ok:
        st.error(
            "Flash Match setup error — please report this message: " + msg
        )
        return

    cols = st.columns(2)
    with cols[0]:
        if st.button(strings.get("flash_match_check", "Check"), key=f"flash_check_{round_id}") and not st.session_state.flash_checked:
            # Read selected value and compare to the correct combined label
            sel_label = st.session_state.get(f"flash_pair_{round_id}")
            correct_label = _format_pair(
                st.session_state.flash_correct_en, st.session_state.flash_correct_ru
            )
            correct = _norm(sel_label) == _norm(correct_label)
            st.session_state.flash_checked = True
            if correct:
                st.session_state.flash_score_correct += 1
                st.success("Correct! 🎉")
            else:
                st.error("Not quite. Keep going!")
                st.info(
                    f"Answer → EN | RU: {correct_label}"
                )

            # persist progress
            # Recreate a Word stub for recording
            w = Word(
                rank=-1,
                spanish=st.session_state.flash_target_spanish,
                english=st.session_state.flash_correct_en or "",
                russian=st.session_state.flash_correct_ru or "",
                spanish_pron=st.session_state.flash_target_pron,
            )
            prog = load_progress()
            record_result(prog, w, correct)
            save_progress(prog)

    with cols[1]:
        if st.button(strings.get("flash_match_next", "Next word"), key=f"flash_next_{round_id}"):
            _new_round(words)
            # Force immediate rerun to reflect the new target in the same interaction
            try:
                st.rerun()
            except Exception:
                # Fallback for older Streamlit versions
                st.experimental_rerun()
