"""Recreate final verification evidence without rebuilding dataset artifacts or predictors."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from threadpoolctl import threadpool_limits

from src.verification import run_verification


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hash-archives", action="store_true", help="Verify all seven compressed source checksums")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with threadpool_limits(limits=4):
        run_verification(args.hash_archives)
