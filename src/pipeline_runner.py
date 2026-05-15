"""
Optional wrapper around x-algorithm/phoenix/run_pipeline.py.

Set USE_LIVE_MODEL=1 and ensure artifacts are extracted per phoenix/README.md.
Falls back gracefully when JAX/artifacts are unavailable.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
X_ALGO = ROOT / "x-algorithm"
PHOENIX = X_ALGO / "phoenix"
ARTIFACTS = PHOENIX / "artifacts" / "oss-phoenix-artifacts"


def artifacts_available() -> bool:
    return (ARTIFACTS / "ranker" / "model_params.npz").exists()


def run_live_pipeline(top_k: int = 30) -> tuple[bool, str]:
    if not artifacts_available():
        return False, (
            "Phoenix artifacts not found. Download oss-phoenix-artifacts.zip from "
            "x-algorithm/phoenix/artifacts/ (Git LFS), extract to "
            "x-algorithm/phoenix/artifacts/oss-phoenix-artifacts/"
        )

    cmd = [
        sys.executable,
        str(PHOENIX / "run_pipeline.py"),
        "--artifacts_dir",
        str(ARTIFACTS),
        "--top_k_display",
        str(top_k),
    ]
    env = {**os.environ, "PYTHONPATH": str(PHOENIX)}
    try:
        result = subprocess.run(
            cmd,
            cwd=str(PHOENIX),
            env=env,
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
        if result.returncode == 0:
            return True, result.stdout[-8000:] if len(result.stdout) > 8000 else result.stdout
        return False, result.stderr or result.stdout
    except subprocess.TimeoutExpired:
        return False, "Pipeline timed out after 600s"
    except Exception as e:
        return False, str(e)


def status_message() -> str:
    if artifacts_available():
        return "Live Phoenix model: artifacts detected"
    return "Demo mode: synthetic predictions (artifacts not installed)"
