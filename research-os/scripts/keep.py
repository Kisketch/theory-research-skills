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
    keep.py backup [PATH ...]         # copy files into the backup store now (snapshot and the hooks do it too)
    keep.py history PATH              # every version the store has of a file
    keep.py restore PATH [--version N] [--to DEST]     # bring a version back (never overwrites another file; a
                                      # frozen file that was changed goes back to its recorded text, and the
                                      # changed text stays in the store)
    keep.py restore --missing         # bring back every file KEEP.lock has that is gone
    keep.py refs [--ack W13 --why "..."]   # files the project cites (W13, "see notes/W13.md") that are gone
    keep.py salvage SRC --lines 40-95 [--lines 130-150] --to NAME --why "..."   # copy the part of a round that
                                      # worked to salvage/NAME.md; the round's record stays whole
    keep.py draft NAME [--kind derivation|check] [--title "..."]   # start derivations/D###-NAME.md, the
                                      # working record of a case split or a derivation (its own file, first)
    keep.py space                     # what takes the room, and the backup store
    keep.py prune-backups [--min-mb 5] [--keep 3]     # when room is short: old copies of large files only

Backups (policy.toml [keep]). Every file the project made (all files under the project, not only the kept folders
below, minus caches, `.git` and [keep] ignore) is copied, by content, into a store outside the project:
[keep] backup_dir (default ~/.research-os/backup/<project>-<id>/). A copy is made when a round closes, at session
start, after the agent writes a file (Claude Code's PostToolUse hook) and before it overwrites one (the guard), so
a file that is deleted, moved away, emptied or replaced by a summary can be brought back with `keep.py restore`.
Files larger than [keep] max_copy_mb are hashed but not copied. `keep.py check` flags a file that is gone (with the
command that restores it), a file that shrank to less than half since the last snapshot, and a file the project
cites (by an id such as W13, or by its path) that is gone.

Working records (derivations/). A case split, a hand derivation or a draft proof is written to its own file, with
`kind: derivation` in its first lines, before it is merged into a report; a later summary or re-check of it says
`kind: check`. A report says `kind: report` and lists what it rests on: `derivations: derivations/D004-....md, ...`.
`keep.py check` flags a report that lists none (K6), a listed file that is gone (K4), and a listed file that is
only a check, which cannot stand in for the derivation (K7). Nothing in the store is deleted except by
`keep.py prune-backups`, which removes only older copies of large files and never the newest copy of any file.

Kept (never deleted by an agent; `guard_writes.py` blocks rm, git clean and the like on them):
    formal/        Lean sources, lakefile, toolchain, manifest, STATEMENTS.lock (not formal/.lake/: a cache)
    runs/          simulation and modelling runs: command, seed, versions, output, hashes (frozen)
    code/          production code          evidence/   evidence for claims (frozen once the claim is verified;
                                                       until then a proof is fixed in place)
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
import re
import uuid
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
        "methodology/", "redteam/", "blueteam/", "results/", "log/", "ledger/", "literature/", "knowledge/",
        "salvage/", "derivations/")
FROZEN = ("runs/", "data/raw/", "archive/", "redteam/", "blueteam/")     # and the evidence of verified claims
CACHE_DIRS = ("formal/.lake/build/", "formal/build/", "__pycache__/", ".pytest_cache/")
DEEP_CACHE_DIRS = ("formal/.lake/",)
CACHE_FILES = ("*.pyc", "methodology/.index.sqlite", "knowledge/.index.sqlite", "log/.stopgate.json",
               "log/.session.json", "log/start-report.txt", "log/out/*")
TEX_JUNK = ("*.aux", "*.log", "*.fls", "*.fdb_latexmk", "*.synctex.gz", "*.out", "*.toc", "*.bbl", "*.blg")
LOCK = "KEEP.lock"
DEFAULTS = {"backup": True, "backup_dir": "~/.research-os/backup", "max_copy_mb": 50, "watch_all": True,
            "ignore": [".git/", ".venv/", "venv/", "node_modules/", ".tox/", ".mypy_cache/", ".ipynb_checkpoints/"],
            "cited_prefixes": [], "shrink_ratio": 0.5}
GENERATED = ("STATE.md", LOCK)
# id letters research-os uses for things that are not files (claims, steps, rounds, criteria, goals, bets, issues,
# attempts, levels, red-team points): never taken as file ids unless [keep] cited_prefixes names them
NOT_FILE_IDS = {"C", "S", "R", "K", "G", "B", "I", "A", "V", "L", "P", "T"}
TEXT = (".md", ".tex", ".lean", ".txt", ".py", ".org", ".rst", ".typ", ".bib")
PATH_REF = re.compile(r"(?<![\w/.-])((?:[\w.-]+/)*[\w-][\w.-]*\.(?:md|tex|lean|py|pdf|png|svg|csv|json|txt|ipynb))(?![\w])")
NAME_ID = re.compile(r"^([A-Za-z]{1,3})0*(\d{1,4})(?!\d)")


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


def policy(root: Path) -> dict:
    try:
        import tomllib
        got = tomllib.loads((root / "policy.toml").read_text(encoding="utf-8")).get("keep", {})
    except Exception:
        got = {}
    return {**DEFAULTS, **got}


def ignored(rel: str, pol) -> bool:
    return any(rel.startswith(i) or f"/{i}" in f"/{rel}" for i in pol["ignore"]) or rel.startswith(".git/")


def covered_files(root: Path, pol=None):
    """Every file the project made: the kept folders, and with [keep] watch_all every other file too."""
    pol = pol or policy(root)
    if not pol["watch_all"]:
        return kept_files(root)
    out = {}
    for cur, sub, files in os.walk(root):
        here = Path(cur)
        relh = here.relative_to(root).as_posix()
        relh = "" if relh == "." else relh + "/"
        sub[:] = [d for d in sub if not ignored(relh + d + "/", pol) and not is_cache(relh + d + "/", deep=True)]
        for f in files:
            rel = relh + f
            if rel in GENERATED or ignored(rel, pol) or is_cache(rel, deep=True):
                continue
            out[rel] = here / f
    return out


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


# ---------------------------------------------------------------- the backup store

def store_dir(root: Path, lock=None) -> Path:
    lock = lock if lock is not None else load_lock(root)
    sid = lock.get("store_id")
    if not sid:
        sid = lock["store_id"] = uuid.uuid4().hex[:12]
        save_lock(root, lock)
    base = Path(os.path.expanduser(str(policy(root)["backup_dir"])))
    return base / f"{re.sub(r'[^A-Za-z0-9_-]', '-', root.name)[:40]}-{sid}"


def _latest(store: Path) -> dict:
    f = store / "latest.json"
    try:
        return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    except ValueError:
        return {}


def versions(store: Path, path: str | None = None) -> list[dict]:
    f = store / "versions.jsonl"
    if not f.exists():
        return []
    out = []
    for ln in f.read_text(encoding="utf-8").splitlines():
        try:
            e = json.loads(ln)
        except ValueError:
            continue
        if path is None or e.get("path") == path:
            out.append(e)
    return out


def _obj(store: Path, h: str) -> Path:
    return store / "objects" / h[:2] / h


def backup_paths(root: Path, rels, reason="backup", lock=None) -> int:
    """Copy the current content of these project files into the store, if the store does not have it yet."""
    pol = policy(root)
    if not pol["backup"]:
        return 0
    store = store_dir(root, lock)
    latest = _latest(store)
    limit = float(pol["max_copy_mb"]) * 2**20
    new, lines = 0, []
    for rel in rels:
        p = root / rel
        if not p.is_file() or is_cache(rel, deep=True) or ignored(rel, pol) or rel in GENERATED:
            continue
        st_ = p.stat()
        cached = latest.get(rel)
        if cached and cached[1] == st_.st_size and cached[2] == st_.st_mtime_ns:
            continue
        h = sha256(p)
        if cached and cached[0] == h:
            latest[rel] = [h, st_.st_size, st_.st_mtime_ns]
            continue
        copied = st_.st_size <= limit
        if copied and not _obj(store, h).exists():
            o = _obj(store, h)
            o.parent.mkdir(parents=True, exist_ok=True)
            tmp = o.with_suffix(".part")
            shutil.copyfile(p, tmp)
            os.replace(tmp, o)
        latest[rel] = [h, st_.st_size, st_.st_mtime_ns]
        lines.append(json.dumps({"t": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "path": rel,
                                 "sha256": h, "bytes": st_.st_size, "copied": copied, "reason": reason},
                                ensure_ascii=False))
        new += 1
    if lines:
        store.mkdir(parents=True, exist_ok=True)
        with (store / "versions.jsonl").open("a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    if lines or latest:
        store.mkdir(parents=True, exist_ok=True)
        (store / "latest.json").write_text(json.dumps(latest, ensure_ascii=False), encoding="utf-8")
    return new


def backup_all(root: Path, reason="snapshot", lock=None) -> int:
    return backup_paths(root, sorted(covered_files(root)), reason, lock)


def restorable(store: Path, path: str):
    """The newest version of this path whose copy is in the store, or None."""
    for e in reversed(versions(store, path)):
        if e.get("copied") and _obj(store, e["sha256"]).exists():
            return e
    return None


# ---------------------------------------------------------------- citations

def _id_index(names):
    idx = {}
    for n in names:
        m = NAME_ID.match(Path(n).name)
        if m:
            idx.setdefault(m.group(1).upper(), {}).setdefault(int(m.group(2)), []).append(n)
    return idx


def refs(root: Path, lock=None):
    """[(kind, what, cited_in, restore_from or None)] for cited files that are not in the project now."""
    pol = policy(root)
    lock = lock or load_lock(root)
    have = covered_files(root, pol)
    names = set(have) | {str(Path(r).parent.as_posix()) + "/" for r in have if "/" in r}
    now = _id_index([n.rstrip("/") for n in names])
    store = store_dir(root, lock)
    seen = {e["path"] for e in versions(store)} | set(lock.get("files", {}))
    ever = _id_index(seen)
    prefixes = {p.upper() for p in pol["cited_prefixes"]} or \
        {k for k, v in _id_index(seen | set(have)).items() if len(v) >= 3 and k not in NOT_FILE_IDS}
    acked = {a["what"] for a in lock.get("ack", [])}
    out, done = [], set()
    pat = re.compile(r"(?<![A-Za-z0-9_])(" + "|".join(sorted(map(re.escape, prefixes), key=len, reverse=True))
                     + r")0*(\d{1,4})(?![0-9])") if prefixes else None
    for rel, p in have.items():
        if not rel.endswith(TEXT) or p.stat().st_size > 2_000_000:
            continue
        try:
            txt = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if pat:
            for m in pat.finditer(txt):
                k, n = m.group(1).upper(), int(m.group(2))
                what = f"{k}{n:02d}"
                if n in now.get(k, {}) or what in acked:
                    continue
                key = ("id", what)
                src = next((x for x in ever.get(k, {}).get(n, []) if restorable(store, x)), None)
                if key in done:
                    for o in out:
                        if o[1] == what and rel not in o[2]:
                            o[2].append(rel)
                    continue
                done.add(key)
                out.append(("id", what, [rel], src))
        for m in PATH_REF.finditer(txt):
            ref = m.group(1)
            cand = [ref, (Path(rel).parent / ref).as_posix()]
            if any(c in have for c in cand) or ref in acked:
                continue
            gone = [c for c in cand if c in seen]
            if not gone:
                continue                     # never part of the project: not ours to find
            if any(h.startswith("archive/") and h.endswith("/" + gone[0]) for h in have):
                continue                     # moved to archive/ with keep.py archive: kept
            key = ("path", gone[0])
            if key in done:
                continue
            done.add(key)
            out.append(("path", gone[0], [rel], gone[0] if restorable(store, gone[0]) else None))
    return out


HEAD_KIND = re.compile(r"(?mi)^\s*(?:[-*]\s*)?kind:\s*([A-Za-z-]+)")
HEAD_DER = re.compile(r"(?mi)^\s*(?:[-*]\s*)?derivations:\s*(.*)$")


def head(p: Path, n=25) -> str:
    try:
        with p.open(encoding="utf-8", errors="replace") as f:
            return "".join(next(f, "") for _ in range(n))
    except OSError:
        return ""


def kind_of(p: Path):
    m = HEAD_KIND.search(head(p))
    return m.group(1).lower() if m else None


def report_problems(root: Path, have=None):
    """[(code, report, message)] for reports (`kind: report`) and the working records they rest on."""
    have = have if have is not None else covered_files(root)
    acked = {x["what"] for x in load_lock(root).get("ack", [])}
    out = []
    for rel, p in have.items():
        if not rel.endswith((".md", ".tex", ".txt")) or kind_of(p) != "report":
            continue
        m = HEAD_DER.search(head(p))
        listed = [x.strip(" `") for x in re.split(r"[,;]\s*", m.group(1)) if x.strip(" `")] if m else []
        if not listed:
            out.append(("K6", rel, "lists no derivations: add `derivations: <the working records it rests on>` "
                                   "(write each case split and derivation to derivations/ first, `keep.py draft`)"))
            continue
        for d in listed:
            if d in acked:
                continue
            q = root / d
            if not q.is_file():
                q2 = (p.parent / d)
                if q2.is_file():
                    q = q2
                else:
                    out.append(("K4", rel, f"rests on {d}, which is not in the project (`keep.py history {d}`)"))
                    continue
            k = kind_of(q)
            if k == "check":
                out.append(("K7", rel, f"lists {d}, which is a later check or summary (kind: check), as a "
                                       "derivation: it can confirm the result but does not replace the original "
                                       "working; find or rebuild the derivation and list that"))
            elif k != "derivation":
                out.append(("K7", rel, f"lists {d}, which does not say `kind: derivation` in its first lines"))
    return out


def verified_evidence(root) -> dict:
    """{path: hash at promotion, or None} for the evidence of verified claims. Before promotion a proof may be
    corrected in place: the ledger drops the reviews of the earlier text by itself, and the store has every version."""
    try:
        import ledger
        out = {}
        for c in ledger.claims(root).values():
            if c["status"] == "verified":
                files = c["promoted"].get("files") or {f["path"]: None for e in ledger.current_evidence(c)
                                                       for f in ledger.seen_files(e)}
                out.update({k: v for k, v in files.items() if k.startswith("evidence/")})
        return out
    except (Exception, SystemExit):  # noqa: BLE001
        return {}


def recorded(root, lock) -> dict:
    """{path: hash} of the frozen files: what each must still be."""
    out = {rel: h for rel, h in lock["files"].items() if rel.startswith(FROZEN)
           and rel.split("/", 1)[1] != "README.md"}            # the folder's own README: rinit.py upgrade renews it
    for rel, h in verified_evidence(root).items():
        if rel in lock["files"]:
            out[rel] = h or lock["files"][rel]
    return out


def problems(root, lock=None):
    lock = lock or load_lock(root)
    have = covered_files(root)
    want = recorded(root, lock)
    missing = [rel for rel in lock["files"] if rel not in have]
    changed = [rel for rel, h in want.items() if rel in have and sha256(have[rel]) != h]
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
    want = recorded(root, lock)
    files = {rel: (want[rel] if rel in changed else sha256(p)) for rel, p in have.items()}
    for rel in missing:
        lock.setdefault("forgotten", []).append({"path": rel, "at": dt.date.today().isoformat()})
    added = sorted(set(files) - set(lock["files"]))
    sizes = {rel: p.stat().st_size for rel, p in have.items()}
    for rel in shrunk(root, lock, have):
        lock.setdefault("shrunk", []).append({"path": rel, "from": lock["sizes"][rel], "to": sizes[rel],
                                              "at": dt.date.today().isoformat()})
        if not quiet:
            print(f"note: {rel} shrank from {lock['sizes'][rel]} to {sizes[rel]} bytes; the earlier version is in the "
                  f"backup store (`keep.py history {rel}`)")
    lock["files"], lock["sizes"] = files, sizes
    save_lock(root, lock)
    try:
        n_new = backup_all(root, "snapshot", lock)
    except OSError as ex:
        n_new = 0
        print(f"warning: backup store not written ({ex}); KEEP.lock was updated")
    if not quiet:
        print(f"keep snapshot: {len(files)} kept file(s), {len(added)} new, {n_new} new cop(ies) in the backup store" +
              (f"; {len(changed)} frozen file(s) changed, hash kept from before (see check)" if changed else ""))
    return 0


def shrunk(root, lock, have):
    """Files that are now smaller than [keep] shrink_ratio of their size at the last snapshot (and were >= 2 kB)."""
    ratio = float(policy(root)["shrink_ratio"] or 0)
    old = lock.get("sizes", {})
    return [rel for rel, p in have.items() if ratio and old.get(rel, 0) >= 2048 and p.stat().st_size < ratio * old[rel]]


def cmd_check(a, root):
    lock = load_lock(root)
    if not lock["files"]:
        print("keep check: no KEEP.lock yet (run `keep.py snapshot`)")
        return 0
    missing, changed, have = problems(root, lock)
    try:
        store = store_dir(root, lock)
        backup_all(root, "check", lock)          # a session start copies what changed since the last round
    except OSError:
        store = None
    for m in missing:
        how = "`keep.py restore " + m + "`" if store and restorable(store, m) else "git, the archive"
        print(f"FLAG [K1] kept file missing: {m}  (restore it: {how}; to remove a file use `keep.py archive`)")
    for c in changed:
        print(f"FLAG [K2] frozen file changed: {c}  (runs, raw data, reviews, the archive and the evidence of verified "
              f"claims are written once: copy your change to a new file, then `keep.py restore {c}`)")
    for rel in shrunk(root, lock, have):
        print(f"note [K3] {rel} shrank from {lock['sizes'][rel]} to {have[rel].stat().st_size} bytes since the last "
              f"snapshot. If it was replaced by a summary, bring the full text back (`keep.py history {rel}`) and "
              "write the summary to a new file")
    bad_refs = 0
    for kind, what, where, src in refs(root, lock):
        cited = ", ".join(where[:3]) + (" ..." if len(where) > 3 else "")
        if src:
            bad_refs += 1
            print(f"FLAG [K4] {what} is cited ({cited}) but gone from the project; restore it: `keep.py restore {src}`")
        else:
            print(f"note [K5] {what} is cited ({cited}) but no file for it exists, and the backup store never had "
                  f"one. Find the original (other machines, Drive, old sessions), or, if it is lost, rebuild it from "
                  f"what cites it into a new file and record `keep.py refs --ack {what} --why \"...\"`")
    for code, rel, msg in report_problems(root, have):
        bad_refs += 1 if code in ("K4", "K6", "K7") else 0
        print(f"FLAG [{code}] report {rel} {msg}")
    new = sorted(set(have) - set(lock["files"]))
    if new:
        print(f"note: {len(new)} kept file(s) not in KEEP.lock yet (snapshot records them): " + ", ".join(new[:8])
              + (" ..." if len(new) > 8 else ""))
    print(f"keep check: {len(lock['files'])} kept file(s); {len(missing)} missing, {len(changed)} changed, "
          f"{bad_refs} cited and gone or reports without their derivations")
    return 1 if missing or changed or bad_refs else 0


def cmd_backup(a, root_unused):
    if a.hook:
        try:
            data = json.load(sys.stdin)
            ti = data.get("tool_input") or {}
            f = ti.get("file_path") or ti.get("notebook_path") or ti.get("path") or ""
            if not f:
                return 0
            fp = Path(f if os.path.isabs(f) else Path(data.get("cwd") or ".") / f).resolve()
            root = None
            for q in (fp.parent, *fp.parent.parents):
                if (q / "RESEARCH.md").exists():
                    root = q
                    break
            if root is None:
                return 0
            backup_paths(root, [fp.relative_to(root).as_posix()], "after-write")
        except Exception as ex:  # noqa: BLE001  a backup hook never blocks the agent
            print(f"keep backup hook: skipped ({ex})", file=sys.stderr)
        return 0
    root = root_unused
    rels = [Path(x).resolve().relative_to(root).as_posix() if Path(x).is_absolute() else x for x in a.paths] \
        if a.paths else sorted(covered_files(root))
    n = backup_paths(root, rels, "manual")
    print(f"keep backup: {n} new cop(ies) in {store_dir(root)}")
    return 0


def _fmt_versions(vs):
    return [f"  {i + 1:3d}  {e['t']}  {e['bytes']:9d} bytes  {e['sha256'][:12]}  "
            f"{'copy kept' if e.get('copied') else 'hash only (larger than max_copy_mb)'}  ({e.get('reason', '')})"
            for i, e in enumerate(vs)]


def cmd_history(a, root):
    store = store_dir(root)
    vs = versions(store, a.path)
    if not vs:
        cands = sorted({e["path"] for e in versions(store) if Path(e["path"]).name.startswith(Path(a.path).stem)})
        print(f"no versions of {a.path} in the backup store" + (f"; similar: {', '.join(cands[:8])}" if cands else ""))
        return 1
    print(f"{a.path}: {len(vs)} version(s), oldest first (store: {store})")
    print("\n".join(_fmt_versions(vs)))
    return 0


def _write_restored(root, store, e, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(_obj(store, e["sha256"]), dest)
    if sha256(dest) != e["sha256"]:
        sys.exit(f"keep: the copy of {e['path']} in the store is damaged (hash differs); nothing restored")


def cmd_restore(a, root):
    lock = load_lock(root)
    store = store_dir(root, lock)
    if a.missing:
        missing, _, _ = problems(root, lock)
        done, lost = 0, []
        for m in missing:
            e = restorable(store, m)
            if e:
                _write_restored(root, store, e, root / m)
                done += 1
                print(f"restored {m} ({e['t']}, {e['bytes']} bytes)")
            else:
                lost.append(m)
        for m in lost:
            print(f"not in the store: {m} (try git or the archive)")
        print(f"keep restore: {done} restored, {len(lost)} not found")
        return 1 if lost else 0
    if not a.path:
        sys.exit("keep: give PATH or --missing")
    if a.version is None and not a.to and a.path in problems(root, lock)[1]:      # a frozen file, edited by mistake
        want = recorded(root, lock)[a.path]
        if not _obj(store, want).exists():
            sys.exit(f"keep: the recorded text of {a.path} is not in the store (`keep.py history {a.path}`); try git")
        backup_paths(root, [a.path], "before-restore", lock)
        kept_as = len(versions(store, a.path))
        _write_restored(root, store, {"path": a.path, "sha256": want}, root / a.path)
        print(f"restored the recorded text of {a.path}; the changed text is version {kept_as} in the store "
              f"(`keep.py restore {a.path} --version {kept_as} --to NEWFILE`)")
        return 0
    vs = [e for e in versions(store, a.path) if e.get("copied") and _obj(store, e["sha256"]).exists()]
    if not vs:
        sys.exit(f"keep: no copy of {a.path} in the backup store (`keep.py history {a.path}`)")
    e = vs[-1] if a.version is None else next((x for i, x in enumerate(versions(store, a.path)) if i + 1 == a.version), None)
    if e is None or not e.get("copied") or not _obj(store, e["sha256"]).exists():
        sys.exit(f"keep: version {a.version} of {a.path} has no copy in the store")
    dest = root / (a.to or a.path)
    if dest.exists() and sha256(dest) != e["sha256"]:
        sys.exit(f"keep: {dest.relative_to(root).as_posix()} exists with other content; restore to a new name with "
                 f"--to (for example --to {Path(a.path).with_suffix('').as_posix()}.restored{Path(a.path).suffix})")
    _write_restored(root, store, e, dest)
    backup_paths(root, [dest.relative_to(root).as_posix()], "restored", lock)
    print(f"restored {a.path} ({e['t']}, {e['bytes']} bytes) -> {dest.relative_to(root).as_posix()}")
    return 0


def cmd_refs(a, root):
    lock = load_lock(root)
    if a.ack:
        if len((a.why or "").split()) < 6:
            sys.exit("keep: --why says in a sentence what happened to it and where its content is now")
        lock.setdefault("ack", []).append({"what": a.ack, "why": a.why, "at": dt.date.today().isoformat()})
        save_lock(root, lock)
        print(f"{a.ack}: recorded as lost ({a.why})")
        return 0
    out = refs(root, lock)
    for kind, what, where, src in out:
        print(f"{what}: cited in {', '.join(where[:5])}" + (f"; restore: keep.py restore {src}" if src else
                                                            "; never in the backup store"))
    print(f"keep refs: {len(out)} cited file(s) gone, {sum(1 for o in out if o[3])} restorable")
    return 1 if any(o[3] for o in out) else 0


def cmd_salvage(a, root):
    src = (root / a.src).resolve()
    try:
        rel = src.relative_to(root).as_posix()
    except ValueError:
        sys.exit("keep: the source is outside the project")
    if not src.is_file():
        sys.exit(f"keep: {rel} is not a file")
    if len(a.why.split()) < 4:
        sys.exit("keep: --why says what in it worked")
    lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
    parts = []
    for spec in a.lines:
        m = re.match(r"^(\d+)-(\d+)$", spec)
        if not m or not 1 <= int(m.group(1)) <= int(m.group(2)) <= len(lines):
            sys.exit(f"keep: --lines {spec}: give A-B within 1-{len(lines)}")
        parts.append((int(m.group(1)), int(m.group(2))))
    name = re.sub(r"[^A-Za-z0-9_.-]", "-", a.to).removesuffix(".md")
    dst = root / "salvage" / f"{name}.md"
    if dst.exists():
        sys.exit(f"keep: salvage/{name}.md exists; choose another name")
    h = sha256(src)
    backup_paths(root, [rel], "salvaged-from")
    body = [f"# Salvaged from `{rel}`", "", f"- Source: `{rel}` (sha256 {h[:16]}), lines "
            + ", ".join(f"{x}-{y}" for x, y in parts), f"- Date: {dt.date.today().isoformat()}", f"- Why: {a.why}",
            "- The source stays where it is, whole: this is a copy of the part that worked.", ""]
    for x, y in parts:
        body += [f"## Lines {x}-{y}", ""] + lines[x - 1:y] + [""]
    dst.parent.mkdir(exist_ok=True)
    dst.write_text("\n".join(body), encoding="utf-8")
    idx = root / "salvage" / "SALVAGE.md"
    if not idx.exists():
        idx.write_text("# Salvage\n\nParts of rounds and drafts that worked, copied out; each source is kept whole.\n\n"
                       "| Date | Copy | From | Lines | Why |\n|---|---|---|---|---|\n", encoding="utf-8")
    with idx.open("a", encoding="utf-8") as f:
        f.write(f"| {dt.date.today().isoformat()} | `salvage/{name}.md` | `{rel}` | "
                f"{', '.join(f'{x}-{y}' for x, y in parts)} | {a.why} |\n")
    backup_paths(root, [f"salvage/{name}.md"], "salvage")
    print(f"salvaged {rel} lines {', '.join(f'{x}-{y}' for x, y in parts)} -> salvage/{name}.md ({rel} is unchanged)")
    return 0


def cmd_draft(a, root):
    d = root / "derivations"
    d.mkdir(exist_ok=True)
    n = 1 + max([int(m.group(1)) for q in d.glob("D*.md") if (m := re.match(r"D(\d+)", q.name))] or [0])
    name = re.sub(r"[^A-Za-z0-9_.-]", "-", a.name)[:60]
    f = d / f"D{n:03d}-{name}.md"
    f.write_text(f"# D{n:03d}: {a.title or name}\n\nkind: {a.kind}\ndate: {dt.date.today().isoformat()}\n"
                 + ("source: (the derivation this re-checks or summarizes)\n" if a.kind == "check" else "")
                 + "\nWrite the case split or the derivation here in full, failed branches included. A report that "
                 "uses it lists this file under `derivations:`. Do not replace this text with a summary: add to it, "
                 "or write a new file.\n", encoding="utf-8")
    backup_paths(root, [f.relative_to(root).as_posix()], "draft")
    print(f.relative_to(root).as_posix())
    return 0


def _du(p: Path) -> int:
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else (p.stat().st_size if p.exists() else 0)


def cmd_space(a, root):
    rows = sorted(((_du(q), q.name + ("/" if q.is_dir() else "")) for q in root.iterdir() if q.name != ".git"),
                  reverse=True)
    for n, name in rows[:15]:
        print(f"{n / 2**20:9.1f} MB  {name}")
    store = store_dir(root)
    print(f"{_du(store) / 2**20:9.1f} MB  backup store ({store})")
    caches = sum(_du(root / d) for d in ("formal/.lake",))
    print(f"caches that `keep.py tidy --deep` would free: about {caches / 2**20:.1f} MB")
    return 0


def cmd_prune(a, root):
    store = store_dir(root)
    vs = versions(store)
    by = {}
    for e in vs:
        by.setdefault(e["path"], []).append(e)
    keep_h = set()
    for path, es in by.items():
        cs = [e for e in es if e.get("copied")]
        keep_h |= {e["sha256"] for e in cs[-a.keep:]}                  # the newest copies of every file
        keep_h |= {e["sha256"] for e in cs if e["bytes"] < a.min_mb * 2**20}   # every copy of a small file
    freed, n = 0, 0
    for e in vs:
        o = _obj(store, e["sha256"])
        if e.get("copied") and e["sha256"] not in keep_h and o.exists():
            freed += o.stat().st_size
            n += 1
            if not a.dry_run:
                o.unlink()
    print(f"keep prune-backups: {n} older cop(ies) of files of {a.min_mb} MB or more, {freed / 2**20:.1f} MB"
          + (" (dry run)" if a.dry_run else "") + "; the newest copies of every file and all small files stay; "
          "no project file is touched")
    return 0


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
    b = sub.add_parser("backup")
    b.add_argument("paths", nargs="*")
    b.add_argument("--hook", action="store_true", help="PostToolUse hook: back up the file the agent just wrote")
    h = sub.add_parser("history")
    h.add_argument("path")
    rs = sub.add_parser("restore")
    rs.add_argument("path", nargs="?")
    rs.add_argument("--version", type=int)
    rs.add_argument("--to")
    rs.add_argument("--missing", action="store_true")
    rf = sub.add_parser("refs")
    rf.add_argument("--ack")
    rf.add_argument("--why")
    sv = sub.add_parser("salvage")
    sv.add_argument("src")
    sv.add_argument("--lines", action="append", required=True)
    sv.add_argument("--to", required=True)
    sv.add_argument("--why", required=True)
    dr = sub.add_parser("draft")
    dr.add_argument("name")
    dr.add_argument("--kind", choices=["derivation", "check"], default="derivation")
    dr.add_argument("--title", default="")
    sub.add_parser("space")
    pr = sub.add_parser("prune-backups")
    pr.add_argument("--min-mb", type=float, default=5)
    pr.add_argument("--keep", type=int, default=3)
    pr.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "backup" and a.hook:
        return cmd_backup(a, None)
    if a.cmd == "run" and a.command and a.command[0] == "--":
        a.command = a.command[1:]
    root = Path(a.root).resolve() if a.root else find_root()
    if a.cmd == "snapshot":
        return snapshot(root, a.accept_missing)
    return {"check": cmd_check, "tidy": cmd_tidy, "archive": cmd_archive, "run": cmd_run, "list": cmd_list,
            "backup": cmd_backup, "history": cmd_history, "restore": cmd_restore, "refs": cmd_refs,
            "salvage": cmd_salvage, "draft": cmd_draft, "space": cmd_space, "prune-backups": cmd_prune}[a.cmd](a, root)


if __name__ == "__main__":
    sys.exit(main() or 0)
