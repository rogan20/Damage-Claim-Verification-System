"""Main pipeline runner for the multi-modal damage claim verification system.

Usage:
    python -m code.main
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import pandas as pd

from .claim_parser import parse_conversation
from .decision_engine import decide_claim
from .evidence_validator import validate_evidence
from .explanation_engine import generate_explanation
from .image_analyzer import analyze_images
from .logger import append_log, format_log
from .models import ImageQualityFlag
from .output_writer import write_output_rows
from .risk_engine import compute_risk_flags
from .config import DATASET_DIR, OUTPUT_CSV

QUALITY_TO_RISK = {
    ImageQualityFlag.BLURRY: "blurry_image",
    ImageQualityFlag.LOW_LIGHT: "low_light_or_glare",
    ImageQualityFlag.CROPPED: "cropped_or_obstructed",
    ImageQualityFlag.OBJECT_MISMATCH: "wrong_object",
}


def _parse_image_paths(value: object) -> list[str]:
    if isinstance(value, str):
        return [p.strip() for p in value.split(";") if p.strip()]
    if isinstance(value, (list, tuple)):
        return [str(p).strip() for p in value if str(p).strip()]
    return []


def _resolve_issue_type(findings: list, output_ids: list[str]) -> str:
    supported = [im for im in findings if im.image_id in output_ids and im.visible_issue_type]
    if supported:
        return supported[0].visible_issue_type

    visible = [im.visible_issue_type for im in findings if im.visible_issue_type]
    if visible:
        return visible[0]
    if findings:
        return "none"
    return "unknown"


def process_claim_row(row: dict, base_path: Path | None = None, strategy: str = "default") -> dict:
    user_id = str(row.get("user_id", "")).strip()
    claim_id = str(row.get("claim_id", row.get("id", "unknown"))).strip()
    conversation = str(row.get("conversation", row.get("user_claim", "")) or "")
    image_paths = _parse_image_paths(row.get("image_paths", ""))
    claim_object = None
    if isinstance(row.get("claim_object"), str):
        claim_object = row.get("claim_object").strip()

    parsed = parse_conversation(
        user_id=user_id,
        claim_id=claim_id,
        conversation_text=conversation,
        object_type_override=claim_object,
    )

    findings = analyze_images(image_paths, base_path=base_path, strategy=strategy)
    evidence = validate_evidence(parsed, findings, base_path)
    risk_flags = compute_risk_flags(user_id, parsed, base_path)
    decision = decide_claim(parsed, findings, evidence)
    explanation = generate_explanation(findings, decision)

    for image in findings:
        for quality_flag in image.image_quality:
            mapped = QUALITY_TO_RISK.get(quality_flag)
            if mapped:
                risk_flags.add(mapped)

    out_row = {
        "user_id": user_id,
        "image_paths": image_paths,
        "user_claim": conversation,
        "claim_object": parsed.object_type or claim_object,
        "evidence_standard_met": evidence.evidence_standard_met,
        "evidence_standard_met_reason": evidence.reason,
        "risk_flags": risk_flags.flags,
        "issue_type": _resolve_issue_type(findings, decision.supporting_image_ids),
        "object_part": parsed.object_part,
        "claim_status": decision.decision.value,
        "claim_status_justification": explanation,
        "supporting_image_ids": decision.supporting_image_ids,
        "valid_image": decision.valid_image,
        "severity": decision.severity,
    }

    log_line = format_log(
        claim_id,
        parsed.model_dump(),
        [f.model_dump() for f in findings],
        evidence.model_dump(),
        risk_flags.flags,
        decision.model_dump(),
    )
    append_log(log_line)

    return out_row


def run(claims_csv: Path, base_path: Path | None = None, output_path: Path | None = None, overwrite: bool = True, strategy: str = "default") -> None:
    if base_path is None:
        base_path = claims_csv.parent

    if output_path is None:
        output_path = OUTPUT_CSV

    if not claims_csv.exists():
        print(f"Claims CSV not found: {claims_csv}", file=sys.stderr)
        return

    df = pd.read_csv(claims_csv)
    rows = [process_claim_row(row.to_dict(), base_path=base_path, strategy=strategy) for _, row in df.iterrows()]
    write_output_rows(rows, output_path=output_path, overwrite=overwrite)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--claims", "-c", default=None, help="Path to claims CSV")
    ap.add_argument("--output", "-o", default=None, help="Path to write output.csv")
    ap.add_argument("--strategy", "-s", default="default", choices=["default", "high_sensitivity"], help="Image analysis strategy")
    ap.add_argument("--expected", "-x", default=None, help="Optional expected label CSV for evaluation")
    ap.add_argument("--append", action="store_true", help="Append to existing output instead of overwriting")
    args = ap.parse_args()

    claims_path = Path(args.claims) if args.claims else (DATASET_DIR / "claims.csv")
    output_path = Path(args.output) if args.output else OUTPUT_CSV
    run(claims_path, base_path=claims_path.parent, output_path=output_path, overwrite=not args.append, strategy=args.strategy)

    if args.expected:
        try:
            from .evaluation import compute_precision_recall

            metrics = compute_precision_recall(Path(args.expected), output_path)
            print("Evaluation metrics:")
            for key, value in metrics.items():
                print(f"  {key}: {value:.4f}")
        except Exception as exc:
            print(f"Could not compute evaluation metrics: {exc}", file=sys.stderr)
