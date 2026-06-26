#!/usr/bin/env python3
"""Print a compact view of the generated top candidates."""

from __future__ import annotations

import csv
import sys
from pathlib import Path


def main() -> None:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "outputs/team_h2s.csv")
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if int(row["rank"]) > 15:
                break
            print(f"{row['rank']:>3} {row['candidate_id']} {row['score']} {row['reasoning']}")


if __name__ == "__main__":
    main()
