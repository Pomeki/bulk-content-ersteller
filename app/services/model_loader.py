from __future__ import annotations

from typing import Dict, List

import httpx
from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from app.config import AppSettings


def _fetch_openai_models() -> list[str]:
    from openai import OpenAI

    key = AppSettings.get_openai_key()
    if not key:
        return []
    client = OpenAI(api_key=key)
    models = []
    try:
        for m in client.models.list().data:
            mid = getattr(m, "id", "") or ""
            if not mid:
                continue
            low = mid.lower()
            if any(x in low for x in ("embedding", "whisper", "tts", "clip", "moderation")):
                continue
            if any(x in low for x in ("gpt", "o1", "o3", "gpt-4", "gpt-3.5", "4o")):
                models.append(mid)
    except Exception:
        return []
    # De-dupe, keep order
    seen: set[str] = set()
    result: list[str] = []
    for m in models:
        if m not in seen:
            seen.add(m)
            result.append(m)
    return result


def _fetch_gemini_models() -> list[str]:
    import google.generativeai as genai

    key = AppSettings.get_gemini_key()
    if not key:
        return []
    try:
        genai.configure(api_key=key)
        items = genai.list_models()
        out: list[str] = []
        for m in items:
            methods = getattr(m, "supported_generation_methods", []) or []
            if "generateContent" not in methods:
                continue
            name = getattr(m, "name", "") or ""
            if not name:
                continue
            if name.startswith("models/"):
                name = name.split("/", 1)[1]
            out.append(name)
        # beliebte zuerst, falls vorhanden
        preferred = [
            "gemini-1.5-flash-latest",
            "gemini-1.5-pro-latest",
            "gemini-1.5-flash",
            "gemini-1.5-pro",
        ]
        # Stable sort: preferred to front
        out = sorted(set(out), key=lambda x: (0 if x in preferred else 1, x))
        return out
    except Exception:
        return []


def _fetch_openrouter_models() -> list[str]:
    key = AppSettings.get_openrouter_key()
    if not key:
        return []
    base_url = AppSettings.get_openrouter_base_url().rstrip("/")
    headers = {"Authorization": f"Bearer {key}"}
    headers.update(AppSettings.get_openrouter_headers())
    url = f"{base_url}/models"
    try:
        with httpx.Client(timeout=15.0) as client:
            r = client.get(url, headers=headers)
            r.raise_for_status()
            data = r.json()
            models = [str(m.get("id")) for m in data.get("data", []) if m.get("id")]
            # Filter auf Textmodelle grob: keine embeddings/clip/whisper
            out: list[str] = []
            for mid in models:
                low = mid.lower()
                if any(x in low for x in ("embed", "whisper", "tts", "clip", "vision")):
                    continue
                out.append(mid)
            return out
    except Exception:
        return []


class _FetchTask(QRunnable):
    def __init__(self, provider: str, callback) -> None:
        super().__init__()
        self.provider = provider
        self.callback = callback

    def run(self) -> None:
        if self.provider == "openai":
            models = _fetch_openai_models()
        elif self.provider == "gemini":
            models = _fetch_gemini_models()
        elif self.provider == "openrouter":
            models = _fetch_openrouter_models()
        else:
            models = []
        self.callback(self.provider, models)


class ModelListLoader(QObject):
    loaded = Signal(str, list)  # provider, models
    finished = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._pool = QThreadPool.globalInstance()
        self._remaining = {"openai", "gemini", "openrouter"}

    def start(self) -> None:
        def cb(provider: str, models: list[str]) -> None:
            # Emit from main thread via Signal queued? We call emit directly; QRunnable runs in thread pool,
            # but Qt will queue-cross threads appropriately for signals.
            self.loaded.emit(provider, models)
            self._remaining.discard(provider)
            if not self._remaining:
                self.finished.emit()

        for p in list(self._remaining):
            self._pool.start(_FetchTask(p, cb))


