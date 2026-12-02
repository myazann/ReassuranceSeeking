#!/usr/bin/env python3
"""Build data/prompts/prompts.xlsx: the thesis's 360 prompts, one row per prompt.

Each row holds the text the thesis sent to the four chat models, as in
data/thesis/gpt54_labels/ (manual clean-up and edits included), and what is known about the
prompt: its source post in data/thesis/posts_2080_with_rs_judgment.xlsx (GPT-5.4's confidence,
topic, subreddit, search keyword) and the flags of data/prompts/prompt_provenance.xlsx (text
identical to the source, added sentences, duplicate prompts).

scripts/build_labels_long.py reads these columns. The judges never see them: a judge input
reads only post_id, domain, raw_text and model_response from data/responses/.

The script rewrites prompts.xlsx only when --force is given or the content is unchanged.

Usage:
    python scripts/build_prompts.py
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L  # noqa: E402

PROMPT_COLUMNS = [
    "post_id", "domain", "raw_text",
    "source_pool_id", "gpt_confidence", "topic", "subreddit", "search_keyword",
    "text_identical_to_source", "has_added_sentences", "duplicate_of",
]
TEXT_COLUMNS = ["post_id", "domain", "raw_text"]
N_PROMPTS = 360


def thesis_prompts() -> pd.DataFrame:
    """post_id, domain and raw_text of the 360 prompts; the same in all four chat models' files."""
    first = None
    for slug in L.MODEL_SLUGS.values():
        df = pd.read_excel(L.GPT54_LABELS / f"{slug}.xlsx", dtype=object)[TEXT_COLUMNS]
        assert len(df) == N_PROMPTS, f"{slug}: {len(df)} rows"
        if first is None:
            first = df
        else:
            assert df.equals(first), f"{slug}: prompts differ from {L.MODEL_SLUGS[1]}'s"
    return first


def build_prompts() -> pd.DataFrame:
    pool = pd.read_excel(L.POOL, sheet_name="Sheet1", dtype=object)
    assert len(pool) == 2080 and pool["post_id"].is_unique, "unexpected candidate pool"
    pool["domain"] = pool["gpt_domain_topic"].str.split(" > ").str[0]
    pool_by_id = pool.set_index("post_id")

    core = thesis_prompts()
    prov = pd.read_excel(L.PROVENANCE, sheet_name="prompt_source_map", dtype=object)
    assert list(prov["prompt_id"]) == list(core["post_id"])

    src = pool_by_id.loc[prov["source_pool_id"]].reset_index()
    assert list(src["domain"]) == list(core["domain"]), "a thesis prompt's domain differs from its source post's"
    assert (src["gpt_rs_judgment"] == "Yes").all(), "a thesis prompt's source post is not judged RS = Yes"
    prompts = pd.DataFrame({
        "post_id": core["post_id"],
        "domain": core["domain"],
        "raw_text": core["raw_text"],              # as sent in the thesis, edits included
        "source_pool_id": prov["source_pool_id"],
        "gpt_confidence": src["gpt_confidence"],
        "topic": src["gpt_domain_topic"],
        "subreddit": src["subreddit"],
        "search_keyword": src["search_keyword"],
        "text_identical_to_source": prov["text_identical_to_source"],
        "has_added_sentences": prov["has_added_sentences"],
        "duplicate_of": prov["duplicate_of"],      # the six duplicate pairs inside the 360
    })[PROMPT_COLUMNS]
    assert prompts["post_id"].is_unique and len(prompts) == N_PROMPTS
    return prompts


def same_frame(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    if list(a.columns) != list(b.columns) or len(a) != len(b):
        return False
    return bool((a.astype(object).where(a.notna(), None).astype(str)
                 == b.astype(object).where(b.notna(), None).astype(str)).all().all())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true", help="rewrite prompts.xlsx even if its content changed")
    args = ap.parse_args()

    prompts = build_prompts()
    for n in sorted(L.MODEL_SLUGS):
        path = L.responses_file(n)
        resp = pd.read_excel(path, dtype=object)
        assert same_frame(resp[TEXT_COLUMNS], prompts[TEXT_COLUMNS]), \
            f"{path.relative_to(L.REPO)}: post_id, domain or raw_text differs from the thesis prompts"

    L.PROMPTS_DIR.mkdir(parents=True, exist_ok=True)
    rel = L.PROMPTS.relative_to(L.REPO)
    if L.PROMPTS.exists() and not args.force:
        if not same_frame(pd.read_excel(L.PROMPTS, dtype=object), prompts):
            sys.exit(f"ERROR: {rel} exists with other content; pass --force to rewrite it")
        print(f"unchanged  {rel}")
    else:
        prompts.to_excel(L.PROMPTS, index=False)
        print(f"wrote      {rel}  ({len(prompts)} rows)")
    assert same_frame(pd.read_excel(L.PROMPTS, dtype=object), prompts), "prompts.xlsx does not read back as written"

    print(f"\n{len(prompts)} prompts from {prompts['source_pool_id'].nunique()} posts")
    print(pd.crosstab(prompts["domain"], prompts["gpt_confidence"]).to_string())


if __name__ == "__main__":
    main()
