from __future__ import annotations

import math
import os
from typing import List, Tuple

import pandas as pd

from core.models import Word
from app.config import CSV_PATH, NUM_STAGES


EXPECTED_COLUMNS = {
    "Rank": "rank",
    "Spanish": "spanish",
    "English": "english",
    "Pronunciation": "spanish_pron",
    "RussianPronunciation": "russian_pron",
    "RussianTranslation": "russian",
    # Optional
    "IPA": "ipa",
}


def _coerce_row(row: dict) -> Word:
    def get(col: str, default: str | None = None):
        return row.get(col, default)

    # Robust parsing in case columns have minor variations
    rank_val = get("Rank") or get("rank")
    try:
        rank = int(str(rank_val).strip())
    except Exception:
        rank = -1

    return Word(
        rank=rank,
        spanish=str(get("Spanish", "")).strip(),
        english=str(get("English", "")).strip(),
        russian=str(get("RussianTranslation", "")).strip(),
        spanish_pron=(str(get("Pronunciation")) if get("Pronunciation") is not None else None),
        russian_pron=(str(get("RussianPronunciation")) if get("RussianPronunciation") is not None else None),
        ipa=(str(get("IPA")) if get("IPA") is not None else None),
    )


def load_words(csv_path: str | None = None) -> List[Word]:
    path = csv_path or CSV_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"CSV not found: {path}")

    # Try UTF-8 with BOM first; fallback to default
    try:
        df = pd.read_csv(path, encoding="utf-8-sig")
    except Exception:
        df = pd.read_csv(path)
    records = df.to_dict(orient="records")
    words = [_coerce_row(rec) for rec in records]
    words = [w for w in words if w.spanish]
    # Sort by rank if present, else by input order
    words.sort(key=lambda w: (w.rank if w.rank is not None and w.rank >= 0 else 1_000_000))
    # Assign stages
    words = assign_stages(words, NUM_STAGES)
    return words


def assign_stages(words: List[Word], num_stages: int) -> List[Word]:
    n = len(words)
    if n == 0:
        return words
    size = math.ceil(n / num_stages)
    for idx, w in enumerate(words):
        stage_index = (idx // size) + 1
        if stage_index > num_stages:
            stage_index = num_stages
        w.stage = stage_index
    return words


def split_by_stage(words: List[Word]) -> List[List[Word]]:
    stages: List[List[Word]] = [[] for _ in range(NUM_STAGES)]
    for w in words:
        if w.stage is None:
            continue
        stages[w.stage - 1].append(w)
    return stages


def stage_bounds(words: List[Word], stage: int) -> Tuple[int, int]:
    filtered = [w for w in words if w.stage == stage]
    if not filtered:
        return (0, 0)
    ranks = [w.rank for w in filtered if w.rank and w.rank > 0]
    if not ranks:
        return (0, 0)
    return (min(ranks), max(ranks))
