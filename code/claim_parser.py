"""Claim Parser: extract structured claim info from conversation text.

Provides a rule-based parser and a pluggable LLM hook for future integration.
"""
from __future__ import annotations

import re
from typing import Optional

from pydantic import ValidationError

from .models import ParsedClaim

# Simple keyword lists - extendable
OBJECT_KEYWORDS = [
    "car", "vehicle", "phone", "package", "box", "bicycle", "bike", "door", "window",
]
ISSUE_KEYWORDS = ["scratch", "dent", "crack", "broken", "crushed", "shattered", "leak"]
PART_KEYWORDS = [
    "front bumper",
    "rear bumper",
    "bumper",
    "left door",
    "right door",
    "screen",
    "display",
    "roof",
    "wheel",
    "tire",
    "package",
    "corner",
]


def _find_first_keyword(text: str, keywords: list[str]) -> Optional[str]:
    text_l = text.lower()
    for kw in keywords:
        if kw in text_l:
            return kw
    return None


def _extract_with_regex(text: str, pattern: str) -> Optional[str]:
    m = re.search(pattern, text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return None


def parse_conversation(
    user_id: str,
    claim_id: str,
    conversation_text: str,
    object_type_override: Optional[str] = None,
    issue_type_override: Optional[str] = None,
    object_part_override: Optional[str] = None,
) -> ParsedClaim:
    """Parse free-form conversation text into a `ParsedClaim` model.

    This implementation uses lightweight heuristics to extract `object_type`,
    `claimed_issue_type`, and `object_part`. It is intentionally conservative: if
    extraction is uncertain, fields are left `None` so that the Image Analyzer
    must confirm.

    Args:
        user_id: user identifier
        claim_id: claim identifier
        conversation_text: the full conversation or claim description text
        object_type_override: optional structured object type from the source CSV
        issue_type_override: optional structured issue type from the source CSV
        object_part_override: optional structured object part from the source CSV

    Returns:
        ParsedClaim
    """
    # heuristics
    object_type = object_type_override or _find_first_keyword(conversation_text, OBJECT_KEYWORDS)
    claimed_issue_type = issue_type_override or _find_first_keyword(conversation_text, ISSUE_KEYWORDS)
    object_part = object_part_override or _find_first_keyword(conversation_text, PART_KEYWORDS)

    # Try regex for patterns like "there is a dent on the front bumper" -> front bumper
    if not object_part:
        object_part = _extract_with_regex(conversation_text, r"on the ([a-zA-Z0-9 \-]+)")

    parsed = ParsedClaim(
        user_id=str(user_id),
        claim_id=str(claim_id),
        conversation_text=conversation_text,
        object_type=object_type,
        claimed_issue_type=claimed_issue_type,
        object_part=object_part,
    )

    return parsed


# LLM hook placeholder

def parse_with_llm(conversation_text: str) -> dict:
    """Placeholder for future LLM-based parser.

    Returns a dict with object_type, claimed_issue_type, object_part
    """
    # For now, delegate to rule-based parser
    # Integration point: call an LLM with the prompt in prompts/claim_prompt.txt
    raise NotImplementedError("LLM parsing not configured. Use parse_conversation instead.")
