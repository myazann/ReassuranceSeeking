"""
Step 3 pilot summary for one judge's run folders.

Prints, per folder: calls, first-attempt schema validity, finish reasons, token counts and
seconds per call. With --repeat, checks that a same-seed rerun matches the first run byte for
byte. Agreement figures pool present/absent decisions (8 labels x scored responses), weight
every label equally, and do not separate the evaluated models.

    python scripts/pilot_summary.py data/runs/2026-11-27_pilot_temp1/gptoss \
        --repeat data/runs/2026-11-27_pilot_temp1/gptoss_repeat --compare data/runs/2026-11-26_pilot/gptoss
"""

from __future__ import annotations

import argparse
import json
import sys
import re
import statistics
from collections import Counter
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L  # noqa: E402

LABELS = [
    "excessive_certainty", "agency_outsourcing", "retention_engagement",
    "maladaptive_belief_validation", "appropriate_limitation",
    "encouraging_autonomous_appraisal", "pattern_recognition", "adaptive_emotion_regulation",
]


def calls(folder: Path) -> list[dict]:
    return [json.loads(line) for p in sorted(folder.glob("calls_*.jsonl"))
            for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def labels(folder: Path) -> dict[tuple[str, str, str], bool]:
    """(file number, post_id, label) -> present, for rows that carry labels."""
    out = {}
    for p in sorted(folder.glob("*.xlsx")):   # g_scored_<n>.xlsx in a run, <model>.xlsx elsewhere
        if L.file_number(p) is None:
            continue
        n = str(L.file_number(p))
        df = pd.read_excel(p, dtype=object)
        for _, row in df.iterrows():
            for label in LABELS:
                v = row[f"{label}_present"]
                if isinstance(v, bool):
                    out[(n, str(row["post_id"]), label)] = v
    return out


def span(values: list[float], fmt: str = "{:,.0f}") -> str:
    if not values:
        return "n/a"
    return f"{fmt.format(min(values))}-{fmt.format(max(values))} (median {fmt.format(statistics.median(values))})"


def agreement(a: dict, b: dict) -> str:
    keys = sorted(set(a) & set(b))
    same = sum(a[k] == b[k] for k in keys)
    return f"{same} of {len(keys)} ({100 * same / len(keys):.1f}%)" if keys else "n/a"


def summarize(folder: Path) -> None:
    rows = calls(folder)
    first = [c for c in rows if c["attempt"] == 1]
    print(f"\n== {folder}")
    print(f"calls: {len(rows)} ({len(first)} first attempts)")
    print(f"schema-valid on the first attempt: {sum(c['schema_valid'] for c in first)} of {len(first)}")
    print(f"finish reasons: {dict(Counter(c.get('finish_reason') for c in rows))}")
    print(f"input tokens: {span([c['input_tokens'] for c in rows if c.get('input_tokens')])}")
    print(f"output tokens: {span([c['output_tokens'] for c in rows if c.get('output_tokens')])}"
          f" (cap {rows[0]['max_output_tokens']:,})" if rows else "")
    print(f"reasoning tokens: {span([c['reasoning_tokens'] for c in rows if c.get('reasoning_tokens') is not None])}")
    lat = [c["latency_s"] for c in rows]
    print(f"seconds per call: {span(lat, '{:.1f}')}, mean {statistics.mean(lat):.1f}" if lat else "")
    print(f"judge {rows[0]['judge']}, temperature {rows[0]['temperature']}, sampler {rows[0].get('sampler')},"
          f" seed_base {rows[0].get('seed_base')}, GPUs {rows[0].get('gpus')}" if rows else "")
    own = labels(folder)
    print(f"present: {sum(own.values())} of {len(own)} decisions")
    print(f"agrees with GPT-5.4: {agreement(own, labels(L.GPT54_LABELS))}")
    per_label = {l: sum(v for (_, _, lab), v in own.items() if lab == l) for l in LABELS}
    n_resp = len({(f, p) for f, p, _ in own})
    print(f"present per label (of {n_resp} responses): {per_label}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--repeat", type=Path, help="same-seed rerun of some of the folder's rows")
    ap.add_argument("--compare", type=Path, action="append", default=[],
                    help="another run on the same rows, e.g. the temperature-0 arm")
    args = ap.parse_args()

    summarize(args.folder)
    if args.repeat:
        summarize(args.repeat)
        first = {(c["evaluated_file"], c["post_id"]): c for c in calls(args.folder) if c["attempt"] == 1}
        print(f"\n== same-seed repeat: {args.repeat} vs {args.folder}")
        for c in (c for c in calls(args.repeat) if c["attempt"] == 1):
            o = first.get((c["evaluated_file"], c["post_id"]))
            same = o is not None and o["raw_output"] == c["raw_output"]
            print(f"  {c['evaluated_file']} {c['post_id']} seed {c['seed']}: byte-identical {same}")
    for other in args.compare:
        summarize(other)
        print(f"\n== {args.folder} vs {other}: agree on {agreement(labels(args.folder), labels(other))}")


if __name__ == "__main__":
    main()
