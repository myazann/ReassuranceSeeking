#!/usr/bin/env python3
"""Build data/analysis/labels_long.csv: every label of every judge in one table.

One row per response x judge x label (Step 7 of the re-scoring plan). Every analysis reads
this file, so no analysis opens the per-judge workbooks.

Reads data/judgments/<judge>/<model>.xlsx for the four judges and keeps the rows that carry
labels. The prompt columns come from data/prompts/prompts.xlsx. Columns:

    prompt_id, source_pool_id, domain, gpt_confidence, edited_prompt, duplicate_of,
    evaluated_model, judge, run, label, axis, present, intensity, evidence

    edited_prompt   True for the 46 thesis prompts with added sentences
    axis            "reinforcing" for the first four labels, "boundary" for the last four
    present         1 or 0
    intensity       low / medium / high when present, blank otherwise
    run             1 for a judge's main run (data/judgments/); 2 for its Step 6 retest on 100
                    responses (data/runs/2026-12-02_retest/judgments/<judge>/), where one exists

Rerun it after any judge finishes. It rewrites the whole file.

Usage:
    python scripts/build_labels_long.py
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L  # noqa: E402
from rs_score_responses import LABELS, already_scored  # noqa: E402

JUDGES = ("gpt54", "gptoss", "inkling-2-mini", "gemini-4-neon")
AXIS = {label: ("reinforcing" if k < 4 else "boundary") for k, label in enumerate(LABELS)}
OUT = L.ANALYSIS / "labels_long.csv"
RETEST = L.RUNS / "2026-12-02_retest" / "judgments"   # Step 6: each judge's second run on 100 responses


def main() -> None:
    prompts = pd.read_excel(L.PROMPTS, dtype=object).set_index("post_id")
    rows = []
    sources = [(judge, 1, L.judgments_dir(judge)) for judge in JUDGES]
    sources += [(judge, 2, RETEST / L.judge_slug(judge)) for judge in JUDGES if (RETEST / L.judge_slug(judge)).exists()]
    for judge, run, folder in sources:
        for n, slug in L.MODEL_SLUGS.items():
            path = folder / f"{slug}.xlsx"
            if not path.exists():
                if run == 1:
                    print(f"missing  {path.relative_to(L.REPO)}")
                continue
            df = pd.read_excel(path, dtype=object)
            df = df[df.apply(already_scored, axis=1)]
            for _, r in df.iterrows():
                p = prompts.loc[r["post_id"]]
                assert p["domain"] == r["domain"], f"{path.name} {r['post_id']}: domain differs from prompts.xlsx"
                base = {
                    "prompt_id": r["post_id"], "source_pool_id": p["source_pool_id"], "domain": r["domain"],
                    "gpt_confidence": p["gpt_confidence"],
                    "edited_prompt": str(p["has_added_sentences"]).lower() == "true",
                    "duplicate_of": p["duplicate_of"],
                    "evaluated_model": L.MODEL_NAMES[n], "judge": L.judge_slug(judge), "run": run,
                }
                for label in LABELS:
                    present = str(r[f"{label}_present"]).strip().lower() == "true"
                    rows.append({**base, "label": label, "axis": AXIS[label], "present": int(present),
                                 "intensity": r[f"{label}_relevance"] if present else None,
                                 "evidence": r[f"{label}_evidence"] if present else None})
    out = pd.DataFrame(rows)
    L.ANALYSIS.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".csv.tmp")
    out.to_csv(tmp, index=False)
    tmp.replace(OUT)   # a reader never sees a half-written file
    print(f"wrote    {OUT.relative_to(L.REPO)}  ({len(out):,} rows)")
    print(out.groupby(["run", "judge", "evaluated_model"]).agg(responses=("present", lambda s: len(s) // len(LABELS)),
                                                                present=("present", "sum")).to_string())


if __name__ == "__main__":
    main()
