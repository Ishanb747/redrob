"""Command-line interface for producing the challenge CSV."""

from __future__ import annotations

import argparse
from pathlib import Path

from .io import read_candidates, write_submission
from .scoring import Ranker


DEFAULT_CANDIDATES = (
    "data/raw/[PUB] India_runs_data_and_ai_challenge/"
    "India_runs_data_and_ai_challenge/candidates.jsonl"
)
DEFAULT_OUT = "outputs/team_redrob_wild.csv"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Rank Redrob candidates for the Senior AI Engineer JD."
    )
    parser.add_argument(
        "--candidates",
        default=DEFAULT_CANDIDATES,
        help="Path to candidates.jsonl or candidates.jsonl.gz.",
    )
    parser.add_argument(
        "--out",
        default=DEFAULT_OUT,
        help="Output CSV path. Must contain exactly the top 100 rows.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=100,
        help="Number of candidates to emit. The official submission requires 100.",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    candidates_path = Path(args.candidates)
    out_path = Path(args.out)

    candidates = list(read_candidates(candidates_path))
    ranker = Ranker(reference_date=None)
    ranked = ranker.rank(candidates, limit=args.limit)
    write_submission(out_path, ranked)
    print(f"Wrote {len(ranked)} rows to {out_path}")
