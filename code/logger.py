"""Simple logging utility writing structured logs to logs/log.txt."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .config import LOG_FILE, TRANSCRIPT_LOG_FILE


def append_log(entry: str) -> None:
    """Append a textual entry to the runtime log and shared transcript file.

    Each call writes a newline. Both files are created if missing.
    """
    for path in (Path(LOG_FILE), Path(TRANSCRIPT_LOG_FILE)):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(entry.rstrip() + "\n")


def format_log(claim_id: str, parsed: Any, image_findings: Any, evidence: Any, risk_flags: Any, decision: Any) -> str:
    """Format a structured log line for a claim.

    This function keeps logs human-readable but structured.
    """
    parts = [
        f"claim_id={claim_id}",
        f"parsed={parsed}",
        f"image_findings={image_findings}",
        f"evidence={evidence}",
        f"risk_flags={risk_flags}",
        f"decision={decision}",
    ]
    return " | ".join(parts)
