"""Input and output helpers."""

from __future__ import annotations

import csv
import gzip
import json
from pathlib import Path
from typing import Iterable, Iterator

from .scoring import RankedCandidate


def read_candidates(path: Path) -> Iterator[dict]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def write_submission(path: Path, ranked: Iterable[RankedCandidate]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for item in ranked:
            writer.writerow(
                [
                    item.candidate_id,
                    item.rank,
                    f"{item.score:.6f}",
                    item.reasoning,
                ]
            )
