from __future__ import annotations

from typing import Optional

import google.generativeai as genai

from app.services.providers.base import TextProvider
from app.config import AppSettings


_GEMINI_INIT = False


def _ensure_gemini_configured() -> None:
    global _GEMINI_INIT
    if _GEMINI_INIT:
        return
    api_key = AppSettings.get_gemini_key()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY fehlt")
    genai.configure(api_key=api_key)
    _GEMINI_INIT = True


class GeminiProvider(TextProvider):
    name = "gemini"

    def __init__(self) -> None:
        _ensure_gemini_configured()

    def _render(self, prompt: str, keyword: str, index: int) -> str:
        return (
            prompt.replace("{keyword}", keyword).replace("{index}", str(index))
        )

    def generate(self, *, prompt: str, keyword: str, index: int, model: str, timeout: float = 60.0) -> str:
        _ensure_gemini_configured()
        mdl = genai.GenerativeModel(model)
        final_prompt = self._render(prompt, keyword, index)
        resp = mdl.generate_content([final_prompt])
        if not getattr(resp, "text", None):
            raise RuntimeError("Gemini lieferte keinen Text")
        return resp.text.strip()

    def revise(self, *, text: str, original_prompt: str, model: str, timeout: float = 60.0) -> str:
        _ensure_gemini_configured()
        mdl = genai.GenerativeModel(model)
        rev_prompt = (
            "Überarbeite den folgenden Text so, dass er den Prompt maximal erfüllt. "
            "Erhalte korrekte Fakten, Ton und Sprache. Gib nur den überarbeiteten Text zurück.\n\n"
            f"PROMPT:\n{original_prompt}\n\nTEXT:\n{text}"
        )
        resp = mdl.generate_content([rev_prompt])
        if not getattr(resp, "text", None):
            raise RuntimeError("Gemini lieferte keinen Text")
        return resp.text.strip()


