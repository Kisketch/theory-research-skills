#!/usr/bin/env python3
"""Add a referee from another model family (Codex, Gemini, a local model) to the panel.

Seats that are fresh sessions of the same model share its blind spots; a seat run by another model family
catches some of them. Its report enters the same pipeline as every other seat: it must follow the finding
format, and each fatal or major point is cross-examined by a panel seat before it counts. A point with no
claim, no step and no evidence is lowered to minor.

    external.py run SEAT --with codex|gemini|claude [--dry-run] [--yes] [--dir REVIEW_DIR]

It sends the seat's brief and the text of the submission's .tex/.md/.txt/.lean/.py files to that model's
provider, so it runs only with --yes or when panel.toml [external] enabled = true. The model gets the text
on stdin and no tools that write. Output: reports/SEAT@MODEL.md.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rp import ALL_SEATS, SKILL, find_dir, panel, submission_files  # noqa: E402

CMD = {
    "codex": ["codex", "exec", "--sandbox", "read-only", "--skip-git-repo-check", "--ephemeral", "-"],
    "gemini": ["gemini", "-p", "Follow the instructions on stdin."],
    "claude": ["claude", "-p", "--tools", "", "--permission-mode", "plan"],
}
TEXT = {".tex", ".md", ".txt", ".lean", ".py", ".bib", ".csv", ".json", ".toml", ".m", ".jl", ".sage"}
MAX_BYTES = 400_000


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir")
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("run")
    p.add_argument("seat", choices=ALL_SEATS)
    p.add_argument("--with", dest="model", required=True)
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--yes", action="store_true")
    a = ap.parse_args()
    d = find_dir(Path(a.dir or ".").resolve())
    cfg = panel(d)
    ext = cfg.get("external", {})
    cmd = ext.get(f"{a.model}_command") or CMD.get(a.model)
    if not cmd:
        sys.exit(f"external: no command for {a.model}; set {a.model}_command in panel.toml [external]")
    if not (a.yes or ext.get("enabled")) and not a.dry_run:
        sys.exit("external: this sends the submission's text to another provider; pass --yes (the human asked) "
                 "or set [external] enabled = true")
    sub = Path(cfg["panel"]["submission"])
    guide = (SKILL / "references" / "seats" / f"{a.seat}.md").read_text(encoding="utf-8")
    rules = (SKILL / "references" / "severity.md").read_text(encoding="utf-8")
    tpl = (SKILL / "templates" / "seat-report.md").read_text(encoding="utf-8")
    parts = [f"You are the `{a.seat}` referee on a strict review panel. Answer ONLY with the report, in the "
             "template's format. Do not edit anything.", "# Seat guide", guide, "# Rules", rules,
             "# Report template", tpl, "# Claim map", (d / "claims.json").read_text(encoding="utf-8"),
             "# Notation", (d / "notation.md").read_text(encoding="utf-8"), "# Submission files"]
    total = 0
    for f in submission_files(sub, d):
        if f.suffix not in TEXT:
            continue
        body = f.read_text(encoding="utf-8", errors="replace")
        total += len(body)
        if total > MAX_BYTES:
            parts.append(f"(stopped: more than {MAX_BYTES} bytes of text; the rest is not included)")
            break
        parts += [f"## {f.relative_to(sub)}", "```", body, "```"]
    prompt = "\n\n".join(parts)
    out = d / "reports" / f"{a.seat}@{a.model}.md"
    if a.dry_run:
        print(f"would run: {' '.join(cmd)}  ({len(prompt)} characters on stdin) -> {out}")
        return
    if not shutil.which(cmd[0]):
        sys.exit(f"external: `{cmd[0]}` is not on PATH")
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=ext.get("timeout_s", 1800))
    if r.returncode != 0 or not r.stdout.strip():
        sys.exit(f"external: {a.model} failed: {(r.stderr or r.stdout)[:400]}")
    out.write_text(r.stdout, encoding="utf-8")
    print(f"wrote {out}; its fatal and major points join `rp.py xexam plan` like any seat's")


if __name__ == "__main__":
    main()
