"""Output writer: write final CSV rows and manage output file.

Exports `write_output_row(output_path, row_dict)` to append rows to `output.csv`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import pandas as pd

from .config import OUTPUT_CSV


EXPECTED_COLUMNS: List[str] = [
    "user_id",
    "image_paths",
    "user_claim",
    "claim_object",
    "evidence_standard_met",
    "evidence_standard_met_reason",
    "risk_flags",
    "issue_type",
    "object_part",
    "claim_status",
    "claim_status_justification",
    "supporting_image_ids",
    "valid_image",
    "severity",
]


def _normalize_value(value: object) -> object:
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, (list, tuple)):
        return ";".join(str(x) for x in value) if value else "none"
    if value is None:
        return "none"
    return value


def _ensure_csv(path: Path) -> None:
    if not path.exists():
        df = pd.DataFrame(columns=EXPECTED_COLUMNS)
        df.to_csv(path, index=False)


def write_output_rows(rows: List[Dict[str, object]], output_path: Path | None = None, overwrite: bool = True) -> None:
    """Write multiple rows to output.csv using the expected schema."""
    if output_path is None:
        output_path = Path(OUTPUT_CSV)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    normalized_rows = [
        {k: _normalize_value(row.get(k)) for k in EXPECTED_COLUMNS}
        for row in rows
    ]
    df = pd.DataFrame(normalized_rows, columns=EXPECTED_COLUMNS)
    if overwrite or not output_path.exists():
        df.to_csv(output_path, index=False)
    else:
        df.to_csv(output_path, mode="a", header=False, index=False)


def write_output_row(row: Dict[str, object], output_path: Path | None = None, overwrite: bool = False) -> None:
    """Append a single row (dict) to `output.csv` ensuring schema."""
    write_output_rows([row], output_path=output_path, overwrite=overwrite)
