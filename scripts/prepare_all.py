"""Download if needed, then clean, explore, train, and write reports."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.clean_data import main as clean_main
from scripts.download_data import CSV_PATH, download
from scripts.run_eda import main as eda_main
from scripts.train_model import main as train_main
from scripts.write_performance_report import main as report_main


def main() -> None:
    if not CSV_PATH.exists():
        download()
    clean_main()
    eda_main()
    train_main()
    report_main()
    print("Preparation complete.")


if __name__ == "__main__":
    main()
