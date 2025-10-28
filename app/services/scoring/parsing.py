from __future__ import annotations

import json
import re
from typing import Any, Dict


def parse_score_json(text: str) -> Dict[str, Any]:
    """Extrahiert ein JSON-Objekt mit Feldern score und rationale.

    Versucht robust: entfernt Code-Fences, sucht erstes { ... }-Objekt.
    """
    cleaned = text.strip()
    cleaned = re.sub(r"^```[a-zA-Z0-9]*", "", cleaned).strip()
    cleaned = re.sub(r"```$", "", cleaned).strip()

    # Suche erstes JSON-Objekt
    match = re.search(r"\{[\s\S]*\}", cleaned)
    if match:
        try:
            data = json.loads(match.group(0))
            return data
        except Exception:
            pass

    # Fallback: naive Extraktion der Zahl
    m2 = re.search(r"score\D+(\d{1,2})", cleaned, flags=re.IGNORECASE)
    score = None
    if m2:
        try:
            score = int(m2.group(1))
        except Exception:
            score = None
    return {"score": score if score is not None else 0, "rationale": cleaned}


