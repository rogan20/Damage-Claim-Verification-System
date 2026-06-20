"""Command-line evaluation entry point for the damage claim verification system."""
from __future__ import annotations

import argparse
from pathlib import Path

from .pipeline import compute_precision_recall, run_evaluation
from ..config import DATASET_DIR


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--claims", "-c", default=None, help="Path to claims CSV")
    ap.add_argument("--sample", "-s", action="store_true", help="Evaluate using sample_claims.csv")
    ap.add_argument("--output", "-o", default=None, help="Path to write evaluation output CSV")
    ap.add_argument("--expected", "-x", default=None, help="Expected label CSV for precision/recall")
    ap.add_argument("--strategy", default="default", choices=["default", "high_sensitivity"], help="Image analysis strategy")
    ap.add_argument("--report", action="store_true", help="Generate evaluation report")
    args = ap.parse_args()

    claims_path = Path(args.claims) if args.claims else (DATASET_DIR / ("sample_claims.csv" if args.sample else "claims.csv"))
    output_path = Path(args.output) if args.output else Path.cwd() / "evaluation_output.csv"

    counts = run_evaluation(claims_path, output_path=output_path, base_path=claims_path.parent, overwrite=True, strategy=args.strategy)
    print("Evaluation counts:")
    for label, count in counts.items():
        print(f"  {label}: {count}")

    metrics = None
    if args.expected:
        metrics = compute_precision_recall(Path(args.expected), output_path)
        print("Precision/recall:")
        for key, value in metrics.items():
            print(f"  {key}: {value:.4f}")

    print(f"Wrote evaluation output to: {output_path}")

    if args.report:
        from .report import generate_report

        report_path = Path.cwd() / "code" / "evaluation" / "evaluation_report.md"
        generate_report(
            report_path=report_path,
            sample_csv=DATASET_DIR / "sample_claims.csv",
            final_metrics=metrics,
            output_path=output_path,
            strategy=args.strategy,
        )
        print(f"Generated evaluation report at: {report_path}")


if __name__ == "__main__":
    main()
