"""Evaluation workflow: run the pipeline and compute basic metrics.

The evaluation module can run through a DataFrame of claims and execute the
full pipeline functions exported by `main.py` or the individual components.

It computes counts for SUPPORTED/CONTRADICTED/INSUFFICIENT and, if expected
labels are present in `claims.csv`, computes precision/recall per label.
"""
from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

from .claim_parser import parse_conversation
from .image_analyzer import analyze_images
from .evidence_validator import validate_evidence
from .risk_engine import compute_risk_flags
from .decision_engine import decide_claim
from .explanation_engine import generate_explanation
from .output_writer import write_output_row
from .logger import append_log, format_log
from .models import ClaimPipelineResult


def run_evaluation(claims_csv: Path) -> Dict[str, int]:
    df = pd.read_csv(claims_csv)
    counts: Counter = Counter()

    for _, row in df.iterrows():
        user_id = row.get("user_id")
        claim_id = row.get("claim_id", row.get("id", "unknown"))
        conv = row.get("conversation", row.get("user_claim", ""))
        image_paths = []
        if isinstance(row.get("image_paths"), str):
            image_paths = [p.strip() for p in row.get("image_paths").split(";") if p.strip()]

        parsed = parse_conversation(user_id=user_id, claim_id=claim_id, conversation_text=conv)
        findings = analyze_images(image_paths)
        evidence = validate_evidence(parsed, findings)
        risk = compute_risk_flags(user_id, parsed)
        decision = decide_claim(parsed, findings, evidence)
        explanation = generate_explanation(findings, decision)

        # write output row
        out_row = {
            "user_id": user_id,
            "image_paths": image_paths,
            "user_claim": conv,
            "claim_object": parsed.object_type,
            "evidence_standard_met": evidence.evidence_standard_met,
            "evidence_standard_met_reason": evidence.reason,
            "risk_flags": risk.flags,
            "issue_type": parsed.claimed_issue_type,
            "object_part": parsed.object_part,
            "claim_status": decision.decision.value,
            "claim_status_justification": explanation,
            "supporting_image_ids": decision.supporting_image_ids,
            "valid_image": decision.valid_image,
            "severity": decision.severity,
        }
        write_output_row(out_row)
        log_line = format_log(
            str(claim_id),
            parsed.model_dump(),
            [f.model_dump() for f in findings],
            evidence.model_dump(),
            risk.flags,
            decision.model_dump(),
        )
        append_log(log_line)

        counts[decision.decision.value] += 1

    return dict(counts)


def compute_precision_recall(expected_csv: Path, produced_csv: Path) -> Dict[str, float]:
    """If expected labels exist, compute simple precision/recall for SUPPORTED label.

    Expected CSV should contain `claim_status` ground truth.
    """
    exp = pd.read_csv(expected_csv)
    prod = pd.read_csv(produced_csv)

    if "claim_id" in exp.columns and "claim_id" in prod.columns:
        merged = exp.merge(prod[["claim_id", "claim_status"]], on="claim_id", how="left", suffixes=("_exp", "_prod"))
    else:
        merged = exp.join(prod, rsuffix="_prod")

    # only compute for supported vs others
    tp = len(merged[(merged["claim_status_exp"] == "supported") & (merged["claim_status_prod"] == "supported")])
    fp = len(merged[(merged["claim_status_exp"] != "supported") & (merged["claim_status_prod"] == "supported")])
    fn = len(merged[(merged["claim_status_exp"] == "supported") & (merged["claim_status_prod"] != "supported")])

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

    return {"precision": precision, "recall": recall}
