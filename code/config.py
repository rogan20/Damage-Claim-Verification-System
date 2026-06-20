"""Project configuration and constants for damage claim verification system.

- Paths
- Severity mappings
- Image quality thresholds
- Logging config
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict
import os

# Workspace paths
ROOT = Path.cwd()
# Allow an environment override for the cloned repo path (helps CI/local setup)
_env_repo = os.environ.get("HACKERRANK_REPO")
_default_clone = Path("C:/hackerrank-repo")
_repo_path = Path(_env_repo) if _env_repo else _default_clone

# Prefer the local repository's dataset folder if present.
# Fall back to a cloned repo path or legacy claims/ folder if necessary.
if (Path.cwd() / "dataset").exists():
    DATASET_DIR = Path.cwd() / "dataset"
elif (_repo_path / "dataset").exists():
    DATASET_DIR = _repo_path / "dataset"
else:
    DATASET_DIR = Path.cwd() / "claims"

CODE_DIR = ROOT / "code"
LOGS_DIR = ROOT / "logs"
PROMPTS_DIR = CODE_DIR / "prompts"
OUTPUT_CSV = ROOT / "output.csv"
LOG_FILE = LOGS_DIR / "log.txt"
TRANSCRIPT_LOG_DIR = Path.home() / "hackerrank_orchestrate"
TRANSCRIPT_LOG_FILE = TRANSCRIPT_LOG_DIR / "log.txt"

# Severity mapping from detected issue to normalized severity label
SEVERITY_MAPPING: Dict[str, str] = {
    "scratch": "low",
    "scratchy": "low",
    "dent": "medium",
    "dents": "medium",
    "crack": "high",
    "cracked": "high",
    "broken screen": "high",
    "broken": "high",
    "crushed package": "high",
}

# Image quality thresholds (placeholders; tune with real data)
IMAGE_QUALITY = {
    "min_width": 200,
    "min_height": 200,
    "blur_threshold": 100.0,  # lower is less blurry — used with Laplacian variance
}

STRATEGY_CONFIGS = {
    "default": {
        "blur_threshold": 100.0,
        "lines_threshold": 30,
        "edge_proportion_threshold": 0.02,
    },
    "high_sensitivity": {
        "blur_threshold": 80.0,
        "lines_threshold": 20,
        "edge_proportion_threshold": 0.015,
    },
}

# Allowed decision labels
DECISIONS = {
    "SUPPORTED": "SUPPORTED",
    "CONTRADICTED": "CONTRADICTED",
    "INSUFFICIENT": "INSUFFICIENT",
}

# Image quality flags
IMAGE_QUALITY_FLAGS = ["BLURRY", "LOW_LIGHT", "CROPPED", "OBJECT_MISMATCH"]

# Prompts
CLAIM_PROMPT_PATH = PROMPTS_DIR / "claim_prompt.txt"
IMAGE_PROMPT_PATH = PROMPTS_DIR / "image_prompt.txt"

# Evidence requirements CSV filename (to be located in the provided dataset)
EVIDENCE_REQUIREMENTS_CSV = "evidence_requirements.csv"

# Pydantic config
PYDANTIC_CONFIG = {
    "validate_all": True,
    "arbitrary_types_allowed": True,
}


def ensure_dirs() -> None:
    """Ensure necessary directories exist."""
    for d in (LOGS_DIR, PROMPTS_DIR, CODE_DIR, DATASET_DIR):
        try:
            d.mkdir(parents=True, exist_ok=True)
        except Exception:
            # ignore permission or filesystem issues here; caller can handle
            pass


if __name__ == "__main__":
    ensure_dirs()
