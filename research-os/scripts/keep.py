#!/usr/bin/env python3
"""Keep what a long project makes: formal files, figures, simulations, code, evidence. Delete only caches.

A long research project fills its folder with Lean files, figures, simulation runs and code, and an agent that
"cleans up" can take any of them for a cache. This tool is the only way files leave the project:

    keep.py snapshot                  # record every kept file and its hash in KEEP.lock (rlog round close runs it)
    keep.py check                     # FLAG a kept file that is missing (or changed, where files are frozen)
    keep.py tidy [--deep] [--dry-run] # delete caches only: Lean build output, __pycache__, LaTeX aux files, indexes
    keep.py archive PATH --why "..."  # move a file or folder to archive/<date>/ instead of deleting it
    keep.py run --name NAME [--seed N] -- COMMAND ...   # a simulation or modelling run, kept in runs/RUN###-NAME/
    keep.py list                      # what is kept, by kind

Kept (never deleted by an agent; `guard_writes.py` blocks rm, git clean and the like on them):
    formal/        Lean sources, lakefile, toolchain, manifest, STATEMENTS.lock (not formal/.lake/: a cache)
    runs/          simulation and modelling runs: command, seed, versions, output, hashes (frozen)
    code/          production code          evidence/   evidence for claims (frozen once cited)
    data/raw/      raw data (frozen)        archive/    everything archived (frozen)
    paper/         the paper source and paper/figures/
    scratch/       drafts and exploratory figures: they record where ideas came from
    methodology/   prior work and own findings          redteam/ blueteam/  reviews (frozen)
    ideas/ plan/ log/ ledger/ results/      the record
Caches (`tidy` deletes these and nothing else):
    formal/.lake/build/ (and with --deep all of formal/.lake/), __pycache__/, *.pyc, .pytest_cache/,
    LaTeX by-products in paper/ (*.aux *.log *.fls *.fdb_latexmk *.synctex.gz *.out *.toc *.bbl *.blg),
    methodology/.index.sqlite, knowledge/.index.sqlite

Deleting a kept file for good is a human decision: after deleting it by hand, the human runs
`keep.py snapshot --accept-missing`. The hook refuses that flag inside an agent session.
Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

KEPT = ("formal/", "runs/", "code/", "evidence/", "data/raw/", "archive/", "paper/", "scratch/", "ideas/", "plan/",
        "methodology/", "redteam/", "blueteam/", "results/", "log/", "ledger/", "literature/", "knowledge/")
FROZEN = ("runs/", "evidence/", "data/raw/", "archive/", "redteam/", "blueteam/")
CACHE_DIRS = ("formal/.lake/build/", "formal/build/", "__pycache__/", ".pytest_cache/")
DEEP_CACHE_DIRS = ("formal/.lake/",)
CACHE_FILES = ("*.pyc", "methodology/.index.sqlite", "knowledge/.index.sqlite", "log/.stopgate.json",
               "log/.session.json", "log/start-report.txt", "log/out/*")
TEX_JUNK = ("*.aux", "*.log", "*.fls", "*.fdb_latexmk", "*.synctex.gz", "*.out", "*.toc", "*.bbl", "*.blg")
LOCK = "KEEP.lock"


def find_root(start=None):
    p = Path(start or os.getcwd()).resolve()
    for q in [p, *p.parents]:
        if (q / "RESEARCH.md").exists():
            return q
    sys.exit("keep: no research-os project here (no RESEARCH.md in this folder or above)")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def is_cache(rel: str, deep=False) -> bool:
    r = rel.replace("\\", "/")
    dirs = CACHE_DIRS + (DEEP_CACHE_DIRS if deep else ())
    if any(r.startswith(d) or f"/{d}" in f"/{r}" for d in dirs):
        return True
    if any(fnmatch.fnmatch(r, g) or fnmatch.fnmatch(Path(r).name, g) for g in CACHE_FILES):
        return True
    return r.startswith("paper/") and any(fnmatch.fnmatch(Path(r).name, g) for g in TEX_JUNK)


def is_kept(rel: str) -> bool:
    r = rel.replace("\\", "/")
    return any(r.startswith(k) for k in KEPT) and not is_cache(r, deep=True)


def kept_files(root: Path):
    out = {}
    for k in KEPT:
        base = root / k
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if p.is_file():
                rel = p.relative_to(root).as_posix()
                if is_kept(rel):
                    out[rel] = p
    return out


def load_lock(root):
    f = root / LOCK
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"files": {}}


def save_lock(root, lock):
    lock["updated"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    (root / LOCK).write_text(json.dumps(lock, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def problems(root, lock=None):
    lock = lock or load_lock(root)
    have = kept_files(root)
    missing, changed = [], []
    for rel, h in lock["files"].items():
        if rel not in have:
            missing.append(rel)
        elif rel.startswith(FROZEN) and sha256(have[rel]) != h:
            changed.append(rel)
    return missing, changed, have


def snapshot(root, accept_missing=False, quiet=False):
    lock = load_lock(root)
    missing, changed, have = problems(root, lock)
    if missing and not accept_missing:
        for m in missing:
            print(f"FLAG [K1] kept file missing: {m}")
        print(f"keep snapshot: refused, {len(missing)} kept file(s) missing. Restore them (git checkout, the "
              "archive) or, if a human deleted them on purpose, the human runs `keep.py snapshot --accept-missing`.")
        return 1
    files = {rel: (lock["files"][rel] if rel in changed else sha256(p)) for rel, p in have.items()}
    for rel in missing:
        lock.setdefault("forgotten", []).append({"path": rel, "at": dt.date.today().isoformat()})
    added = sorted(set(files) - set(lock["files"]))
    lock["files"] = files
    save_lock(root, lock)
    if not quiet:
        print(f"keep snapshot: {len(files)} kept file(s), {len(added)} new" +
              (f"; {len(changed)} frozen file(s) changed, hash kept from before (see check)" if changed else ""))
    return 0


def cmd_check(a, root):
    lock = load_lock(root)
    if not lock["files"]:
        print("keep check: no KEEP.lock yet (run `keep.py snapshot`)")
        return 0
    missing, changed, have = problems(root, lock)
    for m in missing:
        print(f"FLAG [K1] kept file missing: {m}  (restore it; to remove a file use `keep.py archive`)")
    for c in changed:
        print(f"FLAG [K2] frozen file changed: {c}  (runs, evidence, raw data, reviews and the archive are "
              "written once: restore it and write a new file instead)")
    new = sorted(set(have) - set(lock["files"]))
    if new:
        print(f"note: {len(new)} kept file(s) not in KEEP.lock yet (snapshot records them): " + ", ".join(new[:8])
              + (" ..." if len(new) > 8 else ""))
    print(f"keep check: {len(lock['files'])} kept file(s); {len(missing)} missing, {len(changed)} changed")
    return 1 if missing or changed else 0


def cmd_tidy(a, root):
    gone = []
    dirs = CACHE_DIRS + (DEEP_CACHE_DIRS if a.deep else ())
    for cur, sub, files in os.walk(root, topdown=True):
        here = Path(cur)
        keep_sub = []
        for d in sub:
            rel = (here / d).relative_to(root).as_posix() + "/"
            if d == ".git":
                continue
            if any(rel == c or rel.endswith("/" + c) or (c.count("/") == 1 and rel.endswith(c)) for c in dirs):
                p = here / d
                gone.append((rel, sum(f.stat().st_size for f in p.rglob("*") if f.is_file()), p))
            else:
                keep_sub.append(d)
        sub[:] = keep_sub                        # do not walk into what will be deleted, or into .git
        for f in files:
            rel = (here / f).relative_to(root).as_posix()
            if is_cache(rel, a.deep):
                gone.append((rel, (here / f).stat().st_size, here / f))
    freed = 0
    for rel, size, p in gone:
        freed += size
        if not a.dry_run:
            shutil.rmtree(p) if p.is_dir() else p.unlink()
        print(("would delete " if a.dry_run else "deleted ") + f"{rel} ({size / 1024:.0f} KB)")
    print(f"keep tidy: {len(gone)} cache item(s), {freed / 2**20:.1f} MB" + (" (dry run)" if a.dry_run else "")
          + "; nothing else is ever deleted (keep.py archive moves files instead)")
    return 0


def cmd_archive(a, root):
    src = (root / a.path).resolve()
    try:
        rel = src.relative_to(root).as_posix()
    except ValueError:
        sys.exit("keep: the path is outside the project")
    if not src.exists():
        sys.exit(f"keep: {rel} does not exist")
    if rel.startswith(("archive/", "results/", "log/", "ledger/", "methodology/entries")) or rel in ("RESEARCH.md", LOCK):
        sys.exit(f"keep: {rel} cannot be archived (it is part of the record)")
    day = dt.date.today().isoformat()
    dst = root / "archive" / day / rel
    n = 1
    while dst.exists():
        dst = root / "archive" / f"{day}-{n}" / rel
        n += 1
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dst))
    note = root / "archive" / "ARCHIVE.md"
    if not note.exists():
        note.write_text("# Archive\n\nFiles moved out of the way instead of deleted, newest last.\n\n"
                        "| Date | From | To | Why |\n|---|---|---|---|\n", encoding="utf-8")
    with note.open("a", encoding="utf-8") as f:
        f.write(f"| {day} | `{rel}` | `{dst.relative_to(root).as_posix()}` | {a.why} |\n")
    lock = load_lock(root)
    for k in [k for k in lock["files"] if k == rel or k.startswith(rel.rstrip("/") + "/")]:
        del lock["files"][k]
    save_lock(root, lock)
    snapshot(root, quiet=True)
    print(f"archived {rel} -> {dst.relative_to(root).as_posix()}")
    return 0


def cmd_run(a, root):
    if not a.command:
        sys.exit("keep: give the command after --, e.g. keep.py run --name sweep -- python code/sim.py")
    runs = root / "runs"
    runs.mkdir(exist_ok=True)
    n = 1 + sum(1 for p in runs.glob("RUN*") if p.is_dir())
    safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in a.name)[:40]
    rdir = runs / f"RUN{n:03d}-{safe}"
    rdir.mkdir()
    env = dict(os.environ, RUN_DIR=str(rdir))
    if a.seed is not None:
        env["SEED"] = str(a.seed)
    t0 = time.time()
    started = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    with (rdir / "stdout.txt").open("w", encoding="utf-8") as out, (rdir / "stderr.txt").open("w", encoding="utf-8") as err:
        rc = subprocess.run(a.command, cwd=root, env=env, stdout=out, stderr=err).returncode
    git = {}
    try:
        git["commit"] = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()
        git["dirty"] = bool(subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True,
                                           text=True).stdout.strip())
    except Exception:
        pass
    outputs = {p.relative_to(rdir).as_posix(): {"sha256": sha256(p), "bytes": p.stat().st_size}
               for p in sorted(rdir.rglob("*")) if p.is_file()}
    meta = {"id": rdir.name.split("-")[0], "name": a.name, "command": a.command, "seed": a.seed,
            "started": started, "seconds": round(time.time() - t0, 2), "exit_code": rc, "git": git,
            "python": sys.version.split()[0], "platform": platform.platform(), "outputs": outputs, "note": a.note or ""}
    (rdir / "run.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    snapshot(root, quiet=True)
    print(f"{rdir.relative_to(root).as_posix()}: exit {rc}, {meta['seconds']} s, {len(outputs)} file(s) kept")
    print(f"  log it: rlog.py attempt ... --artifact {rdir.relative_to(root).as_posix()}/run.json")
    return rc


def cmd_list(a, root):
    have = kept_files(root)
    by = {}
    for rel in have:
        by.setdefault(next(k for k in KEPT if rel.startswith(k)), []).append(rel)
    for k in KEPT:
        if k in by:
            print(f"{k:22s} {len(by[k]):5d} file(s)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot")
    s.add_argument("--accept-missing", action="store_true", help="a human removed kept files on purpose")
    sub.add_parser("check")
    sub.add_parser("list")
    t = sub.add_parser("tidy")
    t.add_argument("--deep", action="store_true", help="also formal/.lake/ (Mathlib is downloaded again)")
    t.add_argument("--dry-run", action="store_true")
    ar = sub.add_parser("archive")
    ar.add_argument("path")
    ar.add_argument("--why", required=True)
    r = sub.add_parser("run")
    r.add_argument("--name", required=True)
    r.add_argument("--seed", type=int)
    r.add_argument("--note")
    r.add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    if a.cmd == "run" and a.command and a.command[0] == "--":
        a.command = a.command[1:]
    root = Path(a.root).resolve() if a.root else find_root()
    if a.cmd == "snapshot":
        return snapshot(root, a.accept_missing)
    return {"check": cmd_check, "tidy": cmd_tidy, "archive": cmd_archive, "run": cmd_run, "list": cmd_list}[a.cmd](a, root)


if __name__ == "__main__":
    sys.exit(main() or 0)
