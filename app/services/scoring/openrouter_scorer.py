from __future__ import annotations

from openai import OpenAI

from app.services.scoring.base import ScoringProvider, ScoreResult
from app.services.scoring.parsing import parse_score_json
from app.config import AppSettings


SCORING_INSTRUCTION = (
    "Bewerte von 0 bis 10, wie gut der TEXT den PROMPT erfüllt. "
    "Antworte strikt als JSON mit den Feldern 'score' (0-10) und 'rationale'."
)


class OpenRouterScoringProvider(ScoringProvider):
    name = "openrouter"

    def __init__(self) -> None:
        api_key = AppSettings.get_openrouter_key()
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY fehlt")
        base_url = AppSettings.get_openrouter_base_url()
        headers = AppSettings.get_openrouter_headers()
        self.client = OpenAI(api_key=api_key, base_url=base_url, default_headers=headers)

    def score(self, *, text: str, prompt: str, model: str, timeout: float = 30.0) -> ScoreResult:
        full = f"{SCORING_INSTRUCTION}\n\nPROMPT:\n{prompt}\n\nTEXT:\n{text}"
        comp = self.client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "Du bewertest die Prompt-Treue von Texten und antwortest als JSON."},
                {"role": "user", "content": full},
            ],
            temperature=0.0,
            timeout=timeout,
        )
        raw = comp.choices[0].message.content or ""
        data = parse_score_json(raw)
        score = int(data.get("score", 0))
        if score < 0:
            score = 0
        if score > 10:
            score = 10
        return {"score": score, "rationale": str(data.get("rationale", ""))}


