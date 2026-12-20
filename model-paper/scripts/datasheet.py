#!/usr/bin/env python3
"""Keep every number in a modelling paper's data table traceable, and label the ones nobody measured.

A decision matrix mixes numbers of very different standing: a benchmark score from the benchmark's own
leaderboard, a price from the vendor's page, a figure copied from a blog that copied it from somewhere, and
a 0-100 "rubric" score the authors made up. Printed in one table titled "verified", they all look alike.
The data sheet records, cell by cell, what each number is and where it came from; the checker finds the
gaps; the table writer marks the cells nobody measured.

    datasheet.py check data/sheet.csv [--primary-domains example.com,...] [--max-age-days 400]
    datasheet.py matrix data/sheet.csv -o data/matrix.csv          # wide matrix for decision_audit.py
    datasheet.py table data/sheet.csv -o paper/tab-data.tex [--caption "..."]

sheet.csv columns (one row per cell of the decision matrix):
    alternative, criterion, value, unit, kind, source, version, accessed, note
kind:    measured  - a number someone measured under stated conditions (benchmark score, latency)
         official  - a number the supplier publishes (price, context length, release date)
         derived   - computed by you from other cells (say how in note)
         estimate  - your estimate of a quantity that exists but was not found (say how in note)
         rubric    - a score you assigned on a scale you defined (the rubric must be in the paper)
source:  a DOI, an arXiv id, a URL, or a bibliography key; empty only for derived/rubric/estimate
version: what makes two numbers comparable: benchmark version or date window, model snapshot, settings
         (e.g. "LiveCodeBench v5 2024-08..2025-02; thinking on"). Cells of one criterion with different
         versions are not comparable.
accessed: YYYY-MM-DD the source was read

Checks (FLAG = fix before the paper goes out; NOTE = report it in the paper):
  S1  a measured/official cell with no source
  S2  rubric and estimate cells: count, share per criterion, and whether a note explains each one
  S3  one criterion whose cells carry different versions or settings (or some with a version, some without)
  S4  a measured cell sourced from a page that is neither primary (DOI, arXiv, the benchmark's or supplier's
      own site, --primary-domains) nor a paper: aggregator and blog numbers are leads to the primary source
  S5  a cell with no access date, or older than --max-age-days on a fast-moving subject
  S6  a derived cell with no note saying how it was computed
Exit code 1 if anything is flagged. Standard library only.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

KINDS = {"measured", "official", "derived", "estimate", "rubric"}
# Pages that publish their own numbers. Extend with --primary-domains (the benchmark's site, the supplier's docs).
PRIMARY = ["doi.org", "arxiv.org", "openreview.net", "aclanthology.org", "proceedings.mlr.press", "papers.nips.cc",
           "neurips.cc", "ieeexplore.ieee.org", "dl.acm.org", "link.springer.com", "sciencedirect.com",
           "nature.com", "github.com", "huggingface.co", "openai.com", "platform.openai.com", "ai.google.dev",
           "cloud.google.com", "deepmind.google", "blog.google", "anthropic.com", "docs.anthropic.com",
           "alibabacloud.com", "qwenlm.github.io", "qwen.ai", "deepseek.com", "api-docs.deepseek.com",
           "mistral.ai", "meta.com", "ai.meta.com", "livebench.ai", "livecodebench.github.io", "lmarena.ai",
           "europa.eu", "eur-lex.europa.eu", "gov.cn", "who.int", "worldbank.org", "oecd.org", "imf.org",
           "stats.gov.cn", "census.gov", "eurostat.ec.europa.eu"]
ID_RE = re.compile(r"^(10\.\d{4,9}/\S+|doi:\S+|arxiv:\S+|\d{4}\.\d{4,5}(v\d+)?)$", re.I)


def host(src):
    m = re.match(r"https?://([^/]+)", src.strip(), re.I)
    return m.group(1).lower() if m else ""


def is_primary(src, extra):
    s = src.strip()
    if not s:
        return False
    if ID_RE.match(s):
        return True
    h = host(s)
    if not h:
        return True                            # a bibliography key: ref_audit/pdf_audit check it
    for d in PRIMARY + extra:
        if h == d or h.endswith("." + d):
            return True
    return False


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    need = {"alternative", "criterion", "value", "kind", "source"}
    if not rows or not need <= set(rows[0]):
        sys.exit(f"{path}: needs columns {', '.join(sorted(need))} (plus unit, version, accessed, note)")
    for i, r in enumerate(rows, 2):
        r["_line"] = i
        for k in ("unit", "version", "accessed", "note"):
            r[k] = (r.get(k) or "").strip()
        r["kind"] = r["kind"].strip().lower()
        if r["kind"] not in KINDS:
            sys.exit(f"{path}:{i}: kind {r['kind']!r} is not one of {', '.join(sorted(KINDS))}")
        try:
            r["_v"] = float(r["value"])
        except ValueError:
            sys.exit(f"{path}:{i}: value {r['value']!r} is not a number")
    return rows


def check(a):
    rows = load(a.sheet)
    extra = [d.strip().lower() for d in a.primary_domains.split(",") if d.strip()]
    flags, notes = [], []
    by_crit = defaultdict(list)
    for r in rows:
        by_crit[r["criterion"]].append(r)
        where = f"line {r['_line']} ({r['alternative']}, {r['criterion']})"
        if r["kind"] in ("measured", "official") and not r["source"].strip():
            flags.append(f"S1  {where}: {r['kind']} value {r['value']} has no source")
        if r["kind"] in ("rubric", "estimate") and not r["note"]:
            flags.append(f"S2  {where}: {r['kind']} value with no note saying how it was assigned")
        if r["kind"] == "derived" and not r["note"]:
            flags.append(f"S6  {where}: derived value with no note saying how it was computed")
        if r["kind"] == "measured" and r["source"].strip() and not is_primary(r["source"], extra):
            flags.append(f"S4  {where}: measured value taken from {host(r['source']) or r['source']}, which is not "
                         "a primary source. Find the number on the benchmark's or supplier's own page or paper, "
                         "or add that domain with --primary-domains if it is the primary source")
        if r["kind"] in ("measured", "official"):
            if not r["accessed"]:
                notes.append(f"S5  {where}: no access date")
            else:
                try:
                    age = (date.today() - date.fromisoformat(r["accessed"])).days
                    if age > a.max_age_days:
                        notes.append(f"S5  {where}: read {age} days ago; on a fast-moving subject, check again")
                except ValueError:
                    flags.append(f"S5  {where}: accessed {r['accessed']!r} is not YYYY-MM-DD")
    total_sub = 0
    for c, rs in by_crit.items():
        sub = [r for r in rs if r["kind"] in ("rubric", "estimate")]
        total_sub += len(sub)
        if sub:
            notes.append(f"S2  criterion {c}: {len(sub)} of {len(rs)} cells are "
                         + "/".join(sorted({r['kind'] for r in sub}))
                         + " values; mark them in every table and never call the table 'verified'")
        meas = [r for r in rs if r["kind"] in ("measured", "official")]
        vers = {r["version"] for r in meas}
        if len(vers) > 1:
            shown = ", ".join(sorted(repr(v) if v else "(none)" for v in vers))
            flags.append(f"S3  criterion {c}: its cells come from different versions or settings ({shown}); "
                         "values measured under different conditions are not comparable")
    alts = sorted({r["alternative"] for r in rows})
    crits = list(dict.fromkeys(r["criterion"] for r in rows))
    for al in alts:
        have = {r["criterion"] for r in rows if r["alternative"] == al}
        for c in crits:
            if c not in have:
                flags.append(f"S0  {al} has no value for {c}")
    print(f"{len(rows)} cells, {len(alts)} alternatives, {len(crits)} criteria; "
          f"{total_sub} rubric/estimate cells ({total_sub / max(len(rows), 1):.0%})")
    for t in notes:
        print("NOTE " + t)
    for t in flags:
        print("FLAG " + t)
    print(f"{len(flags)} flag(s), {len(notes)} note(s)")
    return 1 if flags else 0


def wide(rows):
    alts = list(dict.fromkeys(r["alternative"] for r in rows))
    crits = list(dict.fromkeys(r["criterion"] for r in rows))
    cell = {(r["alternative"], r["criterion"]): r for r in rows}
    return alts, crits, cell


def matrix(a):
    alts, crits, cell = wide(load(a.sheet))
    with open(a.output, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["alternative"] + crits)
        for al in alts:
            w.writerow([al] + [cell[(al, c)]["value"] if (al, c) in cell else "" for c in crits])
    print(f"wrote {a.output}")
    return 0


def tex_escape(s):
    return re.sub(r"([&%$#_{}])", r"\\\1", s)


def table(a):
    alts, crits, cell = wide(load(a.sheet))
    marks = {"rubric": r"\textsuperscript{\dag}", "estimate": r"\textsuperscript{\ddag}",
             "derived": r"\textsuperscript{*}"}
    used = set()
    L = [r"\begin{table}[t]", r"\centering", r"\small",
         r"\caption{" + (a.caption or "Decision matrix and the standing of each value.") + "}",
         r"\begin{tabular}{l" + "r" * len(alts) + "}", r"\toprule",
         "Criterion & " + " & ".join(tex_escape(x) for x in alts) + r" \\", r"\midrule"]
    for c in crits:
        unit = next((cell[(al, c)]["unit"] for al in alts if (al, c) in cell and cell[(al, c)]["unit"]), "")
        vals = []
        for al in alts:
            r = cell.get((al, c))
            if not r:
                vals.append("--")
                continue
            m = marks.get(r["kind"], "")
            if m:
                used.add(r["kind"])
            vals.append(tex_escape(r["value"]) + m)
        name = tex_escape(c) + (f" ({tex_escape(unit)})" if unit else "")
        L.append(name + " & " + " & ".join(vals) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    foot = []
    if "rubric" in used:
        foot.append(r"\textsuperscript{\dag}\,score assigned by the authors on the rubric of Section~\ref{sec:rubric}")
    if "estimate" in used:
        foot.append(r"\textsuperscript{\ddag}\,authors' estimate (method in the text)")
    if "derived" in used:
        foot.append(r"\textsuperscript{*}\,computed from other entries")
    if foot:
        L.append(r"\par\smallskip\footnotesize " + "; ".join(foot) + ". Unmarked values are published measurements "
                 "or supplier figures; their sources are listed in the data appendix.")
    L.append(r"\end{table}")
    Path(a.output).write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {a.output}" + ("" if not used else f" ({', '.join(sorted(used))} cells marked)"))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("sheet")
    c.add_argument("--primary-domains", default="")
    c.add_argument("--max-age-days", type=int, default=400)
    m = sub.add_parser("matrix")
    m.add_argument("sheet")
    m.add_argument("-o", "--output", required=True)
    t = sub.add_parser("table")
    t.add_argument("sheet")
    t.add_argument("-o", "--output", required=True)
    t.add_argument("--caption", default="")
    a = p.parse_args(argv)
    return {"check": check, "matrix": matrix, "table": table}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
