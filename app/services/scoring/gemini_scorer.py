from __future__ import annotations

import google.generativeai as genai

from app.services.scoring.base import ScoringProvider, ScoreResult
from app.services.scoring.parsing import parse_score_json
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


SCORING_INSTRUCTION = (
    "Bewerte von 0 bis 10, wie gut der TEXT den PROMPT erfüllt. "
    "Antworte strikt als JSON mit den Feldern 'score' (Integer 0-10) und 'rationale' (kurze Begründung)."
)


class GeminiScoringProvider(ScoringProvider):
    name = "gemini"

    def __init__(self) -> None:
        _ensure_gemini_configured()

    def score(self, *, text: str, prompt: str, model: str, timeout: float = 30.0) -> ScoreResult:
        _ensure_gemini_configured()
        mdl = genai.GenerativeModel(model)
        full = f"{SCORING_INSTRUCTION}\n\nPROMPT:\n{prompt}\n\nTEXT:\n{text}"
        resp = mdl.generate_content([full])
        raw = getattr(resp, "text", "") or ""
        data = parse_score_json(raw)
        score = int(data.get("score", 0))
        if score < 0:
            score = 0
        if score > 10:
            score = 10
        return {"score": score, "rationale": str(data.get("rationale", ""))}


