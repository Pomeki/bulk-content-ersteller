from __future__ import annotations

import os
from typing import Optional

from PySide6.QtCore import QSettings
from dotenv import load_dotenv


ORG = "BulkTools"
APP = "BulkContentErsteller"


def init_env() -> None:
    # Lädt .env aus aktuellem Arbeitsverzeichnis (falls vorhanden)
    load_dotenv(override=False)


class AppSettings:
    """Kapselt QSettings-Zugriffe und Defaults."""

    def __init__(self) -> None:
        self._settings = QSettings(ORG, APP)

    # Allgemein
    def get_default_min_score(self) -> int:
        return int(self._settings.value("general/min_score", 7))

    def set_default_min_score(self, value: int) -> None:
        self._settings.setValue("general/min_score", int(value))

    def get_default_max_revisions(self) -> int:
        return int(self._settings.value("general/max_revisions", 2))

    def set_default_max_revisions(self, value: int) -> None:
        self._settings.setValue("general/max_revisions", int(value))

    def get_max_parallel(self) -> int:
        return int(self._settings.value("general/max_parallel", 3))

    def set_max_parallel(self, value: int) -> None:
        self._settings.setValue("general/max_parallel", int(value))

    # Pfade
    def get_output_dir(self) -> Optional[str]:
        v = self._settings.value("paths/output_dir", "")
        return str(v) if v else None

    def set_output_dir(self, directory: str) -> None:
        self._settings.setValue("paths/output_dir", directory)

    # Generator
    def get_generator_provider(self) -> str:
        return str(self._settings.value("generator/provider", "gemini"))

    def set_generator_provider(self, provider: str) -> None:
        self._settings.setValue("generator/provider", provider)

    def get_generator_model(self) -> str:
        return str(self._settings.value("generator/model", "gemini-1.5-flash"))

    def set_generator_model(self, model: str) -> None:
        self._settings.setValue("generator/model", model)

    def get_generator_timeout(self) -> int:
        return int(self._settings.value("generator/timeout", 60))

    def set_generator_timeout(self, seconds: int) -> None:
        self._settings.setValue("generator/timeout", int(seconds))

    # Scorer
    def get_scorer_provider(self) -> str:
        return str(self._settings.value("scorer/provider", "gemini"))

    def set_scorer_provider(self, provider: str) -> None:
        self._settings.setValue("scorer/provider", provider)

    def get_scorer_model(self) -> str:
        return str(self._settings.value("scorer/model", "gemini-1.5-flash"))

    def set_scorer_model(self, model: str) -> None:
        self._settings.setValue("scorer/model", model)

    def get_scorer_timeout(self) -> int:
        return int(self._settings.value("scorer/timeout", 30))

    def set_scorer_timeout(self, seconds: int) -> None:
        self._settings.setValue("scorer/timeout", int(seconds))

    # Revisor
    def get_revisor_use_separate(self) -> bool:
        return bool(int(self._settings.value("revisor/use_separate", 0)))

    def set_revisor_use_separate(self, enabled: bool) -> None:
        self._settings.setValue("revisor/use_separate", 1 if enabled else 0)

    def get_revisor_provider(self) -> str:
        return str(self._settings.value("revisor/provider", "gemini"))

    def set_revisor_provider(self, provider: str) -> None:
        self._settings.setValue("revisor/provider", provider)

    def get_revisor_model(self) -> str:
        return str(self._settings.value("revisor/model", "gemini-1.5-flash"))

    def set_revisor_model(self, model: str) -> None:
        self._settings.setValue("revisor/model", model)

    def get_revisor_timeout(self) -> int:
        return int(self._settings.value("revisor/timeout", 60))

    def set_revisor_timeout(self, seconds: int) -> None:
        self._settings.setValue("revisor/timeout", int(seconds))

    # Keys aus Umgebung
    @staticmethod
    def get_openai_key() -> Optional[str]:
        return os.getenv("OPENAI_API_KEY")

    @staticmethod
    def get_gemini_key() -> Optional[str]:
        return os.getenv("GEMINI_API_KEY")

    @staticmethod
    def get_openrouter_key() -> Optional[str]:
        return os.getenv("OPENROUTER_API_KEY")

    @staticmethod
    def get_openrouter_base_url() -> str:
        return os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

    @staticmethod
    def get_openrouter_headers() -> dict[str, str]:
        headers: dict[str, str] = {}
        if referer := os.getenv("OPENROUTER_HTTP_REFERER"):
            headers["HTTP-Referer"] = referer
        if title := os.getenv("OPENROUTER_X_TITLE"):
            headers["X-Title"] = title
        return headers


