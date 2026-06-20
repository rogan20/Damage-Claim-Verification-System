Damage Claim Verification System
================================

Overview
--------
This repository contains a modular, multi-modal damage claim verification pipeline implemented in Python 3.11. The pipeline processes claims (text + images) and produces an `output.csv` with structured decisions and explanations.

Project layout
--------------
code/
- main.py           - pipeline runner
- config.py         - constants and paths
- models.py         - Pydantic models and enums
- claim_parser.py   - extract structured claim info from conversation
- image_analyzer.py - OpenCV/Pillow-based image analyzer (VisionModel interface)
- evidence_validator.py - validate image findings vs evidence requirements
- risk_engine.py    - compute risk flags from user history
- decision_engine.py - make final decision
- explanation_engine.py - generate concise image-grounded explanations
- evaluation.py     - run evaluation over claims and compute metrics
- output_writer.py  - write final `output.csv`
- logger.py         - append structured logs to `logs/log.txt`
- prompts/          - LLM prompt templates (for future integration)
- logs/log.txt      - runtime log

Getting started
---------------
1. Create a virtual environment (recommended) and activate it.

Windows (cmd):

```bash
python -m venv .venv
.venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Place the dataset under the repository root in a `dataset/` folder with:
   - `claims.csv`
   - `sample_claims.csv`
   - `evidence_requirements.csv`
   - `user_history.csv`
   - `images/`

4. Run the pipeline:

```bash
python -m code.main --claims dataset/claims.csv
```

5. Run evaluation:

```bash
python -m code.evaluation.main --sample --output code/evaluation/sample_evaluation_output.csv --expected dataset/sample_claims.csv --report
```

6. Results:
- `output.csv` will be created/updated in the repository root.
- `code/evaluation/sample_evaluation_output.csv` will contain sample evaluation predictions.
- `code/evaluation/evaluation_report.md` will be generated when `--report` is used.
- `logs/log.txt` contains structured runtime logs for each processed claim.
- Shared transcript log: `%USERPROFILE%\hackerrank_orchestrate\log.txt` on Windows (or `$HOME/hackerrank_orchestrate/log.txt` on macOS/Linux).

Repository readiness
-------------------
- This project includes a `.gitignore` to exclude generated outputs, logs, local Python artifacts, virtual environments, and OS metadata.
- The `LICENSE` file is provided with an MIT template; update the copyright owner before publishing.
- Do not commit runtime artifacts such as `output.csv`, `logs/`, or local environment folders.

Notes
-----
- Images are analyzed using heuristic OpenCV rules; a `VisionModel` interface in `code/image_analyzer.py` allows swapping in learned multimodal models later.
- User history is used only to add risk context and never to override image evidence.
- Evidence requirements are read from `evidence_requirements.csv` if present.

Next steps
----------
- Integrate an LLM or visual model for higher-quality image understanding.
- Add unit tests and CI steps.
- Tune thresholds for blur/edges using real dataset.

License
-------
MIT License (see `LICENSE`)
