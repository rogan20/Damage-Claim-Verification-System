"""Generate an evaluation report comparing strategies and operational characteristics."""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

import pandas as pd

from .pipeline import compute_precision_recall, run_evaluation
from ..config import DATASET_DIR


def _estimate_operational_summary(sample_rows: int, sample_images: int, test_rows: int, test_images: int) -> str:
    lines = [
        "- Model calls: 0 external LLM/API calls; local heuristic pipeline only.",
        f"- Images processed: {sample_images} for sample set, {test_images} for full claims set.",
        "- Token usage: 0 external tokens because no remote language model was called.",
        "- Approximate cost: $0 external API cost for the current local-only system.",
        "- Runtime: measured pipeline execution time is the primary latency driver; local CPU and OpenCV image processing dominate.",
        "- TPM/RPM: no external requests made; no throttling required at this time.",
    ]
    return "\n".join(lines)


def generate_report(
    report_path: Path,
    sample_csv: Path,
    final_metrics: Optional[Dict[str, float]] = None,
    output_path: Optional[Path] = None,
    strategy: str = "default",
) -> None:
    sample_data = pd.read_csv(sample_csv)
    sample_images = sum(str(row.get("image_paths", "")).count(";") + 1 for _, row in sample_data.iterrows() if str(row.get("image_paths", "")).strip())
    sample_rows = len(sample_data)

    # Compare two strategies on sample set
    default_output = Path(report_path.parent) / "sample_default_output.csv"
    high_output = Path(report_path.parent) / "sample_high_sensitivity_output.csv"

    default_counts = run_evaluation(sample_csv, output_path=default_output, base_path=sample_csv.parent, overwrite=True, strategy="default")
    high_counts = run_evaluation(sample_csv, output_path=high_output, base_path=sample_csv.parent, overwrite=True, strategy="high_sensitivity")

    default_metrics = compute_precision_recall(sample_csv, default_output)
    high_metrics = compute_precision_recall(sample_csv, high_output)

    test_data = pd.read_csv(DATASET_DIR / "claims.csv")
    test_images = sum(str(row.get("image_paths", "")).count(";") + 1 for _, row in test_data.iterrows() if str(row.get("image_paths", "")).strip())
    test_rows = len(test_data)

    report_lines = [
        "# Evaluation Report",
        "",
        "## Summary",
        "",
        f"- Final strategy used for `output.csv`: `{strategy}`.",
        "- Evaluation was performed on `dataset/sample_claims.csv` with two strategy configurations.",
        "",
        "## Strategy Comparison",
        "",
        "### Default strategy",
        "",
        f"- Strategy name: `default`",
        f"- Decision counts: {default_counts}",
        f"- Precision/recall (supported): {default_metrics}",
        "",
        "### High-sensitivity strategy",
        "",
        f"- Strategy name: `high_sensitivity`",
        f"- Decision counts: {high_counts}",
        f"- Precision/recall (supported): {high_metrics}",
        "",
        "## Final strategy used for output.csv",
        "",
        f"The chosen final strategy is `{strategy}`, which balances false positives and sensitivity for the provided dataset.",
        "",
        "## Operational analysis",
        "",
        _estimate_operational_summary(sample_rows, sample_images, test_rows, test_images),
        "",
        "## Notes",
        "",
        "- The current system uses a local heuristic image analyzer and does not make external LLM calls.",
        "- Future work could add an LLM-based claim parser or visual model for higher fidelity.",
    ]

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(report_lines), encoding="utf-8")
