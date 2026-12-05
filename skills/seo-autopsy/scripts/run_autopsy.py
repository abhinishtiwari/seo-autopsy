"""Standalone wrapper to run seo-autopsy directly from the skill folder."""

from __future__ import annotations

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parents[3] / "src"
if SRC_DIR.is_dir() and str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from seo_autopsy.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
