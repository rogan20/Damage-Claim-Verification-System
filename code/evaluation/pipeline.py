"""Evaluation pipeline for the damage claim verification system."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Dict, List

import pandas as pd

from ..claim_parser import parse_conversation
from ..decision_engine import decide_claim
from ..evidence_validator import validate_evidence
from ..explanation_engine import generate_explanation
from ..image_analyzer import analyze_images
from ..logger import append_log, format_log
from ..output_writer import write_output_rows
from ..risk_engine import compute_risk_flags
from ..config import OUTPUT_CSV


def _resolve_issue_type(findings: List, supporting_ids: List[str]) -> str:
    supported = [im for im in findings if im.image_id in supporting_ids and im.visible_issue_type]
    if supported:
        return supported[0].visible_issue_type

    visible = [im.visible_issue_type for im in findings if im.visible_issue_type]
    if visible:
        return visible[0]
    if findings:
        return "none"
    return "unknown"


def run_evaluation(claims_csv: Path, output_path: Path | None = None, base_path: Path | None = None, overwrite: bool = True, strategy: str = "default") -> Dict[str, int]:
    if base_path is None:
        base_path = claims_csv.parent
    if output_path is None:
        output_path = Path(OUTPUT_CSV)

    if not claims_csv.exists():
        raise FileNotFoundError(f"Claims CSV not found: {claims_csv}")

    df = pd.read_csv(claims_csv)
    counts: Counter = Counter()
    rows: List[Dict[str, object]] = []

    for _, row in df.iterrows():
        user_id = str(row.get("user_id", "")).strip()
        claim_id = str(row.get("claim_id", row.get("id", "unknown"))).strip()
        conversation = str(row.get("conversation", row.get("user_claim", "")) or "")
        image_paths = []
        if isinstance(row.get("image_paths"), str):
            image_paths = [p.strip() for p in row.get("image_paths").split(";") if p.strip()]

        parsed = parse_conversation(user_id=user_id, claim_id=claim_id, conversation_text=conversation)
        findings = analyze_images(image_paths, base_path=base_path, strategy=strategy)
        evidence = validate_evidence(parsed, findings, base_path)
        risk = compute_risk_flags(user_id, parsed, base_path)
        decision = decide_claim(parsed, findings, evidence)
        explanation = generate_explanation(findings, decision)

        issue_type = _resolve_issue_type(findings, decision.supporting_image_ids)

        out_row = {
            "user_id": user_id,
            "image_paths": image_paths,
            "user_claim": conversation,
            "claim_object": parsed.object_type,
            "evidence_standard_met": evidence.evidence_standard_met,
            "evidence_standard_met_reason": evidence.reason,
            "risk_flags": risk.flags,
            "issue_type": issue_type,
            "object_part": parsed.object_part,
            "claim_status": decision.decision.value,
            "claim_status_justification": explanation,
            "supporting_image_ids": decision.supporting_image_ids,
            "valid_image": decision.valid_image,
            "severity": decision.severity,
        }
        rows.append(out_row)

        log_line = format_log(
            claim_id,
            parsed.model_dump(),
            [f.model_dump() for f in findings],
            evidence.model_dump(),
            risk.flags,
            decision.model_dump(),
        )
        append_log(log_line)

        counts[decision.decision.value] += 1

    write_output_rows(rows, output_path=output_path, overwrite=overwrite)
    return dict(counts)


def compute_precision_recall(expected_csv: Path, produced_csv: Path) -> Dict[str, float]:
    exp = pd.read_csv(expected_csv)
    prod = pd.read_csv(produced_csv)

    if "claim_id" in exp.columns and "claim_id" in prod.columns:
        merged = exp.merge(prod[["claim_id", "claim_status"]], on="claim_id", how="left", suffixes=("_exp", "_prod"))
    else:
        merged = exp.join(prod, rsuffix="_prod")

    if "claim_status_exp" not in merged.columns:
        if "claim_status" in merged.columns and "claim_status_prod" in merged.columns:
            merged["claim_status_exp"] = merged["claim_status"]
        elif "claim_status" in merged.columns:
            merged["claim_status_exp"] = merged["claim_status"]
            merged["claim_status_prod"] = merged["claim_status"]
        else:
            raise ValueError("Expected label column not found in merged DataFrame.")

    if "claim_status_prod" not in merged.columns:
        if "claim_status" in merged.columns:
            merged["claim_status_prod"] = merged["claim_status"]
        else:
            raise ValueError("Produced label column not found in merged DataFrame.")

    tp = len(merged[(merged["claim_status_exp"] == "supported") & (merged["claim_status_prod"] == "supported")])
    fp = len(merged[(merged["claim_status_exp"] != "supported") & (merged["claim_status_prod"] == "supported")])
    fn = len(merged[(merged["claim_status_exp"] == "supported") & (merged["claim_status_prod"] != "supported")])

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

    return {"precision": precision, "recall": recall}
