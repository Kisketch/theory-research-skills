"""Bring an existing research-os project up to this version of the skill (`rinit.py upgrade <project>`).

What it does, file by file:

- tools/research-os/: replaced by this version's scripts (the old copies are archived first).
- Rule files the agent reads (CLAUDE.md, AGENTS.md, GEMINI.md, .claude/agents/*.md, .codex/agents/*.toml,
  the folder READMEs):
  replaced only if their bytes match a released template, so the user never edited them. A file the user
  edited is left as it is and the new version is written next to it as <file>.new, to merge by hand.
- .claude/settings.json and .codex/hooks.json: hooks of the new template that are missing are added; nothing is
  removed or changed. Codex asks the human to trust changed hooks again (`/hooks`).
- .gitignore: missing lines are added.
- policy.toml: sections and keys that are missing are added; no existing value is changed. A key that is new
  in this version gets the value that reproduces the project's old behaviour (for example
  `min_objections_rereview` = its `min_objections`), so nothing is loosened without a decision. Values that
  still equal an earlier default are listed with the new default; `--new-defaults` applies them and records
  the decision in plan/decisions.md.
- Everything else the project made (RESEARCH.md, plan/, the log, the ledger, methodology/, formal/, figures,
  runs, code, evidence, the paper) is never touched. Template files the project lacks are added.

Every file that is changed is first copied to archive/upgrade-<time>/, with REPORT.md listing each action.
`--dry-run` prints the plan and changes nothing. Run it between sessions: rule files are the cached prefix of
every request, and changing them mid-session starts a new cache.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
TEMPLATE = SKILL / "templates" / "project"
HISTORY = SKILL / "templates" / "history.json"

# Rule files: replaced when unedited, otherwise <file>.new beside them.
RULE_FILES = re.compile(r"^(CLAUDE\.md|AGENTS\.md|GEMINI\.md|\.claude/agents/[^/]+\.md|\.codex/agents/[^/]+\.toml|(.+/)?README\.md|"
                        r"redteam/significance-review\.md)$")
# The user's own documents: added when missing, never replaced.
USER_FILES = {"RESEARCH.md", "plan/plan.md", "plan/decisions.md", "plan/questions.md", "ideas/inbox.md", "data/PROVENANCE.md",
              "methodology/prior/known.md"}
# Keys new in this version, with the value that keeps an older project's behaviour until the human decides.
LEGACY = {"bets.min_objections_rereview": lambda pol: pol.get("bets", {}).get("min_objections", 3),
          "review.merge_types": lambda pol: []}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def flat(d, pre=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat(v, f"{pre}{k}."))
        else:
            out[f"{pre}{k}"] = v
    return out


def toml_value(v) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, str):
        return json.dumps(v)
    if isinstance(v, list):
        return "[" + ", ".join(toml_value(x) for x in v) + "]"
    raise TypeError(v)


class Plan:
    def __init__(self, root: Path, dry: bool):
        self.root, self.dry = root, dry
        self.stamp = time.strftime("%Y%m%d-%H%M%S")
        self.arch = root / "archive" / f"upgrade-{self.stamp}"
        self.lines: list[str] = []
        self.changes = 0

    def note(self, kind, rel, why="", change=True):
        self.lines.append(f"- **{kind}** `{rel}`" + (f": {why}" if why else ""))
        self.changes += change

    def keep_copy(self, rel: str):
        src = self.root / rel
        if self.dry or not src.exists():
            return
        dst = self.arch / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    def write(self, rel: str, data: bytes):
        if self.dry:
            return
        self.keep_copy(rel)
        out = self.root / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)


def added_at_end(data: bytes, known: set, rel: str):
    """If data is an earlier template followed by the user's own lines, return those lines; else None.
    Checks every prefix that ends at a line break against the hashes of the released versions."""
    best = None
    for i, ch in enumerate(data):
        if ch == 10 and i + 1 < len(data) and hashlib.sha256(data[:i + 1]).hexdigest() in known:
            best = i + 1
    if best is None:
        return None
    tail = data[best:].lstrip(b"\n")
    return tail if tail.strip() else None


def merge_settings(old: dict, new: dict) -> tuple[dict, list[str]]:
    """Add the template's hook commands that the project lacks. Nothing is removed or changed."""
    added = []
    have = json.dumps(old)
    hooks = old.setdefault("hooks", {})
    for event, groups in new.get("hooks", {}).items():
        for g in groups:
            for h in g.get("hooks", []):
                cmd = h.get("command", "")
                if cmd and json.dumps(cmd)[1:-1] not in have:
                    hooks.setdefault(event, []).append({k: v for k, v in g.items() if k != "hooks"} | {"hooks": [h]})
                    added.append(f"{event}: {cmd}")
    return old, added


def adapters_merge(old: dict, new: dict) -> tuple[dict, list[str]]:
    """Like merge_settings, but a research-os hook that calls the same script in an older way is updated in place
    (no second copy that would run the check twice)."""
    import adapters
    return adapters.merge_hooks(old, new)


def merge_policy(text: str, tpl: str, old_defaults: dict, new_defaults: bool):
    """Return (new text, added, suggested, applied). Text-level, so the user's comments stay."""
    pol, tp = tomllib.loads(text), tomllib.loads(tpl)
    have, want = flat(pol), flat(tp)
    added, suggested, applied = [], [], []
    # sections of the template, with their text blocks (comments kept)
    blocks = re.split(r"(?m)^(?=\[)", tpl)
    out = text.rstrip("\n") + "\n"
    for blk in blocks:
        m = re.match(r"\[([^\]]+)\]", blk)
        if not m:
            continue
        sec = m.group(1)
        keys = [k for k in want if k.rsplit(".", 1)[0] == sec]
        missing = [k for k in keys if k not in have]
        if not missing:
            continue
        sec_exists = any(k.rsplit(".", 1)[0] == sec for k in have) or re.search(rf"(?m)^\[{re.escape(sec)}\]", text)
        lines = []
        for k in missing:
            short = k.rsplit(".", 1)[1]
            v = want[k]
            if k in LEGACY and not new_defaults:
                v = LEGACY[k](pol)
                why = "keeps this project's earlier behaviour; `--new-defaults` sets " + toml_value(want[k])
            else:
                why = "new in this version"
            lines.append(f"{short} = {toml_value(v)}   # added by rinit.py upgrade: {why}")
            added.append(f"{k} = {toml_value(v)}")
        if sec_exists:
            # insert at the end of the existing section
            pat = re.compile(rf"(?ms)^\[{re.escape(sec)}\]\n.*?(?=^\[|\Z)")
            mm = pat.search(out)
            if mm:
                body = mm.group(0).rstrip("\n") + "\n" + "\n".join(lines) + "\n\n"
                out = out[:mm.start()] + body + out[mm.end():]
                continue
        comment = [ln for ln in blk.splitlines()[1:] if ln.startswith("#")]
        out += "\n[" + sec + "]\n" + "\n".join(comment + lines) + "\n"
    # values that still equal an earlier default
    for k, olds in old_defaults.items():
        if k in have and have[k] in olds and k in want and want[k] != have[k]:
            if new_defaults:
                sec, short = k.rsplit(".", 1)
                pat = re.compile(rf"(?ms)(^\[{re.escape(sec)}\]\n.*?^){re.escape(short)}\s*=\s*[^\n#]*")
                out2, n = pat.subn(lambda m: m.group(1) + f"{short} = {toml_value(want[k])} ", out, count=1)
                if n:
                    out = out2
                    applied.append(f"{k}: {toml_value(have[k])} -> {toml_value(want[k])}")
            else:
                suggested.append(f"{k}: {toml_value(have[k])} (an earlier default) -> {toml_value(want[k])}")
    # keys an earlier upgrade added with the old behaviour's value
    for k in LEGACY:
        sec, short = k.rsplit(".", 1)
        pat = re.compile(rf"(?m)^{re.escape(short)}\s*=\s*([^\n#]*?)\s*# added by rinit\.py upgrade: keeps.*$")
        if k in have and k in want and have[k] != want[k] and pat.search(out):
            if new_defaults:
                out = pat.sub(f"{short} = {toml_value(want[k])}   # set by rinit.py upgrade --new-defaults", out, count=1)
                applied.append(f"{k}: {toml_value(have[k])} -> {toml_value(want[k])}")
            else:
                suggested.append(f"{k}: {toml_value(have[k])} (this project's earlier behaviour) -> {toml_value(want[k])}")
    tomllib.loads(out)  # must still parse
    return out, added, suggested, applied


def upgrade(root: Path, tools: list[str], write_skill_path, new_defaults=False, dry=False) -> int:
    if not (root / "RESEARCH.md").exists() and not (root / "CLAUDE.md").exists():
        raise SystemExit(f"{root} does not look like a research-os project (no RESEARCH.md or CLAUDE.md)")
    hist = json.loads(HISTORY.read_text()) if HISTORY.exists() else {"files": {}, "policy_old_defaults": {}}
    P = Plan(root, dry)

    # 1. tools
    tdir = root / "tools" / "research-os"
    for t in tools:
        src, rel = HERE / t, f"tools/research-os/{t}"
        dst = root / rel
        if dst.exists() and sha(dst) == sha(src):
            continue
        P.note("tool updated" if dst.exists() else "tool added", rel)
        P.write(rel, src.read_bytes())
    if not dry:
        write_skill_path(tdir)

    # 2. template files
    for src in sorted(TEMPLATE.rglob("*")):
        if not src.is_file():
            continue
        rel = str(src.relative_to(TEMPLATE))
        dst = root / rel
        if not dst.exists():
            P.note("added", rel, "missing in the project")
            P.write(rel, src.read_bytes())
            continue
        if sha(dst) == sha(src) or rel in USER_FILES:
            continue
        if rel in (".claude/settings.json", ".codex/hooks.json"):
            try:
                old = json.loads(dst.read_text())
            except json.JSONDecodeError:
                P.note("left as it is", rel, f"not valid JSON; the new version is in {Path(rel).name}.new")
                P.write(rel + ".new", src.read_bytes())
                continue
            merged, added = adapters_merge(old, json.loads(src.read_text()))
            if added:
                P.note("hooks added", rel, "; ".join(added))
                P.write(rel, (json.dumps(merged, indent=2) + "\n").encode())
            continue
        if rel == ".gitignore":
            have = set(dst.read_text().splitlines())
            extra = [ln for ln in src.read_text().splitlines() if ln and ln not in have]
            if extra:
                P.note("lines added", rel, ", ".join(extra))
                P.write(rel, (dst.read_text().rstrip("\n") + "\n" + "\n".join(extra) + "\n").encode())
            continue
        if rel == "policy.toml":
            text, added, suggested, applied = merge_policy(dst.read_text(), src.read_text(),
                                                           hist.get("policy_old_defaults", {}), new_defaults)
            if added or applied:
                P.note("policy merged", rel, "; ".join(added + applied))
                P.write(rel, text.encode())
            for s in suggested:
                P.note("policy value kept", rel, s + " (run with --new-defaults to change it)", change=False)
            if applied and not dry:
                d = root / "plan" / "decisions.md"
                d.parent.mkdir(parents=True, exist_ok=True)
                with d.open("a", encoding="utf-8") as f:
                    f.write(f"\n- {time.strftime('%Y-%m-%d')}: policy defaults updated by `rinit.py upgrade "
                            f"--new-defaults`: {'; '.join(applied)}.\n")
            continue
        if RULE_FILES.match(rel):
            known = set(hist.get("files", {}).get(rel, []))
            tail = added_at_end(dst.read_bytes(), known, rel)
            if sha(dst) in known:
                P.note("replaced", rel, "unedited copy of an earlier template")
                P.write(rel, src.read_bytes())
            elif tail is not None and src.read_bytes().rstrip(b"\n") + b"\n" + tail == dst.read_bytes():
                pass   # already the current template with the user's lines at the end
            elif tail is not None:
                P.note("replaced, your additions kept", rel,
                       "an earlier template with your lines added at the end; they are kept at the end of the new one")
                P.write(rel, src.read_bytes().rstrip(b"\n") + b"\n" + tail)
            else:
                P.note("kept yours", rel, f"you edited it; the new version is {rel}.new, merge by hand")
                if not dry:
                    (root / (rel + ".new")).write_bytes(src.read_bytes())
            continue
        # any other template file that differs is the user's content now
    # 3. adapters for other agent tools that the project has (gemini, cursor, opencode, cline)
    import adapters
    for t in adapters.present(root):
        base = adapters.ADAPTERS / t
        for src in base.rglob("*"):
            rel = str(src.relative_to(base))
            if src.is_file() and (root / rel).exists() and (root / rel).read_bytes() != src.read_bytes() and not dry:
                P.keep_copy(rel)
        adapters.install(root, [t], dry=dry, note=lambda m: P.note("adapter", m.strip(), change=True)
                         if not m.startswith("adapt: done") else None)
    res = root / "RESEARCH.md"
    if res.exists() and "rules on AI use" not in res.read_text(encoding="utf-8", errors="replace"):
        P.note("to do by hand", "RESEARCH.md", "yours, so it was not changed. Add a section on where the work will "
               "go and what that venue, course or contest says about AI help (the new template has one); the "
               "paper's statement on AI use is now checked (package_check.py K9, pdf_audit.py A17)", change=False)
    if not P.changes:
        print("upgrade: the project is already up to date" + ("; these values could move to the new defaults:\n"
              + "\n".join(P.lines) if P.lines else ""))
        return 0
    head = [f"# Upgrade {P.stamp}", "", f"Skill: {SKILL}", "",
            "Every changed file was copied here first. Nothing was deleted.", ""]
    report = "\n".join(head + P.lines) + "\n"
    if dry:
        print("upgrade --dry-run: nothing written\n" + report)
        return 0
    P.arch.mkdir(parents=True, exist_ok=True)
    (P.arch / "REPORT.md").write_text(report, encoding="utf-8")
    print(report)
    print(f"upgrade: done; earlier copies and REPORT.md in {P.arch.relative_to(root)}/. Start a new session so the "
          "agent reads the new rules; merge any *.new file by hand.")
    return 0
