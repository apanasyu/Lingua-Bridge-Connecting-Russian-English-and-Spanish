from __future__ import annotations

import json
from typing import Optional

import requests

from app.config import OLLAMA_MODEL


def generate(prompt: str, model: Optional[str] = None, base_url: str = "http://localhost:11434") -> str:
    """
    Thin wrapper around the local Ollama HTTP API.
    Returns the generated text or raises on failure.
    """
    m = model or OLLAMA_MODEL
    url = f"{base_url}/api/generate"
    payload = {"model": m, "prompt": prompt}
    resp = requests.post(url, json=payload, timeout=120)
    resp.raise_for_status()
    data = resp.json()
    # Ollama may stream; handle final 'response' key
    return data.get("response", "")
