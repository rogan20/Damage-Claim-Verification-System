"""Evidence Validator: checks image findings against evidence requirements.

Reads `evidence_requirements.csv` (if available) and validates:
- minimum image count
- object visibility
- damaged area visibility

Exports `validate_evidence(parsed_claim, image_findings)` -> EvidenceResult
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import pandas as pd

from .config import EVIDENCE_REQUIREMENTS_CSV
from .models import EvidenceResult, ImageAnalysisResult, ParsedClaim


def _load_requirements(base_path: Optional[Path] = None) -> pd.DataFrame:
    """Load evidence requirements CSV from dataset folder or fallback to defaults."""
    if base_path is None:
        base_path = Path.cwd()
    csv_path = base_path / EVIDENCE_REQUIREMENTS_CSV
    if csv_path.exists():
        try:
            df = pd.read_csv(csv_path)
            if {"object_type", "issue_type", "min_images", "require_damage_visible"}.issubset(df.columns):
                return df
            if {"claim_object", "minimum_image_evidence", "applies_to"}.issubset(df.columns):
                return _normalize_requirements(df)
        except Exception:
            pass
    # fallback default
    return pd.DataFrame([
        {
            "object_type": "any",
            "issue_type": "any",
            "min_images": 1,
            "require_damage_visible": True,
        }
    ])


def _normalize_requirements(raw_df: pd.DataFrame) -> pd.DataFrame:
    normalized: list[dict] = []
    for _, row in raw_df.iterrows():
        object_type = str(row.get("claim_object", "any")).strip()
        if object_type.lower() in {"all", "any", "*", ""}:
            object_type = "any"

        applies_to = str(row.get("applies_to", "")).strip().lower()
        issue_type = "any"
        if applies_to not in {"general claim review", "multi-image rows", "all", "any", "*", ""}:
            issue_type = applies_to

        require_damage_visible = any(token in applies_to for token in ["damage", "crack", "broken", "missing", "dent", "scratch"])

        normalized.append(
            {
                "object_type": object_type,
                "issue_type": issue_type,
                "min_images": int(row.get("minimum_image_evidence", 1) or 1),
                "require_damage_visible": require_damage_visible,
            }
        )
    return pd.DataFrame(normalized)


def _find_requirement(df: pd.DataFrame, object_type: Optional[str], issue_type: Optional[str]) -> dict:
    """Find the closest matching requirement row.

    Tries exact match on object_type and issue_type, then more general fallbacks.
    """
    if object_type is None and issue_type is None:
        return df.iloc[0].to_dict()

    # exact match
    if object_type is not None and issue_type is not None:
        matched = df[(df["object_type"].fillna("any").str.lower() == object_type.lower())
                     & (df["issue_type"].fillna("any").str.lower() == issue_type.lower())]
        if not matched.empty:
            return matched.iloc[0].to_dict()

    # object match
    if object_type is not None:
        matched = df[df["object_type"].fillna("any").str.lower() == object_type.lower()]
        if not matched.empty:
            return matched.iloc[0].to_dict()

    # issue match
    if issue_type is not None:
        matched = df[df["issue_type"].fillna("any").str.lower() == issue_type.lower()]
        if not matched.empty:
            return matched.iloc[0].to_dict()

    # any
    matched = df[(df["object_type"].fillna("any").str.lower() == "any")
                 & (df["issue_type"].fillna("any").str.lower() == "any")]
    if not matched.empty:
        return matched.iloc[0].to_dict()

    return df.iloc[0].to_dict()


def validate_evidence(parsed_claim: ParsedClaim, image_findings: List[ImageAnalysisResult], base_path: Optional[Path] = None) -> EvidenceResult:
    """Validate evidence for a parsed claim using image findings.

    Checks against evidence requirements (min image count, damage visibility).
    Returns an `EvidenceResult` with details and missing requirements.
    """
    df = _load_requirements(base_path)
    requirement = _find_requirement(df, parsed_claim.object_type, parsed_claim.claimed_issue_type)

    min_images = int(requirement.get("min_images", 1))
    require_damage_visible = bool(requirement.get("require_damage_visible", True))

    provided_count = len(image_findings)
    missing = []

    if provided_count < min_images:
        missing.append(f"min_images:{min_images}")

    # Check if any image shows the claimed issue or any visible issue if claim unspecified
    issue_present = False
    for im in image_findings:
        if im.visible_issue_type:
            # If claim specifies an issue, prefer matching kinds
            if parsed_claim.claimed_issue_type:
                if parsed_claim.claimed_issue_type.lower() in (im.visible_issue_type or "").lower():
                    issue_present = True
                    break
            else:
                issue_present = True
                break

    if require_damage_visible and not issue_present:
        missing.append("damage_not_visible")

    evidence_met = len(missing) == 0

    reason_parts = []
    if evidence_met:
        reason_parts.append("All evidence requirements met")
    else:
        reason_parts.append("Missing: " + ", ".join(missing))

    reason = "; ".join(reason_parts)

    return EvidenceResult(
        evidence_standard_met=evidence_met,
        reason=reason,
        required_min_images=min_images,
        provided_image_count=provided_count,
        missing_requirements=missing,
    )
