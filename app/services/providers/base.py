from __future__ import annotations

from typing import Protocol


class TextProvider(Protocol):
    name: str

    def generate(self, *, prompt: str, keyword: str, index: int, model: str, timeout: float = 60.0) -> str:
        ...

    def revise(self, *, text: str, original_prompt: str, model: str, timeout: float = 60.0) -> str:
        ...


