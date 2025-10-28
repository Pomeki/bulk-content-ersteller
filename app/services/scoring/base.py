from __future__ import annotations

from typing import Protocol, TypedDict


class ScoreResult(TypedDict):
    score: int
    rationale: str


class ScoringProvider(Protocol):
    name: str

    def score(self, *, text: str, prompt: str, model: str, timeout: float = 30.0) -> ScoreResult:
        ...


