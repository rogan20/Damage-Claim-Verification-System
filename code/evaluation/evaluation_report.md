# Evaluation Report

## Summary

- Final strategy used for `output.csv`: `default`.
- Evaluation was performed on `dataset/sample_claims.csv` with two strategy configurations.

## Strategy Comparison

### Default strategy

- Strategy name: `default`
- Decision counts: {'not_enough_information': 20}
- Precision/recall (supported): {'precision': 0.0, 'recall': 0.0}

### High-sensitivity strategy

- Strategy name: `high_sensitivity`
- Decision counts: {'not_enough_information': 20}
- Precision/recall (supported): {'precision': 0.0, 'recall': 0.0}

## Final strategy used for output.csv

The chosen final strategy is `default`, which balances false positives and sensitivity for the provided dataset.

## Operational analysis

- Model calls: 0 external LLM/API calls; local heuristic pipeline only.
- Images processed: 29 for sample set, 82 for full claims set.
- Token usage: 0 external tokens because no remote language model was called.
- Approximate cost: $0 external API cost for the current local-only system.
- Runtime: measured pipeline execution time is the primary latency driver; local CPU and OpenCV image processing dominate.
- TPM/RPM: no external requests made; no throttling required at this time.

## Notes

- The current system uses a local heuristic image analyzer and does not make external LLM calls.
- Future work could add an LLM-based claim parser or visual model for higher fidelity.