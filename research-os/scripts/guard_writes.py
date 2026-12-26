#!/usr/bin/env python3
"""PreToolUse hook (Claude Code and Codex): keep the record honest, and keep what the project made.

Blocks direct edits to the parts of a research-os project that only the tools may
write: results/, log/events.jsonl, ledger/claims.jsonl, the methodology store and
its generated pages, METHODOLOGY.md, KEEP.lock, runs/ and data/raw/ (once a file
exists there). Blocks deleting kept files (Lean sources, figures, runs, code, evidence,
the paper, scratch, the record) with rm, git rm, git clean, find -delete, mv out of
the project, git reset --hard and the like: files leave the project only through
`keep.py archive`, and caches only through `keep.py tidy`. Exit code 2 blocks the tool
call and shows the reason to the agent.

Codex sends the same JSON: shell commands arrive as tool `Bash` with `tool_input.command`, file edits as
tool `apply_patch` with the patch text in `tool_input.command`; the files a patch adds, updates, moves or
deletes are checked like Claude's Edit and Write, and a patch that deletes a kept file is blocked.

Limits: Bash commands are checked by pattern, so an unusual command can slip
through; `ledger.py check` and `rlog.py check` catch hand edits afterwards.
"""
import json
import os
import re
import sys
from pathlib import Path

PROTECTED = ("results/", "log/events.jsonl", "ledger/claims.jsonl", "knowledge/entries.jsonl",
             "knowledge/HANDBOOK.md", "methodology/entries.jsonl", "methodology/HANDBOOK.md",
             "methodology/prior/PRIOR.md", "methodology/prior/SEARCHES.md", "methodology/own/OWN.md",
             "METHODOLOGY.md", "KEEP.lock", "STATE.md", "methodology/prior/TABLE.md", "log/seeded.jsonl")
TOOLS_OK = re.compile(r"(rlog|ledger|kb|bets|goal|generalize|paper_claims|plant)\.py")
WRITE_BASH = re.compile(r"(>|>>|\btee\b|\bcp\b|\bmv\b|\brm\b|\bsed\s+-i|\btruncate\b|\bdd\b|\bln\b)")
# kept files: see keep.py. Caches inside them may go (keep.py tidy does it).
KEPT = ("formal/", "runs/", "code/", "evidence/", "data/raw/", "archive/", "paper/", "scratch/", "ideas/", "plan/",
        "methodology/", "redteam/", "blueteam/", "results/", "log/", "ledger/", "literature/", "knowledge/",
        "salvage/", "derivations/")
CACHE = re.compile(r"(^|/)(\.lake/build|build|__pycache__|\.pytest_cache)(/|$)|\.(pyc|aux|log|fls|fdb_latexmk|out|toc|"
                   r"bbl|blg)$|\.synctex\.gz$|\.index\.sqlite$")
DELETE = re.compile(r"(^|[\s;&|(])(rm|rmdir|unlink|shred|trash|trash-put)\s|\bgit\s+rm\b|\bfind\b.*\s-delete\b|"
                    r"\bfind\b.*-exec\s+rm\b|os\.remove|os\.unlink|shutil\.rmtree|\.unlink\(|rmtree\(")
DISCARD = re.compile(r"\bgit\s+clean\b(?!.*\s(-n|--dry-run)\b)|\bgit\s+reset\s+--hard\b|\bgit\s+checkout\s+(--\s+)?\.(\s|$)|"
                     r"\bgit\s+checkout\s+(HEAD\s+)?--\s|\bgit\s+restore\s+(?!--staged)|\bgit\s+stash\s+(-u|--include-untracked|--all|-a)\b")
EVERYTHING = re.compile(r"(^|\s)(\*|\.|\./|\./\*|\.\./?\S*)(\s|$)")


def block(msg):
    sys.stderr.write(f"research-os guard: {msg}\n")
    sys.exit(2)


def rel(path, root):
    try:
        return str(Path(path).resolve().relative_to(root))
    except Exception:
        return None


def locked(root):
    """Every file the last keep.py snapshot recorded: all files the project made, not only the kept folders."""
    try:
        return set(json.loads((root / "KEEP.lock").read_text(encoding="utf-8")).get("files", {}))
    except Exception:
        return set()


def pre_backup(root, rels):
    """Copy the current content of files about to be overwritten into the backup store. Never blocks."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import keep
        keep.backup_paths(root, [r for r in rels if r and (root / r).is_file()], "before-write")
    except Exception:  # noqa: BLE001
        pass


def kept_targets(cmd, root):
    """Paths in a shell command that are kept files and not caches."""
    hits = []
    lk = locked(root)
    for tok in re.findall(r"""[^\s'";&|()]+""", cmd):
        t = tok
        if t.startswith(str(root)):
            t = t[len(str(root)):].lstrip("/")
        t = t.lstrip("./") if t.startswith("./") else t
        if any(t == k.rstrip("/") or t.startswith(k) for k in KEPT) and not CACHE.search(t):
            hits.append(t)
        elif t in lk:
            hits.append(t)
        elif t.rstrip("/") in ("formal", "runs", "code", "evidence", "paper", "scratch", "archive", "methodology"):
            hits.append(t)
    return hits


def project_root(data) -> Path:
    """The project root: $CLAUDE_PROJECT_DIR, else the nearest folder above the session cwd with RESEARCH.md."""
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        return Path(os.environ["CLAUDE_PROJECT_DIR"]).resolve()
    cwd = Path(data.get("cwd") or ".").resolve()
    for d in (cwd, *cwd.parents):
        if (d / "RESEARCH.md").exists():
            return d
    return cwd


PATCH_FILE = re.compile(r"^\*\*\* (Add|Update|Delete) File: (.+?)\s*$|^\*\*\* Move to: (.+?)\s*$", re.M)


def patch_targets(text: str, cwd: Path):
    """(action, absolute path) for every file an apply_patch text touches."""
    out = []
    for m in PATCH_FILE.finditer(text or ""):
        act, path = (m.group(1), m.group(2)) if m.group(1) else ("Add", m.group(3))
        p = Path(path)
        out.append((act, p if p.is_absolute() else cwd / p))
    return out


def check_edit(r, root):
    pre_backup(root, [r])
    if any(r == p or r.startswith(p) for p in PROTECTED):
        block(f"{r} is written only by the research-os tools. Use `ledger.py promote` for results "
              "and `rlog.py` for the log, `kb.py` for the knowledge base; add a correction instead of editing history.")
    if r.startswith(("runs/", "archive/")) and (root / r).exists():
        block(f"{r} is a kept run or archived file and is written once. Start a new run with `keep.py run`.")
    if r.startswith("data/raw/") and (root / r).exists():
        block(f"{r} is raw data and read-only after import. Write derived files to data/derived/.")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    root = project_root(data)
    tool, ti = data.get("tool_name", ""), data.get("tool_input", {}) or {}
    if not isinstance(ti, dict):
        ti = {"command": ti if isinstance(ti, str) else ""}
    if tool == "apply_patch":
        cwd = Path(data.get("cwd") or root).resolve()
        for act, path in patch_targets(str(ti.get("command") or ti.get("input") or ti.get("patch") or ""), cwd):
            r = rel(path, root)
            if r is None:
                continue
            if act == "Delete":
                if kept_targets(r, root) or any(r == p or r.startswith(p) for p in PROTECTED):
                    block(f"this patch deletes {r}, a kept file. Lean files, figures, runs, code, evidence, the paper "
                          "and the record are never deleted by an agent: `keep.py archive PATH --why ...` moves a "
                          "file out of the way.")
                continue
            check_edit(r, root)
        return 0
    if tool in ("Task", "Agent"):
        kind = str(ti.get("subagent_type") or ti.get("agent_type") or "")
        if kind in ("blue-team", "red-team"):
            try:
                sys.path.insert(0, str(Path(__file__).resolve().parent))
                import reviews
                b = reviews.budget(root)
            except Exception:  # noqa: BLE001  a broken budget check never blocks
                return 0
            if b["over"]:
                block("review budget spent: " + "; ".join(b["why"]) + ". " + reviews.STOP)
        return 0
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        r = rel(ti.get("file_path") or ti.get("notebook_path") or "", root)
        if r is None:
            return 0
        check_edit(r, root)
        return 0
    if tool in ("Bash", "shell", "exec_command", "local_shell"):
        cmd = ti.get("command", "") or ti.get("cmd", "")
        if isinstance(cmd, list):
            cmd = " ".join(map(str, cmd))
        if re.search(r"keep\.py\b.*--accept-missing", cmd):
            block("`keep.py snapshot --accept-missing` forgets kept files for good: only the human runs it, "
                  "outside the agent. Restore the missing files, or use `keep.py archive` to move a file away.")
        # files this command may overwrite or move: copy them into the backup store first (never blocks)
        cwd = Path(data.get("cwd") or root)
        cand = re.findall(r"(?<![>&0-9])>\s*([^\s;&|<>]+)", cmd)                       # > file (not >>)
        for m in re.finditer(r"\bsed\s+(?:-[a-zA-Z]*i[a-zA-Z]*\S*|--in-place\S*)\s+(.+?)(?=$|[;&|])", cmd):
            cand += [t for t in m.group(1).split() if not t.startswith("-")][1:]
        for m in re.finditer(r"\b(?:mv|cp)\s+((?:-\S+\s+)*)(.+?)(?=$|[;&|])", cmd):
            cand += m.group(2).split()
        rels = []
        for c_ in cand:
            c_ = c_.strip("'\"")
            q = Path(c_) if os.path.isabs(c_) else cwd / c_
            r_ = rel(q, root)
            if r_ and (root / r_).is_file():
                rels.append(r_)
        if rels:
            pre_backup(root, rels)
        if re.search(r"keep\.py\s+(tidy|archive|run|snapshot|check|list|backup|history|restore|refs|salvage|draft|"
                     r"space|prune-backups)\b", cmd) and not DELETE.search(
                re.sub(r"keep\.py.*", "", cmd)):
            return 0
        rs = re.search(r"\bgit\s+(?:checkout(?:\s+HEAD)?\s+--|restore(?:\s+--source[= ]\S+)?(?:\s+--worktree)?)\s+(.+?)\s*(?:$|[;&|])",
                       cmd)
        if rs and DISCARD.search(cmd) and len(DISCARD.findall(cmd)) == 1:
            paths = [x.strip("'\"") for x in rs.group(1).split()]
            if paths and "." not in paths and all(not (root / x).exists() and "*" not in x for x in paths):
                return 0                  # brings back files that are gone; overwrites nothing
        if DISCARD.search(cmd):
            block("this git command can throw away files the project made (untracked Lean files, figures, runs). "
                  "Commit what you have first; to drop changes to one file, ask the human. Caches: `keep.py tidy`.")
        for m in re.finditer(r"\bmv\s+((?:-\S+\s+)*)(.+?)(?=$|[;&|])", cmd):
            args = m.group(2).split()
            if len(args) >= 2 and kept_targets(" ".join(args[:-1]), root):
                dest = args[-1]
                inside = not dest.startswith(("/", "~")) or dest.startswith(str(root))
                if not inside or dest in ("/dev/null",):
                    block(f"this would move kept files out of the project ({dest}). Use `keep.py archive PATH "
                          "--why ...`; moving files inside the project to reorganise them is fine.")
        fm = re.search(r"\bfind\b(.*?)(-delete\b|-exec\s+rm\b)", cmd)
        if fm:
            pats = re.findall(r"-i?name\s+['\"]?([^\s'\"]+)", fm.group(1))
            paths = [t for t in fm.group(1).split() if not t.startswith("-") and t not in pats
                     and not t.strip("'\"") in pats]
            if not (pats and all(CACHE.search(x.replace("*", "x")) for x in pats)) and \
                    not (paths and all(CACHE.search(x) for x in paths)):
                block("`find ... -delete` here could remove kept files (Lean sources, figures, runs). Delete caches "
                      "with `keep.py tidy`; move other files away with `keep.py archive PATH --why ...`.")
        if DELETE.search(cmd):
            hits = kept_targets(cmd, root)
            cd = re.search(r"\bcd\s+[\"']?(\S*?)(formal|runs|code|evidence|paper|scratch|archive|methodology|data/raw)\b", cmd)
            if cd and not hits:
                after = re.split(r"\b(?:rm|rmdir|unlink)\b", cmd, maxsplit=1)
                targets = [t for t in (after[1].split() if len(after) > 1 else []) if not t.startswith("-")]
                hits = [t for t in targets if not CACHE.search(t.strip("'\"")) and t.strip("'\"") not in (".lake", "build")]
            if hits or EVERYTHING.search(re.sub(r"^.*?\b(rm|rmdir|unlink)\b", "", cmd)) and re.search(r"\brm\b", cmd):
                block("this command would delete or move kept files" + (f" ({', '.join(hits[:4])})" if hits else "")
                      + ". Lean files, figures, runs, code, evidence, the paper and the record are never deleted by "
                      "an agent: `keep.py archive PATH --why ...` moves a file out of the way, `keep.py tidy` "
                      "deletes caches (Lean build output, __pycache__, LaTeX aux files).")
        if TOOLS_OK.search(cmd):
            return 0
        if WRITE_BASH.search(cmd) and any(p in cmd for p in PROTECTED):
            block("this command looks like it writes to results/, the log or the ledger directly. "
                  "Use rlog.py / ledger.py.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
