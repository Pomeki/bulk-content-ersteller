from __future__ import annotations

import re
from pathlib import Path
from datetime import datetime


def sanitize_filename(name: str) -> str:
    name = name.strip().replace(" ", "_")
    name = re.sub(r"[^A-Za-z0-9_\-]", "", name)
    name = name[:80] if len(name) > 80 else name
    return name or "output"


def make_filename(keyword: str, index: int) -> str:
    base = f"{sanitize_filename(keyword)}_{index:03d}.txt"
    return base


def write_text(out_dir: Path, keyword: str, index: int, text: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    filename = make_filename(keyword, index)
    path = out_dir / filename
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


