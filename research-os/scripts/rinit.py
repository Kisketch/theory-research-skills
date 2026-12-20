#!/usr/bin/env python3
"""Create a research-os project folder, or add the structure to an existing one.

    rinit.py new  <folder> --title "3x3 matrix multiplication rank" [--git]
    rinit.py adopt <existing-folder> [--git]   # adds missing folders and files only

`adopt` never moves, renames, overwrites or deletes anything. It writes
IMPORT-INVENTORY.md listing every existing file (path, size, sha256 for files
under 200 MB) so the old material can be sorted into the new layout by hand or
by an agent, one logged step at a time.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "templates" / "project"
TOOLS = ["_store.py", "rlog.py", "ledger.py", "kb.py", "lean_audit.py", "bets.py", "goal.py", "generalize.py", "paper_claims.py", "guard_writes.py", "stop_gate.py", "seeds/heuristics.jsonl"]
sys.path.insert(0, str(HERE))
import _store as st  # noqa: E402


def copy_template(dst: Path, overwrite: bool) -> list[str]:
    made = []
    for src in sorted(TEMPLATE.rglob("*")):
        rel = src.relative_to(TEMPLATE)
        out = dst / rel
        if src.is_dir():
            out.mkdir(parents=True, exist_ok=True)
        elif overwrite or not out.exists():
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, out)
            made.append(str(rel))
    tdir = dst / "tools" / "research-os"
    tdir.mkdir(parents=True, exist_ok=True)
    for t in TOOLS:
        (tdir / t).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(HERE / t, tdir / t)
        made.append(f"tools/research-os/{t}")
    return made


def inventory(root: Path, existing: list[Path]):
    L = ["# Import inventory", "", "Files that were in this folder before research-os was added.",
         "Sort them into the layout one step at a time and log each move (rlog.py).", "",
         "| Path | Size | sha256 (first 16) |", "|---|---|---|"]
    total = 0
    for p in existing:
        size = p.stat().st_size
        total += size
        h = st.sha256_file(p)[:16] if size < 200 * 2**20 else "(large: hash separately)"
        L.append(f"| `{p.relative_to(root)}` | {size:,} | {h} |")
    L += ["", f"{len(existing)} files, {total / 2**20:.1f} MB in total."]
    (root / "IMPORT-INVENTORY.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["new", "adopt"])
    ap.add_argument("folder")
    ap.add_argument("--title", default="")
    ap.add_argument("--git", action="store_true", help="git init (if not already a repository)")
    a = ap.parse_args(argv)
    root = Path(a.folder).resolve()
    if a.mode == "new":
        if root.exists() and any(root.iterdir()):
            sys.exit(f"{root} is not empty: use `adopt` to add the structure to an existing folder")
        root.mkdir(parents=True, exist_ok=True)
        made = copy_template(root, overwrite=True)
        if a.title:
            r = root / "RESEARCH.md"
            r.write_text(r.read_text(encoding="utf-8").replace("# Research charter", f"# Research charter: {a.title}", 1),
                         encoding="utf-8")
    else:
        if not root.is_dir():
            sys.exit(f"{root} is not a folder")
        existing = [p for p in sorted(root.rglob("*")) if p.is_file() and ".git" not in p.parts]
        made = copy_template(root, overwrite=False)
        inventory(root, existing)
        made.append("IMPORT-INVENTORY.md")
    if not (root / "knowledge" / "entries.jsonl").exists():
        subprocess.run([sys.executable, str(root / "tools/research-os/kb.py"), "--root", str(root), "seed"], check=True)
    if a.git and not (root / ".git").exists():
        subprocess.run(["git", "init", "-q", str(root)], check=True)
    print(f"{a.mode}: {root}")
    print(f"  {len(made)} files written (nothing existing was overwritten)" if a.mode == "adopt"
          else f"  {len(made)} files written")
    print("  next: fill in RESEARCH.md with the human (phase P0), then `python tools/research-os/rlog.py step open S01 ...`")


if __name__ == "__main__":
    main()
