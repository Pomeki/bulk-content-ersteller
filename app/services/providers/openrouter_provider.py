from __future__ import annotations

from typing import Optional

from openai import OpenAI

from app.services.providers.base import TextProvider
from app.config import AppSettings


class OpenRouterTextProvider(TextProvider):
    name = "openrouter"

    def __init__(self) -> None:
        api_key = AppSettings.get_openrouter_key()
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY fehlt")
        base_url = AppSettings.get_openrouter_base_url()
        headers = AppSettings.get_openrouter_headers()
        self.client = OpenAI(api_key=api_key, base_url=base_url, default_headers=headers)

    def _render(self, prompt: str, keyword: str, index: int) -> str:
        return prompt.replace("{keyword}", keyword).replace("{index}", str(index))

    def generate(self, *, prompt: str, keyword: str, index: int, model: str, timeout: float = 60.0) -> str:
        final_prompt = self._render(prompt, keyword, index)
        comp = self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "Du bist ein hilfreicher Texter."},
                {"role": "user", "content": final_prompt},
            ],
            temperature=0.7,
            timeout=timeout,
        )
        content = comp.choices[0].message.content
        if not content:
            raise RuntimeError("OpenRouter lieferte keinen Text")
        return content.strip()

    def revise(self, *, text: str, original_prompt: str, model: str, timeout: float = 60.0) -> str:
        comp = self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "Überarbeite Texte präzise und halte dich strikt an den Prompt."},
                {"role": "user", "content": (
                    "Überarbeite den folgenden Text so, dass er den Prompt maximal erfüllt. "
                    "Erhalte Fakten, Stil und Sprache. Gib nur den überarbeiteten Text zurück.\n\n"
                    f"PROMPT:\n{original_prompt}\n\nTEXT:\n{text}"
                )},
            ],
            temperature=0.4,
            timeout=timeout,
        )
        content = comp.choices[0].message.content
        if not content:
            raise RuntimeError("OpenRouter lieferte keinen Text")
        return content.strip()


