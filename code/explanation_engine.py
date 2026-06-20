"""Explanation Engine: generate concise, image-grounded justifications.

Produces short sentences grounded in image IDs and findings. Never justifies based
solely on user history.
"""
from __future__ import annotations

from typing import List

from .models import ImageAnalysisResult, DecisionResult


def generate_explanation(image_findings: List[ImageAnalysisResult], decision: DecisionResult) -> str:
    """Generate a concise justification for the decision based on image findings.

    Prioritizes supporting images listed in `decision.supporting_image_ids`.
    """
    if decision.supporting_image_ids:
        lines: List[str] = []
        id_set = set(decision.supporting_image_ids)
        for img in image_findings:
            if img.image_id in id_set:
                issue = img.visible_issue_type or "damage"
                part = img.object_part or ""
                part_str = f" on {part}" if part else ""
                lines.append(f"{issue.capitalize()} visible in image {img.image_id}{part_str}.")
        return " ".join(lines)

    # No supporting images: if images exist but no damage, report that
    if image_findings:
        # pick the clearest image
        best = max(image_findings, key=lambda i: i.confidence if i.confidence is not None else 0.0)
        qflags = ", ".join([q.value for q in best.image_quality]) if best.image_quality else ""
        if qflags:
            return f"Images inspected; image {best.image_id} has quality issues: {qflags}. Cannot confirm damage."
        return f"Images inspected; image {best.image_id} shows no visible damage matching the claim."

    return "No images provided to ground the explanation."
