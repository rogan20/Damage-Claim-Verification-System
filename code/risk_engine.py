"""Risk Engine: compute risk flags from user history without overriding image evidence.

Flags:
- LOW_HISTORY_RISK
- HIGH_FREQUENCY_CLAIMS
- PREVIOUS_SIMILAR_CLAIMS

Exposes `compute_risk_flags(user_id, parsed_claim, history_path=None)`
"""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

import pandas as pd

from .models import RiskFlags, ParsedClaim


def _load_history(base_path: Optional[Path] = None) -> pd.DataFrame:
    if base_path is None:
        base_path = Path.cwd()
    p = base_path / "user_history.csv"
    if p.exists():
        try:
            return pd.read_csv(p)
        except Exception:
            return pd.DataFrame()
    return pd.DataFrame()


def compute_risk_flags(user_id: str, parsed_claim: ParsedClaim, base_path: Optional[Path] = None) -> RiskFlags:
    df = _load_history(base_path)
    flags = RiskFlags()

    if df.empty:
        return flags

    # Basic metrics
    user_rows = df[df["user_id"].astype(str) == str(user_id)]
    total_claims = len(user_rows)

    if total_claims == 0:
        return flags

    # High frequency: more than 3 claims in last 365 days (if date present)
    try:
        if "date" in user_rows.columns:
            user_rows["date"] = pd.to_datetime(user_rows["date"], errors="coerce")
            recent = user_rows[user_rows["date"] >= (pd.Timestamp.now() - pd.Timedelta(days=365))]
            if len(recent) > 3:
                flags.add("manual_review_required")
        else:
            if total_claims > 5:
                flags.add("manual_review_required")
    except Exception:
        if total_claims > 5:
            flags.add("manual_review_required")

    # Previous similar: same object_type and issue
    similar = 0
    if not user_rows.empty:
        for _, r in user_rows.iterrows():
            obj = str(r.get("object_type", "")).lower()
            issue = str(r.get("issue_type", "")).lower()
            if parsed_claim.object_type and parsed_claim.claimed_issue_type:
                if parsed_claim.object_type.lower() in obj and parsed_claim.claimed_issue_type.lower() in issue:
                    similar += 1
        if similar > 0:
            flags.add("user_history_risk")

    return flags
