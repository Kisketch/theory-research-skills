#!/usr/bin/env python3
"""Keep the paper's claims the size of the results: no small lemma sold as a breakthrough.

Every sentence of the paper that claims something (we prove, we resolve, the first, complete, all cases,
significant, a unified theory, N theorems formalized, ...) must point at the ledger with a marker on the
same line or in the same paragraph:

    We prove that every ... \\cref{thm:main}.   % claim: C012
    All 69 branches are closed.                % count: python tools/research-os/ledger.py status --count verified

and the ledger decides whether the words fit:

  P1  a claim sentence without a `% claim:` marker
  P2  the marked claim is not verified (not promoted through the gate), or is CONDITIONAL and the sentence
      does not say so ("assuming", "conditional on")
  P3  strong words beyond the size the red team gave the claim (`ledger.py size`): words of the "major"
      tier (breakthrough, resolve/settle a conjecture, complete classification, unified theory, ...) need
      size major; "significant" words need significant or major; any strong word needs a size at all
  P4  a number of theorems, lemmas, cases, branches, fields or formalized statements without a
      `% count:` command, or a command whose output does not contain that number. Counts come from one
      source of truth (the ledger, lean_audit), never from a hand-kept table.

    paper_claims.py paper/main.tex [--root .]

Exit code 1 if anything is reported. Words in the abstract and the introduction are checked the same way
as anywhere else.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _store as st  # noqa: E402

SIZES = ("minor", "moderate", "significant", "major")
CLAIM = re.compile(r"\b(we (prove|show|establish|obtain|resolve|settle|determine|classify|confirm|disprove|"
                   r"answer|derive|give a proof)|our (main )?(result|theorem)s? (show|prove|establish|resolve)|"
                   r"this (paper|work) (proves|shows|establishes|resolves|settles))\b", re.I)
TIERS = [
    ("major", re.compile(r"\b(breakthrough|landmark|revolutionar\w*|paradigm|definitive(ly)?|grand|"
                         r"unified theory|theory of everything|"
                         r"(resolv|settl)\w* (the|a|this|an|long[- ]standing|famous|open) [\w\- ]{0,30}"
                         r"(conjecture|problem|question)|complete (classification|solution|resolution|answer)|"
                         r"once and for all|fully (solve|resolve|settle)\w*|first[- ]ever|for the first time in history)\b", re.I)),
    ("significant", re.compile(r"\b(significant(ly)?|substantial(ly)?|major|far[- ]reaching|powerful|dramatic(ally)?|"
                               r"remarkabl[ey]|striking|novel (framework|paradigm|theory)|new paradigm|"
                               r"strong(ly)? improv\w*|state[- ]of[- ]the[- ]art|first (to|exponential|polynomial|"
                               r"nontrivial|proof|result))\b", re.I)),
]
COUNT = re.compile(r"\b(\d[\d,]*\+?)\s+(?:\w+[- ]){0,3}?(theorems?|lemmas?|statements?|cases|branches|"
                   r"fields|characteristics|formali[sz]ed|verified|certificates|instances|subcases|configurations)\b", re.I)


def strip(t):
    return t


def paragraphs(tex):
    m = re.search(r"\\begin\{document\}(.*?)(\\end\{document\}|$)", tex, re.S)
    body = m.group(1) if m else tex
    body = re.sub(r"\\begin\{(thebibliography|equation\*?|align\*?)\}.*?\\end\{\1\}", "", body, flags=re.S)
    return [p for p in re.split(r"\n\s*\n", body) if p.strip()]


def sentences(par):
    text = re.sub(r"(?<!\\)%[^\n]*", " ", par)
    text = " ".join(text.split())
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\\])", text) if s.strip()]


def markers(par, kind):
    return re.findall(rf"%\s*{kind}:\s*([^\n]+)", par)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tex")
    ap.add_argument("--root")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve() if a.root else st.find_root(Path(a.tex).resolve().parent)
    import ledger
    C = ledger.claims(root)
    tex = Path(a.tex).read_text(encoding="utf-8", errors="replace")
    findings = []
    for par in paragraphs(tex):
        claim_ids = [x.strip() for m in markers(par, "claim") for x in re.split(r"[,\s]+", m) if x.strip()]
        count_cmds = [m.strip() for m in markers(par, "count")]
        count_out = None
        for s in sentences(par):
            short = s[:100] + ("..." if len(s) > 100 else "")
            tier = next((t for t, rx in TIERS if rx.search(s)), None)
            is_claim = bool(CLAIM.search(s)) or tier is not None
            if is_claim:
                if not claim_ids:
                    findings.append(("P1", f"claim without a ledger marker (% claim: C###): {short}"))
                for cid in claim_ids:
                    c = C.get(cid)
                    if c is None:
                        findings.append(("P2", f"{cid} is not in the ledger: {short}"))
                        continue
                    if c["status"] != "verified":
                        findings.append(("P2", f"{cid} is {c['status']}, not verified: the paper may only claim "
                                               f"what passed the gate: {short}"))
                    if c.get("assumes") and not re.search(r"assum|conditional|if .* holds", s, re.I):
                        findings.append(("P2", f"{cid} is CONDITIONAL on {', '.join(c['assumes'])} and the "
                                               f"sentence does not say so: {short}"))
                    if tier:
                        size = c["size"]["size"] if c.get("size") else None
                        word = next(rx.search(s).group(0) for t, rx in TIERS if t == tier and rx.search(s))
                        if size is None:
                            findings.append(("P3", f"'{word}' needs a size from the red team "
                                                   f"(ledger.py size {cid} ...): {short}"))
                        elif SIZES.index(size) < SIZES.index(tier):
                            findings.append(("P3", f"'{word}' is {tier}-tier wording, but the red team rated {cid} "
                                                   f"{size} ({c['size']['why'][:80]}). Describe it by comparison "
                                                   f"with what was known instead: {short}"))
            for m in COUNT.finditer(s):
                num = m.group(1).replace(",", "").rstrip("+")
                if int(num) < 10:
                    continue
                if not count_cmds:
                    findings.append(("P4", f"the count '{m.group(0)}' has no `% count: <command>` that produces "
                                           f"it: {short}"))
                    continue
                if count_out is None:
                    count_out = ""
                    for cmd in count_cmds:
                        r = subprocess.run(cmd, shell=True, cwd=root, capture_output=True, text=True, timeout=600)
                        count_out += r.stdout + r.stderr
                if not re.search(rf"(?<![\d,]){re.escape(num)}(?![\d,])", count_out.replace(",", "")):
                    findings.append(("P4", f"the count {num} is not in the output of {count_cmds}: the number in "
                                           f"the paper and the source of truth disagree: {short}"))
    for code, msg in findings:
        print(f"{code} {msg}")
    print(f"paper_claims: {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
