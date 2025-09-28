from __future__ import annotations

import json
import os
from datetime import datetime, timedelta
from typing import Dict, List

from core.models import Word, Progress, WordProgress
from app.config import PROGRESS_FILE


def _ensure_storage_dir():
    os.makedirs(os.path.dirname(PROGRESS_FILE), exist_ok=True)


def load_progress() -> Progress:
    _ensure_storage_dir()
    if not os.path.exists(PROGRESS_FILE):
        return Progress(words={})
    try:
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        words = {k: WordProgress(**v) for k, v in data.get("words", {}).items()}
        return Progress(words=words)
    except Exception:
        return Progress(words={})


def save_progress(progress: Progress) -> None:
    _ensure_storage_dir()
    data = {
        "words": {k: v.model_dump() for k, v in progress.words.items()},
    }
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def record_result(progress: Progress, word: Word, correct: bool) -> None:
    key = word.spanish
    wp = progress.words.get(key) or WordProgress()
    if correct:
        wp.correct += 1
    else:
        wp.incorrect += 1
    wp.last_seen = datetime.utcnow().isoformat()
    progress.words[key] = wp


def difficulty_score(wp: WordProgress | None) -> float:
    if not wp:
        return 1.0  # unseen words have highest priority
    total = wp.correct + wp.incorrect
    if total == 0:
        return 0.9
    accuracy = (wp.correct / total) if total else 0.0
    # lower accuracy -> higher score
    base = 1.0 - accuracy
    # decay if seen very recently
    try:
        last = datetime.fromisoformat(wp.last_seen) if wp.last_seen else None
    except Exception:
        last = None
    if last:
        delta = datetime.utcnow() - last
        if delta < timedelta(minutes=10):
            base *= 0.5
    return max(0.05, min(1.0, base))


def select_review_items(words: List[Word], progress: Progress, k: int) -> List[Word]:
    scored = []
    for w in words:
        wp = progress.words.get(w.spanish)
        scored.append((difficulty_score(wp), w))
    scored.sort(key=lambda t: t[0], reverse=True)
    return [w for _, w in scored[:k]]
