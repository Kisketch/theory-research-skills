#!/usr/bin/env python3
"""Install the third-party skills that research-os builds on, from their own repos.

Nothing from those repos is stored in this repository. This script fetches each
repo at the commit pinned in upstream.lock.json, copies the skill folder into
your skills directory, and writes UPSTREAM.txt next to it (source, commit,
licence). Read what it fetched before you rely on it: it is someone else's code.

    python install_upstream.py --list                 # what is in the manifest
    python install_upstream.py --dry-run              # what would be installed
    python install_upstream.py                        # default set -> ~/.claude/skills
    python install_upstream.py --target .claude/skills --all
    python install_upstream.py --only lean-proof lean4 sympy
    python install_upstream.py --cache ~/.cache/research-os-upstream

An existing folder with the same name is left alone unless --force is given.
Tools that are not skills (lean-lsp-mcp, numina, ax-prover, ...) are listed
with --list and installed by hand, as their own READMEs say.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "upstream.lock.json"


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed:\n{r.stderr.strip()[-800:]}")
    return r.stdout.strip()


def fetch(repo: str, commit: str, cache: Path) -> Path:
    """A checkout of repo at exactly commit, kept in the cache."""
    d = cache / repo.replace("/", "__") / commit[:12]
    if (d / ".git").exists() and run(["git", "rev-parse", "HEAD"], cwd=d) == commit:
        return d
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    run(["git", "init", "-q"], cwd=d)
    run(["git", "remote", "add", "origin", f"https://github.com/{repo}.git"], cwd=d)
    try:
        run(["git", "fetch", "-q", "--depth", "1", "origin", commit], cwd=d)
    except RuntimeError:  # some servers refuse fetch-by-sha; fall back to a full clone
        run(["git", "fetch", "-q", "origin"], cwd=d)
    run(["git", "-c", "advice.detachedHead=false", "checkout", "-q", commit], cwd=d)
    if run(["git", "rev-parse", "HEAD"], cwd=d) != commit:
        raise RuntimeError(f"{repo}: could not check out {commit}")
    return d


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", default=str(Path.home() / ".claude" / "skills"))
    ap.add_argument("--cache", default=str(Path.home() / ".cache" / "research-os-upstream"))
    ap.add_argument("--all", action="store_true", help="install optional entries too")
    ap.add_argument("--only", nargs="+", metavar="NAME", help="install just these (by folder name)")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="replace existing folders of the same name")
    a = ap.parse_args(argv)

    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    skills = m["skills"]
    if a.list:
        print(f"Manifest checked {m['checked']}. * = installed by default\n")
        for e in skills:
            print(f"{'*' if e['default'] else ' '} {e['dest']:32} {e['repo']:40} {e['license']}")
            print(f"  {'':32} {e['role']}" + (f"  [{e['note']}]" if e.get("note") else ""))
        print("\nTools that are not skills (install by hand):")
        for t in m["tools"]:
            print(f"  {t['name']:28} {t['repo']:40} {t['license']}\n  {'':28} {t['role']}\n  {'':28} -> {t['install']}")
        return 0

    if a.only:
        unknown = set(a.only) - {e["dest"] for e in skills}
        if unknown:
            sys.exit(f"not in the manifest: {', '.join(sorted(unknown))} (see --list)")
        chosen = [e for e in skills if e["dest"] in a.only]
    else:
        chosen = [e for e in skills if a.all or e["default"]]
    unlicensed = [e["dest"] for e in chosen if e["license"].lower().startswith("none")]
    if unlicensed:              # a repository with no licence gives no right to copy it: never installed
        print(f"skipped, no licence: {', '.join(unlicensed)}")
        chosen = [e for e in chosen if e["dest"] not in unlicensed]

    target, cache = Path(a.target).expanduser(), Path(a.cache).expanduser()
    print(f"{len(chosen)} skills -> {target}")
    if a.dry_run:
        for e in chosen:
            print(f"  {e['dest']:32} {e['repo']}@{e['commit'][:10]}:{e['path']}  ({e['license']})")
        return 0

    target.mkdir(parents=True, exist_ok=True)
    done, skipped, failed = [], [], []
    for e in chosen:
        dest = target / e["dest"]
        if dest.exists() and not a.force:
            skipped.append(e["dest"]); continue
        try:
            src = fetch(e["repo"], e["commit"], cache) / e["path"]
            if not (src / "SKILL.md").exists():
                raise RuntimeError(f"no SKILL.md at {e['path']}")
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(src, dest, ignore=shutil.ignore_patterns(".git"))
            (dest / "UPSTREAM.txt").write_text(
                f"Source:  https://github.com/{e['repo']}/tree/{e['commit']}/{e['path']}\n"
                f"Licence: {e['license']}\nRole in research-os: {e['role']}\n"
                + (f"Note: {e['note']}\n" if e.get("note") else "")
                + "Installed by extras/upstream/install_upstream.py of the repository. Third-party content: read it before relying on it.\n",
                encoding="utf-8")
            done.append(e["dest"])
            print(f"  ok   {e['dest']}")
        except RuntimeError as err:
            failed.append(e["dest"])
            print(f"  FAIL {e['dest']}: {err}")
    print(f"\ninstalled {len(done)}, skipped {len(skipped)} (already there; --force to replace), failed {len(failed)}")
    if skipped:
        print("  skipped:", ", ".join(skipped))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main() or 0)
