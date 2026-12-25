#!/usr/bin/env python3
"""Compare reading a whole decisions.yaml with reading one entry. Counts tokens exactly (o200k).

Usage: python validation/scripts/entry_size.py <project> [<project> ...]
"""

import statistics
import sys
from pathlib import Path

import tiktoken
import yaml

encoding = tiktoken.get_encoding("o200k_base")


def tokens(text: str) -> int:
    return len(encoding.encode(text, disallowed_special=()))


for project in sys.argv[1:]:
    text = (Path(project) / ".ai" / "decisions.yaml").read_text(encoding="utf-8")
    decisions = yaml.safe_load(text)["decisions"]
    sizes = [
        tokens(yaml.safe_dump({key: entry}, sort_keys=False, allow_unicode=True, width=100))
        for key, entry in decisions.items()
    ]
    print(f"{project}: {len(sizes)} decisions, whole file {tokens(text)}, typical entry {int(statistics.median(sizes))}")
