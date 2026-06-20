# System Overview

## Input Data

- `dataset/claims.csv`
- `dataset/sample_claims.csv`
- `dataset/evidence_requirements.csv`
- `dataset/user_history.csv`
- `dataset/images/`

## Output Data

- `output.csv`
- `code/evaluation/sample_evaluation_output.csv`
- `code/evaluation/evaluation_report.md`
- `logs/log.txt`

## Workflow

1. Read claims CSV
2. Parse each claim conversation into structured metadata
3. Analyze each image for visual damage signals
4. Validate evidence against requirement rules
5. Compute risk context from user history
6. Decide claim outcome
7. Generate explanation text
8. Write results and logs

## One-Page Architecture Diagram

```text
+---------------------+
|  Input Data Layer   |
+---------------------+
| claims.csv          |
| sample_claims.csv   |
| evidence_requirements.csv |
| user_history.csv    |
| images/             |
+---------------------+
           |
           v
+---------------------------+
| Pipeline Orchestrator     |
| code/main.py              |
+---------------------------+
           |
           v
+---------------------------+     +---------------------------+
| Claim Parser              |     | Image Analyzer            |
| code/claim_parser.py      |     | code/image_analyzer.py    |
| - rule-based extraction   |     | - OpenCV heuristics       |
| - object / issue / part   |     | - blur, edges, lines,     |
|                           |     |   circle detection        |
+---------------------------+     +---------------------------+
           |                               |
           +---------------+---------------+
                           |
                           v
+---------------------------+
| Evidence Validator        |
| code/evidence_validator.py|
| - min image count         |
| - damage visibility check |
+---------------------------+
                           |
                           v
+---------------------------+
| Risk Engine               |
| code/risk_engine.py       |
| - history-based flags     |
| - manual review risk      |
+---------------------------+
                           |
                           v
+---------------------------+
| Decision Engine           |
| code/decision_engine.py   |
| - supported               |
| - contradicted            |
| - not_enough_information  |
+---------------------------+
                           |
                           v
+---------------------------+
| Explanation Engine        |
| code/explanation_engine.py|
| - image-grounded text     |
+---------------------------+
                           |
                           v
+---------------------------+
| Output Writer             |
| code/output_writer.py     |
| - output.csv              |
| - logs/log.txt            |
+---------------------------+
```
