from __future__ import annotations

from typing import Optional, List
from pydantic import BaseModel


class Word(BaseModel):
    rank: int
    spanish: str
    english: str
    russian: str
    spanish_pron: Optional[str] = None
    russian_pron: Optional[str] = None
    ipa: Optional[str] = None
    stage: Optional[int] = None  # 1..12


class Stage(BaseModel):
    index: int  # 1-based
    words: List[Word]


class WordProgress(BaseModel):
    correct: int = 0
    incorrect: int = 0
    last_seen: Optional[str] = None  # ISO date string


class Progress(BaseModel):
    # keyed by spanish spelling for simplicity (stable)
    words: dict[str, WordProgress] = {}

