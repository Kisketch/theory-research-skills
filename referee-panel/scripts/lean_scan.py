#!/usr/bin/env python3
"""Static scan of the formal files in a submission, for the `formal` seat.

    lean_scan.py [--dir REVIEW_DIR] [--build]

It does three things and writes the result to lean_scan.md in the review folder:

1. Finds what can carry a proof without proving it: `sorry`, `admit`, new `axiom`s, `native_decide`,
   `implemented_by` / `extern`, `unsafe`, `opaque` definitions, `set_option ... debug.skipKernelTC`,
   local `instance`s that replace a Mathlib one, `macro`/`elab` rules that redefine a tactic, and Coq/Isabelle
   equivalents (`Admitted`, `Axiom`, `oops`, `sorry`).
2. For every claim in claims.json with a `formal` name, prints the paper's statement next to the formal
   statement (the declaration up to `:=`), so the seat can compare quantifiers, hypotheses, types and edge
   cases. A name that is not found is reported.
3. With --build and `lake` on PATH: runs `lake build` and `#print axioms` for each named theorem. The only
   acceptable axioms are propext, Classical.choice and Quot.sound.

This is a scan. Whether the formal statement says what the paper says is the formal seat's judgement.
If research-os is installed next to this skill, its `lean_audit.py verify` is the stronger check: use it too.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rp import find_dir, load_json, panel, submission_files  # noqa: E402

PATTERNS = [
    (r"\bsorry\b", "sorry"), (r"\badmit\b", "admit"), (r"^\s*(private\s+)?axiom\s+\w", "new axiom"),
    (r"\bnative_decide\b", "native_decide (trusts the compiler)"), (r"@\[\s*(implemented_by|extern)\b", "implemented_by/extern"),
    (r"^\s*unsafe\s", "unsafe"), (r"^\s*opaque\s", "opaque definition"),
    (r"debug\.skipKernelTC|maxRecDepth\s+0", "kernel check switched off"),
    (r"^\s*(local\s+)?instance\b.*(priority\s*:=\s*high|\(priority)", "high-priority local instance"),
    (r"^\s*(macro|elab|macro_rules|elab_rules)\b", "macro/elab (may redefine a tactic)"),
    (r"\bAdmitted\.", "Coq Admitted"), (r"^\s*Axiom\s", "Coq Axiom"), (r"\boops\b", "Isabelle oops"),
]
OK_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
DECL = re.compile(r"^\s*(?:@\[[^\]]*\]\s*)?(?:private\s+|protected\s+|noncomputable\s+)*"
                  r"(theorem|lemma|def|abbrev|instance|example)\s+([\w.'«»]+)", re.M)


def strip_comments(text: str) -> str:
    text = re.sub(r"/-.*?-/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    return re.sub(r"--[^\n]*", "", text)


def declaration(text: str, name: str) -> str | None:
    short = name.split(".")[-1]
    for m in DECL.finditer(text):
        if m.group(2) in (name, short) or m.group(2).endswith("." + short):
            rest = text[m.start():]
            end = rest.find(":=")
            w = rest.find(" where")
            if end < 0 or (0 <= w < end):
                end = w if w >= 0 else min(len(rest), 600)
            return re.sub(r"\s+", " ", rest[:end]).strip()
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir")
    ap.add_argument("--build", action="store_true")
    a = ap.parse_args()
    d = find_dir(Path(a.dir or ".").resolve())
    cfg = panel(d)
    sub = Path(cfg["panel"]["submission"])
    files = [p for p in submission_files(sub, d) if p.suffix in (".lean", ".v", ".thy", ".agda")]
    out = ["Static scan (lean_scan.py):", ""]
    hits = []
    texts = {}
    for p in files:
        raw = p.read_text(encoding="utf-8", errors="replace")
        texts[p] = strip_comments(raw)
        for i, line in enumerate(texts[p].splitlines(), 1):
            for pat, what in PATTERNS:
                if re.search(pat, line, re.M):
                    hits.append(f"- {p.relative_to(sub)}:{i}: {what}: `{line.strip()[:100]}`")
    out += [f"- {len(files)} formal files"] + (hits or ["- nothing that carries a proof without proving it"])
    out += ["", "| claim | paper statement | formal name | formal statement |", "|---|---|---|---|"]
    claims = load_json(d / "claims.json", {"claims": []})["claims"]
    missing = []
    for c in claims:
        name = c.get("formal")
        if not name:
            if c.get("formally_verified_claimed"):
                missing.append(f"- {c['id']}: the paper says it is formally verified, but names no formal theorem")
            continue
        found = None
        for p, t in texts.items():
            found = declaration(t, name)
            if found:
                break
        if not found:
            missing.append(f"- {c['id']}: `{name}` not found in the formal files")
        st = c["statement"].replace("|", "\\|").replace("\n", " ")
        out.append(f"| {c['id']} | {st[:160]} | `{name}` | `{(found or 'NOT FOUND')[:220].replace('|', '/')}` |")
    out += [""] + missing
    unmapped = [c["id"] for c in claims if c.get("headline") and not c.get("formal")]
    if files and unmapped:
        out.append(f"- headline claims with no formal counterpart: {', '.join(unmapped)} "
                   "(fine if the paper does not claim them as formalised)")
    if a.build:
        lake = shutil.which("lake")
        root = next((p.parent for p in files if (p.parent / "lakefile.lean").exists()
                     or (p.parent / "lakefile.toml").exists()), None)
        if not lake or root is None:
            out.append("- build: skipped (no `lake` on PATH or no lakefile)")
        else:
            r = subprocess.run([lake, "build"], cwd=root, capture_output=True, text=True)
            out.append(f"- lake build: {'ok' if r.returncode == 0 else 'FAILED'}")
            names = [c["formal"] for c in claims if c.get("formal")]
            if r.returncode == 0 and names:
                mods = sorted({str(p.relative_to(root).with_suffix("")).replace("/", ".") for p in files
                               if p.suffix == ".lean" and root in p.parents})
                with tempfile.NamedTemporaryFile("w", suffix=".lean", dir=root, delete=False) as tf:
                    tf.write("\n".join(f"import {m}" for m in mods) + "\n" +
                             "\n".join(f"#print axioms {n}" for n in names) + "\n")
                r2 = subprocess.run([lake, "env", "lean", tf.name], cwd=root, capture_output=True, text=True)
                Path(tf.name).unlink()
                for n, block in zip(names, re.split(r"(?=^'.*' depends on axioms)", r2.stdout, flags=re.M)[1:]):
                    ax = set(re.findall(r"[\w.]+", block.split("axioms", 1)[-1])) - OK_AXIOMS
                    out.append(f"- `{n}` axioms beyond the standard three: {', '.join(sorted(ax)) or 'none'}")
                if r2.returncode != 0:
                    out.append("- #print axioms FAILED: " + (r2.stderr or r2.stdout)[:300])
    (d / "lean_scan.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
