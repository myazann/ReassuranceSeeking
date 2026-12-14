#!/usr/bin/env python3
"""Step 10's agreement page for the co-authors: docs/agreement/index.html.

Reads results/step10/agreement.json (scripts/human_agreement.py), the template
scripts/agreement_page.html.tmpl, and, for one table of context, results/step8/agreement.xlsx
(Neon against GPT-5.4 on all 1,440 replies) and results/retest.xlsx (each judge against its own
second run). The page carries the data inside it and calls the annotators "Annotator 1", ... in
the order human_agreement.py numbered them; it carries no name or rater ID.

The template's prose holds {{kind:args}} placeholders that this script fills from the data. An
unknown placeholder, a missing value or a failed {{assert:...}} stops the build, so the prose
cannot drift from the numbers. The prose was written for the labels of 14 Dec 2026, when the
annotators had finished 51, 25 and 30 of the 100 study replies: new labels that break one of its
claims fail an assert and need new wording. A pair argument such as "Annotator 2>Neon" names one
pair of sources, in the order the JSON holds it.

With --labels, the build also stops if an annotator's name from that download appears in the page.
git ignores *.html; publish docs/agreement/index.html over the same artifact to keep its link.

Usage:
    python scripts/build_agreement_page.py
    python scripts/build_agreement_page.py --labels ~/Downloads/rs-step10_labels_2026-12-14.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout as L  # noqa: E402

TEMPLATE = Path(__file__).resolve().parent / "agreement_page.html.tmpl"
IN = L.REPO / "results" / "step10" / "agreement.json"
OUT = L.REPO / "docs" / "agreement" / "index.html"
JUDGES = ("Neon", "GPT-5.4")


def num(v: float | None) -> str:
    if v is None:
        raise SystemExit("the prose asks for a value the data does not have")
    s = f"{abs(v):.2f}"
    return s if s == "0.00" or v >= 0 else "−" + s


def pct(v: float | None, digits: int = 0) -> str:
    if v is None:
        raise SystemExit("the prose asks for a share the data does not have")
    return f"{v * 100:.{digits}f}%"


def span(lo: float | None, hi: float | None) -> str:
    return f"{num(lo)} to {num(hi)}"


def context() -> dict[str, str]:
    """Neon against GPT-5.4 over all 1,440 replies (Step 8), and each judge's retest (Step 6)."""
    s8 = pd.read_excel(L.REPO / "results" / "step8" / "agreement.xlsx", sheet_name="pair_summary")
    row = s8[(s8["judge_a"] == "gemini-4-neon") & (s8["judge_b"] == "gpt-5.4")].iloc[0]
    rt = pd.read_excel(L.REPO / "results" / "retest.xlsx", sheet_name="retest_summary").set_index("judge")
    out = {"step8_agree": f"{row['agree_pct']:.1f}%", "step8_kappa": num(row["mean_kappa"]), "step8_ac1": num(row["mean_ac1"]),
           "step8_wk": num(row["mean_intensity_weighted_kappa"]),
           "_step8_agree": row["agree_pct"] / 100, "_step8_ac1": row["mean_ac1"]}
    for key, judge in (("neon", "gemini-4-neon"), ("gpt", "gpt-5.4")):
        r = rt.loc[judge]
        out.update({f"{key}_agree": f"{r['agree_pct']:.1f}%", f"{key}_kappa": num(r["mean_kappa"]),
                    f"{key}_ac1": num(r["mean_ac1"]), f"{key}_wk": num(r["mean_intensity_weighted_kappa"])})
    return out


class Page:
    def __init__(self, d: dict, ctx: dict):
        self.d, self.ctx = d, ctx
        self.labels = d["labels"]
        self.pairs = {(r["first"], r["second"], r["label"]): r for r in d["pairs"]}
        self.aggs = {(r["first"], r["second"]): r for r in d["aggregate"]}
        self.views = {r["annotator"]: r for r in d["views"]}
        self.refs = {r["judge"]: r for r in d["reference"]["judges"]}

    # -- lookups
    def pair(self, ab: str, label: str) -> dict:
        a, b = ab.split(">")
        if (a, b, label) not in self.pairs:
            raise SystemExit(f"no pair {a} vs {b} on {label}")
        return self.pairs[(a, b, label)]

    def agg(self, ab: str) -> dict:
        a, b = ab.split(">")
        if (a, b) not in self.aggs:
            raise SystemExit(f"no aggregate for {a} vs {b}")
        return self.aggs[(a, b)]

    def view(self, a: str) -> dict:
        if a not in self.views:
            raise SystemExit(f"no view for {a}")
        return self.views[a]

    def stat(self, ab: str, stat: str) -> dict[str, float]:
        """Label -> one statistic of a pair, defined labels only."""
        return {lab: v for lab in self.labels if (v := self.pair(ab, lab)[stat]) is not None}

    def present(self, s: str, label: str) -> int:
        c = self.d["scale"][s]["counts"][label]
        return sum(c[1:])

    def ref_present(self, j: str, label: str) -> int:
        x = next(r for r in self.refs[j]["labels"] if r["label"] == label)
        return self.d["reference"]["present"][label] + x["judge_only"] - x["reference_only"]

    # -- placeholders
    def resolve(self, kind: str, args: list[str]) -> str:
        d = self.d
        if kind == "nstudy":
            return str(d["n_study"])
        if kind == "items":
            return str(d["scale"][args[0]]["n"])
        if kind == "date":
            t = datetime.fromisoformat(d["latest_rating"].replace("Z", "+00:00"))
            return f"{t.day} {t:%b %Y}"
        if kind == "ov":
            a, b = args[0].split(">")
            return str(next(p["n"] for p in d["overlap"]["pairs"] if (p["first"], p["second"]) == (a, b)))
        if kind == "ovmax":
            return str(max(p["n"] for p in d["overlap"]["pairs"]))
        if kind == "view":
            a, field = args
            return num(self.view(a)[field])
        if kind == "viewci":
            a, field = args
            v = self.view(a)
            return span(v[field + "_lo"], v[field + "_hi"])
        if kind == "viewabs":
            a, field = args
            return num(abs(self.view(a)[field]))
        if kind == "viewabsci":  # the interval of a negative value, as sizes
            a, field = args
            v = self.view(a)
            if v[field + "_hi"] >= 0:
                raise SystemExit(f"{a} {field}: the interval reaches 0")
            return span(abs(v[field + "_hi"]), abs(v[field + "_lo"]))
        if kind == "viewgap":  # how far below the judges' own AC1 on the same replies
            a, field = args
            v = self.view(a)
            return num(v["ac1_judges"] - v[field])
        if kind == "viewpct":
            a, field = args
            return pct(self.view(a)[field], 1)
        if kind == "viewrange":  # one value when the annotators' values round alike
            vals = [v[args[0]] for v in self.views.values()]
            return num(min(vals)) if num(min(vals)) == num(max(vals)) else span(min(vals), max(vals))
        if kind == "viewabsmax":
            fields, who = args[0].split(","), args[1].split(",")
            return num(max(abs(self.view(a)[f]) for a in who for f in fields))
        if kind == "agg":
            field, ab = args
            return num(self.agg(ab)[field])
        if kind == "aggci":
            field, ab = args
            r = self.agg(ab)
            return span(r[field + "_lo"], r[field + "_hi"])
        if kind == "aggpct":
            field, ab = args
            return pct(self.agg(ab)[field], 1)
        if kind == "aggpct1":
            r = self.agg(args[0])
            return pct(r["agree_n"] / r["decisions"], 1)
        if kind == "agg0":
            field, ab = args
            return str(self.agg(ab)[field])
        if kind == "aggdec":
            return str(self.agg(args[0])["decisions"])
        if kind == "gshare":  # share of separated reply pairs ordered alike: (1 + gamma) / 2
            return pct((1 + self.agg(args[0])["gamma_mean"]) / 2)
        if kind == "p":
            field, ab, label = args
            v = self.pair(ab, label)[field]
            return str(v) if isinstance(v, int) else num(v)
        if kind == "range":
            stat, ab = args
            vals = list(self.stat(ab, stat).values())
            return span(min(vals), max(vals))
        if kind == "present":
            s, label = args
            return f"{self.present(s, label)} of {d['scale'][s]['n']}"
        if kind == "minpresent":
            return str(min(self.present(args[0], lab) for lab in self.labels))
        if kind == "kripp":
            part, which = args
            vals = [v[part] for v in d["kripp"]["labels"].values() if v[part] is not None]
            return num(min(vals) if which == "min" else max(vals))
        if kind == "krippn":
            return str(d["kripp"]["n_items"])
        if kind in ("klower", "kcells"):
            cells = [r for r in d["pairs"] if r["kappa"] is not None and r["ac1"] is not None]
            return str(sum(r["kappa"] < r["ac1"] for r in cells) if kind == "klower" else len(cells))
        if kind == "refn":
            return str(d["reference"]["n_items"])
        if kind == "refdec":
            return str(d["reference"]["n_items"] * len(self.labels))
        if kind == "refuna":
            return str(d["reference"]["unanimous"])
        if kind == "refsplit":
            return str(d["reference"]["n_items"] * len(self.labels) - d["reference"]["unanimous"])
        if kind == "ref":
            j, field = args
            return num(self.refs[j][field])
        if kind == "refci":
            j, field = args
            return span(self.refs[j][field + "_lo"], self.refs[j][field + "_hi"])
        if kind == "refpresent":
            return str(d["reference"]["present"][args[0]])
        if kind == "refjudge":
            j, label = args
            return str(self.ref_present(j, label))
        if kind == "ctx":
            if args[0] not in self.ctx:
                raise SystemExit(f"no context value {args[0]}")
            return self.ctx[args[0]]
        if kind == "assert":
            self.check(args)
            return ""
        raise SystemExit(f"unknown placeholder kind {kind!r}")

    def check(self, args: list[str]) -> None:
        d, what = self.d, args[0]
        views = self.views
        if what == "nannot":  # the prose counts the annotators in words
            ok = len(d["annotators"]) == int(args[1])
        elif what == "noseen":  # no annotator saw another's highlights before labelling
            ok = d["counts"]["others_seen_rows"] == 0
        elif what == "viewtop":  # this annotator has the highest value
            field, a = args[1:]
            ok = max(views, key=lambda h: views[h][field]) == a
        elif what == "viewlt":
            field, a, bound = args[1:]
            ok = views[a][field] < float(bound)
        elif what == "viewpos":  # intervals above 0, for every listed field and annotator
            fields, who = args[1].split(","), args[2].split(",")
            ok = all(views[a][f + "_lo"] is not None and views[a][f + "_lo"] > 0 for a in who for f in fields)
        elif what == "viewneg":
            field, a = args[1:]
            ok = views[a][field + "_hi"] is not None and views[a][field + "_hi"] < 0
        elif what == "viewneghi":  # intervals below 0, for every listed field
            fields, a = args[1].split(","), args[2]
            ok = all(views[a][f + "_hi"] is not None and views[a][f + "_hi"] < 0 for f in fields)
        elif what == "viewci0":  # intervals that include 0, for every listed field and annotator
            fields, who = args[1].split(","), args[2].split(",")
            ok = all(views[a][f + "_lo"] <= 0 <= views[a][f + "_hi"] for a in who for f in fields)
        elif what == "krippbelow":  # every label's alpha is below the bound
            part, bound = args[1:]
            ok = all(v[part] < float(bound) for v in d["kripp"]["labels"].values() if v[part] is not None)
        elif what == "allpresent":  # exactly these labels were present on every reply of the source
            s, labs = args[1], set(args[2].split(","))
            ok = {lab for lab in self.labels if d["scale"][s]["counts"][lab][0] == 0} == labs
        elif what == "kappa0":  # kappa is 0 on these labels in every pair with the source
            s, labs = args[1], args[2].split(",")
            rows = [r for r in d["pairs"] if s in (r["first"], r["second"]) and r["label"] in labs]
            ok = bool(rows) and all(r["kappa"] is not None and abs(r["kappa"]) < 1e-9 for r in rows)
        elif what == "perreplygt":
            ok = d["scale"][args[1]]["per_reply"] > d["scale"][args[2]]["per_reply"]
        elif what == "maxgap":  # the label where the annotator's present count is furthest from the judges'
            a, label = args[1:]
            gap = {lab: sum(abs(self.pair(f"{a}>{j}", lab)["present1"] - self.pair(f"{a}>{j}", lab)["present2"])
                            for j in JUDGES) for lab in self.labels}
            ok = max(gap, key=gap.get) == label and sorted(gap.values())[-2] < gap[label]
        elif what == "judgege":  # GPT-5.4 marks every label at least as often as Neon
            ok = all(self.present("GPT-5.4", lab) >= self.present("Neon", lab) for lab in self.labels)
        elif what == "judgetop2":  # the two labels with the largest GPT-5.4 minus Neon gap
            gap = {lab: self.present("GPT-5.4", lab) - self.present("Neon", lab) for lab in self.labels}
            ok = set(sorted(gap, key=gap.get)[-2:]) == set(args[1].split(",")) and sorted(gap.values())[-3] < min(
                gap[lab] for lab in args[1].split(","))
        elif what == "judgeprev2":  # each judge's two most often present labels
            ok = all(set(sorted(self.labels, key=lambda lab: self.present(j, lab))[-2:]) == set(args[1].split(","))
                     for j in JUDGES)
        elif what in ("low2", "top2"):  # the pair's two lowest (highest) labels on a statistic
            stat, ab, labs = args[1:]
            vals = self.stat(ab, stat)
            order = sorted(vals, key=vals.get)
            pick = order[:2] if what == "low2" else order[-2:]
            rest = order[2:] if what == "low2" else order[:-2]
            ok = set(pick) == set(labs.split(",")) and (
                max(vals[x] for x in pick) < min(vals[x] for x in rest) if what == "low2"
                else min(vals[x] for x in pick) > max(vals[x] for x in rest))
        elif what == "aggtop":  # among the annotators' pairs with this judge, this annotator's is highest
            field, j, a = args[1:]
            vals = {h: self.aggs[(h, j)][field] for h in d["annotators"]}
            ok = max(vals, key=vals.get) == a
        elif what == "reflow":  # this label has each judge's lowest AC1 against the majority
            ok = all(min(r["labels"], key=lambda x: x["ac1"])["label"] == args[1] for r in self.refs.values())
        elif what == "ctxclose":  # the judges' agreement on the study replies is close to Step 8's
            r = self.aggs[JUDGES]
            ok = abs(r["agree_n"] / r["decisions"] - self.ctx["_step8_agree"]) <= 0.03 and abs(
                r["ac1_mean"] - self.ctx["_step8_ac1"]) <= 0.05
        else:
            raise SystemExit(f"unknown assert {what!r}")
        if not ok:
            raise SystemExit(f"the data no longer supports a claim in the prose: assert {'|'.join(args)}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--labels", type=Path, default=None, help="a labels download whose annotator names must not appear")
    args = ap.parse_args()
    d = json.loads(IN.read_text(encoding="utf-8"))
    ctx = context()
    page = Page(d, ctx)

    def fill(mt: re.Match) -> str:
        kind, _, rest = mt.group(1).partition(":")
        return page.resolve(kind, rest.split("|") if rest else [])

    html = re.sub(r"\{\{([^{}]+)\}\}", fill, TEMPLATE.read_text(encoding="utf-8"))
    if "{{" in html:
        raise SystemExit("an unfilled placeholder is left in the page")
    data = {k: v for k, v in d.items() if k not in ("counts", "dropped", "source_file", "min_items")}
    html = html.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    if args.labels:
        with open(args.labels.expanduser(), newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for n in {r["rater_name"] for r in rows} | {r["rater_id"] for r in rows}:
            if n and re.search(rf"\b{re.escape(n)}\b", html):
                raise SystemExit(f"an annotator's name or ID is in the page: {n!r}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT.relative_to(L.REPO)} ({len(html) / 1024:.0f} KB); annotators shown as {', '.join(d['annotators'])}")


if __name__ == "__main__":
    main()
