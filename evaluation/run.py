"""
Thin top-level entry point matching the exact command requested in the
project spec (`python -m evaluation.run`). The real implementation lives in
ml/evaluation/run.py, grouped there with the rest of the ML code per the
project's directory structure (backend/ + ml/ + frontend/).

Usage:
    DATABASE_URL=sqlite:///./dev.db python -m evaluation.run --k 10
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from ml.evaluation.run import evaluate  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--k", type=int, default=10)
    args = parser.parse_args()
    evaluate(k=args.k)
