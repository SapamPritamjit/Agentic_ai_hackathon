"""Parse structured JSON from LLM responses."""

import json
import re
from typing import Any, TypeVar

T = TypeVar("T")


def extract_json_block(raw: str) -> str:
    text = (raw or "").strip()
    if "```json" in text:
        text = text.split("```json", 1)[1].split("```", 1)[0]
    elif "```" in text:
        text = text.split("```", 1)[1].split("```", 1)[0]
    return text.strip()


def parse_json(raw: str, default: T) -> T | Any:
    """Parse JSON from LLM output with regex fallback for arrays/objects."""
    try:
        return json.loads(extract_json_block(raw))
    except json.JSONDecodeError:
        pass

    text = extract_json_block(raw)
    for pattern in (r"\{[\s\S]*\}", r"\[[\s\S]*\]"):
        match = re.search(pattern, text)
        if match:
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                continue
    return default
