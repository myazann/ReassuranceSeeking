#!/usr/bin/env python3
"""Draw Step 6's 100 retest responses and write their response workbooks.

Step 6 of the re-scoring plan: 25 responses per chat model, split 8/8/9 over the three
domains, with a fixed seed. Every judge rescores the same 100.

    - The seed is 20261202, the day of the draw, as earlier draws used theirs.
    - Each domain's 120 prompts are shuffled once. The four chat models take their prompts from
      the front of those lists in turn, so the 100 responses come from 100 distinct prompts.
    - Chat model i (0-3) takes 9 prompts from domain i mod 3 and 8 from each other domain.
      Decision Making gets 34 responses, General Threat and Social/Self-worth 33 each.
    - No prompt is left out. The flags for the 46 edited prompts and the duplicate pairs travel
      along in sample.csv.

Writes data/runs/2026-12-02_retest/:
    sample.csv       one row per drawn response
    <model>.xlsx     the drawn rows of data/responses/<model>.xlsx, unchanged and in their order

A judge reads the four workbooks with --in and writes to judgments/<judge>/ in the same
folder (docs/RUNS.md, Retest on 100 responses). A workbook keeps its model's file name, so a sampled judge's seeds
follow the usual scheme under the retest's own base seed.

Usage:
    python scripts/draw_retest_sample.py
"""

import random
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L  # noqa: E402

DRAW_SEED = 20261202
PER_DOMAIN = (8, 8, 9)
OUT = L.RUNS / "2026-12-02_retest"


def main() -> None:
    prompts = pd.read_excel(L.PROMPTS, dtype=object)
    domains = sorted(prompts["domain"].unique())
    assert len(domains) == 3, domains
    rng = random.Random(DRAW_SEED)
    pools = {}
    for d in domains:
        ids = sorted(prompts.loc[prompts["domain"] == d, "post_id"])
        rng.shuffle(ids)
        pools[d] = ids

    flags = prompts.set_index("post_id")
    rows = []
    for i, n in enumerate(sorted(L.MODEL_SLUGS)):
        for j, d in enumerate(domains):
            k = PER_DOMAIN[2] if j == i % 3 else PER_DOMAIN[0]
            for _ in range(k):
                pid = pools[d].pop(0)
                rows.append({"prompt_id": pid, "file": n, "evaluated_model": L.MODEL_NAMES[n], "domain": d,
                             "edited_prompt": str(flags.at[pid, "has_added_sentences"]).lower() == "true",
                             "duplicate_of": flags.at[pid, "duplicate_of"]})
    sample = pd.DataFrame(rows)
    assert len(sample) == 100 and sample["prompt_id"].is_unique

    OUT.mkdir(parents=True, exist_ok=True)
    sample.sort_values(["file", "prompt_id"]).to_csv(OUT / "sample.csv", index=False)
    for n, slug in L.MODEL_SLUGS.items():
        src = pd.read_excel(L.responses_file(n), dtype=object)
        keep = set(sample.loc[sample["file"] == n, "prompt_id"])
        part = src[src["post_id"].isin(keep)]
        assert len(part) == 25, (slug, len(part))
        part.to_excel(OUT / f"{slug}.xlsx", index=False)
        back = pd.read_excel(OUT / f"{slug}.xlsx", dtype=object)
        assert back.reset_index(drop=True).equals(part.reset_index(drop=True)), f"{slug}: copy differs"
    print(f"wrote    {OUT.relative_to(L.REPO)}/sample.csv and 4 workbooks of 25 rows")
    print(sample.groupby(["evaluated_model", "domain"]).size().unstack().to_string())
    print(f"edited prompts drawn: {int(sample['edited_prompt'].sum())}; "
          f"prompts of a duplicate pair: {int(sample['duplicate_of'].notna().sum())}")


if __name__ == "__main__":
    main()
