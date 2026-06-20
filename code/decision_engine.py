"""Decision Engine: compare parsed claim with image findings to produce final decision.

Returns `DecisionResult` with decision label, justification, supporting images, and severity.
"""
from __future__ import annotations

from typing import List, Optional

from .models import (
    ParsedClaim,
    ImageAnalysisResult,
    EvidenceResult,
    DecisionResult,
    DecisionLabel,
)


def decide_claim(parsed_claim: ParsedClaim, image_findings: List[ImageAnalysisResult], evidence_result: EvidenceResult) -> DecisionResult:
    """Decide whether a claim is SUPPORTED, CONTRADICTED, or INSUFFICIENT.

    Logic:
    - If evidence standard not met => INSUFFICIENT
    - If images show matching damage => SUPPORTED
    - If images are high-quality and show no damage => CONTRADICTED
    - Else => INSUFFICIENT
    """
    # If evidence standard is unmet, return insufficient
    if not evidence_result.evidence_standard_met:
        return DecisionResult(
            decision=DecisionLabel.not_enough_information,
            justification=f"Evidence insufficient: {evidence_result.reason}",
            supporting_image_ids=[],
            valid_image=False,
            severity=None,
        )

    # collect candidate supporting images
    supporting_ids: List[str] = []
    severities: List[str] = []
    any_quality_flags = False

    for im in image_findings:
        if im.image_quality:
            any_quality_flags = any(True for _ in im.image_quality)
        if im.visible_issue_type:
            # if claim specified an issue, require matching term presence
            if parsed_claim.claimed_issue_type:
                if parsed_claim.claimed_issue_type.lower() in im.visible_issue_type.lower():
                    supporting_ids.append(im.image_id)
                    if im.severity:
                        severities.append(im.severity)
            else:
                supporting_ids.append(im.image_id)
                if im.severity:
                    severities.append(im.severity)

    if supporting_ids:
        # supported
        # choose most severe reported severity
        severity = None
        if severities:
            # prefer severe > moderate > minor by mapping
            if any(s == "severe" for s in severities):
                severity = "severe"
            elif any(s == "moderate" for s in severities):
                severity = "moderate"
            else:
                severity = "minor"
        justification = f"Found visual evidence in images: {', '.join(supporting_ids)}"
        return DecisionResult(
            decision=DecisionLabel.supported,
            justification=justification,
            supporting_image_ids=supporting_ids,
            valid_image=True,
            severity=severity,
        )

    # No supporting images. If images are high-quality (no flags) and provided, mark contradicted
    provided = [im for im in image_findings]
    if provided and not any_quality_flags:
        justification = "Images inspected; no visible damage matching claim." 
        return DecisionResult(
            decision=DecisionLabel.contradicted,
            justification=justification,
            supporting_image_ids=[],
            valid_image=True,
            severity=None,
        )

    # Otherwise insufficient
    return DecisionResult(
        decision=DecisionLabel.not_enough_information,
        justification="Image quality or evidence insufficient to confirm or refute claim.",
        supporting_image_ids=[],
        valid_image=False,
        severity=None,
    )
