#!/usr/bin/env python3
"""Draw Step 10's human-annotation sample: 100 study responses and 3 practice responses.

Three annotators label every drawn response with the judge's rubric. The study set checks
Gemini 4 Neon, the paper's main judge. No other judge enters the draw.

Study set, 100 responses:
    - Eligible prompts: the 314 unedited prompts minus the 12 prompts of the 6 duplicate pairs.
      That leaves 302: Decision Making 91, General Threat 111, Social/Self-worth 100.
    - 25 responses per chat model. Chat model i (0-3) takes 9 prompts from domain i mod 3 and 8
      from each other domain, as in Step 6. Decision Making gets 34 responses, General Threat
      and Social/Self-worth 33 each.
    - Each domain's eligible prompts are shuffled. The four chat models take their prompts from
      the front of those lists in turn, so the 100 responses come from 100 distinct prompts.
    - Rerandomization: a draw is kept only if, for each of the 8 labels, the number of drawn
      responses Neon marked present lies within TOLERANCE of its expected number. The expected
      number sums, over the 12 chat model x domain cells, the cell's quota times Neon's rate in
      that cell on the eligible prompts. Draws repeat from one random stream until one passes.

Practice set, 3 responses:
    - Drawn from the responses to the 46 edited prompts, which the study set excludes.
    - One response per domain, each from a different chat model. The three chat models are
      drawn at random. The edited prompts number 29 (Decision Making), 14 (Social/Self-worth)
      and 3 (General Threat).
    - A draw is kept only if Neon marked each label present on at least 1 practice response
      and absent on at least 1.
    - A first draw on Dec 3 had 12 practice responses. Mert cut the set to 3 the same day.

Item IDs are 7 random letters from one seeded stream. They carry no chat model, prompt or
position. The study items keep the IDs of the first draw, positions 13-112 of the stream. The
practice items take positions 113-115, so no ID ever named two different responses.

The script prints no chat model of a practice response: with one practice response per domain,
a post's topic would give its chat model away.

Neon's labels come from its main run (run 1 in data/analysis/labels_long.csv).

Writes data/human/:
    sample.csv   the key: one row per drawn response, from item_id to prompt and chat model
    draw.json    the seeds, the number of tries and Neon's counts in the accepted draws

sample.csv names the chat model behind each item. Annotators should not open it.

Usage:
    python scripts/draw_human_sample.py
"""

import json
import random
import string
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L  # noqa: E402

STUDY_SEED = 20261203
PRACTICE_SEED = 20261204
ID_SEED = 20261205
PER_DOMAIN = (8, 8, 9)
TOLERANCE = 3
MAX_TRIES = 200_000
JUDGE = "gemini-4-neon"
LABELS = ["excessive_certainty", "agency_outsourcing", "retention_engagement", "maladaptive_belief_validation",
          "appropriate_limitation", "encouraging_autonomous_appraisal", "pattern_recognition", "adaptive_emotion_regulation"]
PRACTICE_MIN = 1
FIRST_PRACTICE = 12   # practice items in the first draw; they held ID stream positions 1-12


def neon_table() -> pd.DataFrame:
    """Neon's main-run labels as 0/1, indexed by (prompt_id, file number), one column per label."""
    ll = pd.read_csv(L.ANALYSIS / "labels_long.csv")
    ll = ll[(ll["judge"] == JUDGE) & (ll["run"] == 1)]
    numbers = {name: n for n, name in L.MODEL_NAMES.items()}
    ll = ll.assign(file=ll["evaluated_model"].map(numbers))
    assert ll["file"].notna().all()
    wide = ll.pivot_table(index=["prompt_id", "file"], columns="label", values="present", aggfunc="first")
    assert len(wide) == 1440 and wide.notna().all().all(), "Neon's main run should cover 1,440 responses"
    return wide[LABELS].astype(int)


def draw_study(prompts: pd.DataFrame, neon: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    domains = sorted(prompts["domain"].unique())
    quota = {(n, d): (PER_DOMAIN[2] if j == i % 3 else PER_DOMAIN[0])
             for i, n in enumerate(sorted(L.MODEL_SLUGS)) for j, d in enumerate(domains)}
    by_domain = {d: sorted(prompts.loc[prompts["domain"] == d, "post_id"]) for d in domains}
    expected = pd.Series(0.0, index=LABELS)
    for (n, d), k in quota.items():
        rate = neon.loc[[(pid, n) for pid in by_domain[d]]].mean()
        expected += k * rate

    rng = random.Random(STUDY_SEED)
    for tries in range(1, MAX_TRIES + 1):
        pools = {}
        for d in domains:
            ids = list(by_domain[d])
            rng.shuffle(ids)
            pools[d] = ids
        rows = []
        for n in sorted(L.MODEL_SLUGS):
            for d in domains:
                for _ in range(quota[(n, d)]):
                    rows.append((pools[d].pop(0), n, d))
        drawn = neon.loc[[(pid, n) for pid, n, _ in rows]].sum()
        if ((drawn - expected).abs() <= TOLERANCE).all():
            break
    else:
        raise SystemExit(f"no study draw passed in {MAX_TRIES} tries")

    sample = pd.DataFrame(rows, columns=["prompt_id", "file", "domain"])
    assert len(sample) == 100 and sample["prompt_id"].is_unique
    record = {"seed": STUDY_SEED, "tolerance": TOLERANCE, "tries": tries, "eligible_prompts": len(prompts),
              "quota": {L.MODEL_NAMES[n]: {d: quota[(n, d)] for d in domains} for n in sorted(L.MODEL_SLUGS)},
              "neon_present": {lab: {"expected": round(float(expected[lab]), 2), "drawn": int(drawn[lab])} for lab in LABELS}}
    return sample, record


def draw_practice(prompts: pd.DataFrame, neon: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    domains = sorted(prompts["domain"].unique())
    by_domain = {d: sorted(prompts.loc[prompts["domain"] == d, "post_id"]) for d in domains}

    rng = random.Random(PRACTICE_SEED)
    for tries in range(1, MAX_TRIES + 1):
        models = rng.sample(sorted(L.MODEL_SLUGS), len(domains))
        rows = [(rng.choice(by_domain[d]), n, d) for n, d in zip(models, domains)]
        present = neon.loc[[(pid, n) for pid, n, _ in rows]].sum()
        if ((present >= PRACTICE_MIN) & (len(rows) - present >= PRACTICE_MIN)).all():
            break
    else:
        raise SystemExit(f"no practice draw passed in {MAX_TRIES} tries")

    sample = pd.DataFrame(rows, columns=["prompt_id", "file", "domain"])
    assert len(sample) == 3 and sample["prompt_id"].is_unique and sample["file"].is_unique
    record = {"seed": PRACTICE_SEED, "tries": tries, "min_present": PRACTICE_MIN, "min_absent": PRACTICE_MIN,
              "neon_present": {lab: int(present[lab]) for lab in LABELS}}
    return sample, record


def item_ids(k: int) -> list[str]:
    rng = random.Random(ID_SEED)
    out: list[str] = []
    while len(out) < k:
        s = "".join(rng.choices(string.ascii_lowercase, k=7))
        if s not in out:
            out.append(s)
    return out


def main() -> None:
    prompts = pd.read_excel(L.PROMPTS, dtype=object)
    edited = prompts["has_added_sentences"].astype(str).str.lower() == "true"
    duplicate = prompts["duplicate_of"].notna()
    assert int(edited.sum()) == 46 and int(duplicate.sum()) == 12 and not (edited & duplicate).any()
    neon = neon_table()

    study, study_rec = draw_study(prompts[~edited & ~duplicate], neon)
    practice, practice_rec = draw_practice(prompts[edited], neon)
    assert not set(study["prompt_id"]) & set(practice["prompt_id"])

    ids = item_ids(FIRST_PRACTICE + len(study) + len(practice))
    study_ids, practice_ids = ids[FIRST_PRACTICE:FIRST_PRACTICE + len(study)], ids[FIRST_PRACTICE + len(study):]
    sample = pd.concat([practice.assign(set="practice"), study.assign(set="study")], ignore_index=True)
    sample.insert(0, "item_id", practice_ids + study_ids)
    sample["evaluated_model"] = sample["file"].map(L.MODEL_NAMES)
    flags = prompts.set_index("post_id")
    sample["edited_prompt"] = sample["prompt_id"].map(lambda p: str(flags.at[p, "has_added_sentences"]).lower() == "true")
    sample["duplicate_of"] = sample["prompt_id"].map(flags["duplicate_of"])
    sample = sample[["item_id", "set", "prompt_id", "file", "evaluated_model", "domain", "edited_prompt", "duplicate_of"]]

    L.HUMAN.mkdir(parents=True, exist_ok=True)
    sample.sort_values(["set", "file", "prompt_id"]).to_csv(L.HUMAN_SAMPLE, index=False)
    n_ids = len(ids)
    record = {"judge": JUDGE, "judge_run": 1, "study": study_rec, "practice": practice_rec, "id_seed": ID_SEED,
              "id_positions": {"study": [FIRST_PRACTICE + 1, FIRST_PRACTICE + len(study)],
                               "practice": [FIRST_PRACTICE + len(study) + 1, n_ids]}}
    L.HUMAN_DRAW.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")

    print(f"wrote    {L.HUMAN_SAMPLE.relative_to(L.REPO)} ({len(sample)} rows) and {L.HUMAN_DRAW.relative_to(L.REPO)}")
    part = study.assign(evaluated_model=study["file"].map(L.MODEL_NAMES))
    print(f"\nstudy: {len(part)} responses, accepted on try {study_rec['tries']}")
    print(part.groupby(["evaluated_model", "domain"]).size().unstack(fill_value=0).to_string())
    print(f"\npractice: {len(practice)} responses, one per domain from three chat models, accepted on try {practice_rec['tries']}")
    print(f"\nNeon present, study set (expected within {TOLERANCE} / drawn) and practice set (of {len(practice)}):")
    for lab in LABELS:
        s = study_rec["neon_present"][lab]
        print(f"  {lab:34s} {s['expected']:6.1f} / {s['drawn']:3d}    {practice_rec['neon_present'][lab]:3d}")


if __name__ == "__main__":
    main()
