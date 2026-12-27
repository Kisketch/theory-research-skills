#!/usr/bin/env python3
"""What the project needs installed, and whether it is there: Python and its libraries, Lean and Mathlib,
LaTeX, and the sandbox used to replay Lean proofs. Each item says when it is needed, and the check looks at the
project to decide whether that time is now (a Lean file in formal/, a .tex file in paper/, ...).

    env_check.py            # every item, with what to install
    env_check.py --brief    # one line, plus a line for each item that is missing and needed now

`state.py start` runs the brief form: a missing item that the project needs now is a FAIL line; one it needs
only in a later phase is named once, so it can be installed before the phase starts. Exit code 1 if something
needed now is missing. Standard library only; nothing is imported or run except `--version` calls.
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path


def find_exe(name: str) -> str | None:
    hit = shutil.which(name)
    if hit:
        return hit
    for d in (Path.home() / ".elan" / "bin", Path("/usr/local/texlive/bin")):
        if d.is_dir():
            for p in [d / name, *d.glob(f"*/{name}")]:
                if p.exists():
                    return str(p)
    return None


def version(exe: str, *args: str) -> tuple[bool, str]:
    """(works, first line of its --version output)"""
    try:
        r = subprocess.run([exe, *(args or ("--version",))], capture_output=True, text=True, timeout=60)
        line = (r.stdout or r.stderr).strip().splitlines()
        return r.returncode == 0, (line[0][:70] if line else "")
    except Exception as e:  # noqa: BLE001
        return False, str(e)[:70]


def lean_files(root: Path) -> list[Path]:
    f = root / "formal"
    if not f.is_dir():
        return []
    return [p for p in f.rglob("*.lean") if ".lake" not in p.parts]


def tex_files(root: Path) -> list[Path]:
    p = root / "paper"
    return [x for x in p.rglob("*.tex")] if p.is_dir() else []


def has_claims(root: Path, types: tuple[str, ...]) -> bool:
    led = root / "ledger" / "claims.jsonl"
    if not led.exists():
        return False
    import json
    for ln in led.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            e = json.loads(ln)
        except ValueError:
            continue
        if e.get("kind") == "claim_add" and e.get("type") in types:
            return True
    return False


def items(root: Path):
    """(name, ok, detail, needed_now, when_needed, how_to_install)"""
    out = []
    lean_now = bool(lean_files(root))
    tex_now = bool(tex_files(root))
    proofs = has_claims(root, ("lemma", "theorem", "computation", "nonexistence"))

    ok = sys.version_info >= (3, 11)
    out.append(("Python 3.11+", ok, platform.python_version(), True, "always (tomllib)",
                "install Python 3.11 or later"))
    libs = [("sympy", "sympy", proofs, "exact checks and counterexample searches (P3-P6)"),
            ("numpy", "numpy", False, "numerics and figures (P3, P8)"),
            ("matplotlib", "matplotlib", False, "figures (P3, P8)"),
            ("networkx", "networkx", False, "graph computations (P3), if the problem has graphs"),
            ("PyMuPDF", "fitz", tex_now, "pdf_audit.py and design_audit.py on the paper (P8)"),
            ("pypdf", "pypdf", False, "package_check.py on a submission archive (P8)")]
    for label, mod, now, when in libs:
        found = importlib.util.find_spec(mod) is not None
        out.append((label, found, "" if found else "not importable", now, when,
                    f"python3 -m pip install {label if label != 'PyMuPDF' else 'pymupdf'}"))
    lake = find_exe("lake")
    works, ver = version(lake) if lake else (False, "not found")
    out.append(("Lean (lake)", works, ver, lean_now,
                "formal proofs (P5); `lean_audit.py verify` reports NOT COMPILED without it",
                "install elan (https://lean-lang.org); then `lean_audit.py toolchain` for the version to use "
                "(the newest stable one Mathlib has a release for) and `lake +leanprover/lean4:<it> new formal math`"))
    tcf = root / "formal" / "lean-toolchain"
    if tcf.exists():
        tc = tcf.read_text(errors="replace").strip()
        stable = bool(re.match(r"^leanprover/lean4:v\d+\.\d+\.\d+$", tc))
        out.append(("Lean version (stable)", stable, tc, lean_now, "formal proofs (P5)",
                    "a release candidate or nightly: in formal/, `lean_audit.py toolchain --set` (the newest stable "
                    "release Mathlib has a release for)"))
    lakefiles = [root / "formal" / n for n in ("lakefile.toml", "lakefile.lean", "lake-manifest.json")]
    if any(f.exists() and "mathlib" in f.read_text(errors="replace").lower() for f in lakefiles):
        mathlib = (root / "formal" / ".lake" / "packages" / "mathlib").is_dir()
        out.append(("Mathlib (fetched)", mathlib, "" if mathlib else "formal/.lake/packages/mathlib missing",
                    lean_now, "formal proofs (P5)", "in formal/: `lake exe cache get` then `lake build`"))
    if platform.system() == "Linux":
        bw = find_exe("bwrap")
        out.append(("bubblewrap", bool(bw), "" if bw else "not found", lean_now,
                    "the sandboxed kernel replay in `lean_audit.py verify` (Linux)",
                    "apt-get install bubblewrap (or your distribution's package)"))
    tex = find_exe("latexmk") or find_exe("pdflatex")
    tworks, tver = version(tex) if tex else (False, "not found")
    out.append(("LaTeX", tworks, tver, tex_now,
                "building the paper (P8)", "install TeX Live (with newtx, microtype, siunitx, booktabs, cleveref)"))
    try:
        import tomllib
        xr = tomllib.loads((root / "policy.toml").read_text(encoding="utf-8")).get("cross_review", {})
    except Exception:  # noqa: BLE001
        xr = {}
    if xr.get("enabled"):
        who = xr.get("with", "codex")
        exe = find_exe(who)
        out.append((f"{who} CLI (second opinion)", bool(exe), exe or "not found", True,
                    "cross_review.py (policy.toml [cross_review] enabled)",
                    f"install the {who} command line and sign in (references/codex.md §4)"))
    return out


def brief(root: Path) -> tuple[int, list[str]]:
    it = items(root)
    now_missing = [x for x in it if not x[1] and x[3]]
    later = [x for x in it if not x[1] and not x[3]]
    have = [x[0] for x in it if x[1]]
    head = f"{'FAIL' if now_missing else 'ok  '} environment {len(have)}/{len(it)} present"
    if later:
        head += "; later phases need " + ", ".join(x[0] for x in later) + " (env_check.py)"
    lines = [head[:200]]
    for name, _, detail, _, when, how in now_missing:
        seen = f" [{detail}]" if detail and detail not in ("not found", "not importable") else ""
        lines.append(f"     missing and needed now: {name}{seen} ({when}); {how}")
    return (1 if now_missing else 0), lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=os.environ.get("CLAUDE_PROJECT_DIR", "."))
    ap.add_argument("--brief", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    if a.brief:
        rc, lines = brief(root)
        print("\n".join(lines))
        return rc
    rc = 0
    for name, ok, detail, now, when, how in items(root):
        tag = "ok  " if ok else ("FAIL" if now else "later")
        rc |= int(not ok and now)
        print(f"{tag:5s} {name:18s} {detail}")
        if not ok:
            print(f"      needed for: {when}{' (now: the project already uses it)' if now else ''}")
            print(f"      install: {how}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
