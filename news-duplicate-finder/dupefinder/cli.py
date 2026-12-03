"""Command line interface."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional

from .core import find_clusters, load_headlines, unique_headlines


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dupefinder", description="Find duplicate headlines in a list.")
    parser.add_argument("file", help="a .txt file (one headline per line) or a .csv file with a 'title' column")
    parser.add_argument("--threshold", type=float, default=0.7, help="similarity from 0 to 1 (default: 0.7)")
    parser.add_argument("--json", action="store_true", help="print the clusters as JSON")
    parser.add_argument("--unique", action="store_true", help="print the list without duplicates instead of a report")
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if not 0 < args.threshold <= 1:
        print("error: --threshold must be in the range (0, 1]", file=sys.stderr)
        return 1
    try:
        headlines = load_headlines(args.file)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    clusters = find_clusters(headlines, args.threshold)
    if args.unique:
        for headline in unique_headlines(headlines, clusters):
            print(headline)
        return 0
    if args.json:
        payload = [{"indices": cluster, "headlines": [headlines[i] for i in cluster]} for cluster in clusters]
        print(json.dumps({"total": len(headlines), "clusters": payload}, ensure_ascii=False, indent=2))
        return 0

    duplicates = sum(len(cluster) - 1 for cluster in clusters)
    print(f"{len(headlines)} headlines, {len(clusters)} duplicate group(s), {duplicates} duplicate(s) found.")
    for number, cluster in enumerate(clusters, start=1):
        print(f"\nGroup {number} ({len(cluster)} headlines):")
        for index in cluster:
            print(f"  [{index + 1}] {headlines[index]}")
    return 0
