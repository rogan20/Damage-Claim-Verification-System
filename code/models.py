"""Pydantic models and enums for the damage claim verification system.

Defines data shapes used across the pipeline:
- Parsed claim
- Image analysis result
- Evidence validation result
- Risk flags
- Decision result
"""
from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional

from pydantic import BaseModel, Field, validator

from .config import SEVERITY_MAPPING


class DecisionLabel(str, Enum):
    supported = "supported"
    contradicted = "contradicted"
    not_enough_information = "not_enough_information"


class ImageQualityFlag(str, Enum):
    BLURRY = "BLURRY"
    LOW_LIGHT = "LOW_LIGHT"
    CROPPED = "CROPPED"
    OBJECT_MISMATCH = "OBJECT_MISMATCH"


class ParsedClaim(BaseModel):
    user_id: str
    claim_id: str
    conversation_text: str
    object_type: Optional[str] = None
    claimed_issue_type: Optional[str] = None
    object_part: Optional[str] = None


class ImageAnalysisResult(BaseModel):
    image_id: str
    image_path: Path
    visible_object: Optional[str] = None
    visible_issue_type: Optional[str] = None
    object_part: Optional[str] = None
    severity: Optional[str] = None
    image_quality: List[ImageQualityFlag] = Field(default_factory=list)
    confidence: float = 0.0

    @validator("severity", pre=True, always=True)
    def normalize_severity(cls, v):
        if v is None:
            return None
        key = v.lower().strip()
        return SEVERITY_MAPPING.get(key, v)


class EvidenceResult(BaseModel):
    evidence_standard_met: bool
    reason: str
    required_min_images: Optional[int] = None
    provided_image_count: Optional[int] = None
    missing_requirements: List[str] = Field(default_factory=list)


class RiskFlags(BaseModel):
    flags: List[str] = Field(default_factory=list)

    def add(self, flag: str) -> None:
        if flag not in self.flags:
            self.flags.append(flag)


class DecisionResult(BaseModel):
    decision: DecisionLabel
    justification: str
    supporting_image_ids: List[str] = Field(default_factory=list)
    valid_image: bool = True
    severity: Optional[str] = None


class ClaimPipelineResult(BaseModel):
    parsed_claim: ParsedClaim
    image_findings: List[ImageAnalysisResult]
    evidence_result: EvidenceResult
    risk_flags: RiskFlags
    decision: DecisionResult


# Convenience types
ImageFindings = List[ImageAnalysisResult]


def map_issue_to_severity(issue: Optional[str]) -> Optional[str]:
    """Map a detected issue string to canonical severity using config mapping.

    Returns normalized severity label or None if unknown.
    """
    if not issue:
        return None
    k = issue.lower().strip()
    return SEVERITY_MAPPING.get(k)
