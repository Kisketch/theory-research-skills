#!/usr/bin/env python3
r"""Audit a Lean 4 project before a formal proof counts as evidence.

Run every command inside the Lean project folder (the folder with lakefile.* and
lean-toolchain; in a research-os project this is formal/).

    lean_audit.py verify [--report FILE]     # THE GATE: every check below, with a real compile
    lean_audit.py scan [files or folders]    # forbidden constructs (sorry, axiom, native_decide, macros ...)
    lean_audit.py deps                       # libraries: only Lean core, Mathlib and what Mathlib pins
    lean_audit.py freeze FILE NAME --claim C007 --reviewed-by agent-B (--witness W | --no-hypotheses)
    lean_audit.py freeze-file FILE --claim C007 --reviewed-by agent-B --reason "..."
    lean_audit.py statements                 # frozen text unchanged, not vacuous, dependencies frozen
    lean_audit.py build                      # `lake build`; fails on any error, any sorry, any uncompiled file
    lean_audit.py axioms FILE NAME [NAME ...]  # `#print axioms`; only propext, Classical.choice, Quot.sound
    lean_audit.py stats [--json]             # what may be counted: theorems, arithmetic bookkeeping, frozen results
    lean_audit.py toolchain [--set] [--offline]   # the newest STABLE Lean release that Mathlib has a release
                                             # for, read from the official release pages now, never from memory;
                                             # --set writes lean-toolchain and the Mathlib tag in the lakefile

`scan`, `deps`, `freeze`, `freeze-file` and `statements` read text and need no
Lean. `build`, `axioms` and `verify` need `lake` on PATH. `verify` never passes
without a real compile: a Lean file that was never compiled proves nothing.

A formal proof is `formal` evidence (V4) only when `verify` ends with the line
"lean_audit verify: PASS" and its report is the evidence artifact. ledger.py
refuses `--kind formal` evidence without such a report. The blue team re-runs
`verify` itself instead of trusting the report.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

STANDARD_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
ATTRS = r"(?:@\[[^\]]*\]\s*)?"
MODS = r"(?:(?:private|protected|noncomputable|local|scoped|partial|nonrec|unsafe|public)\s+)*"

# (name, regex on comment-stripped text, severity, why)
#   error  : always fails.
#   review : allowed only in a file that someone other than the prover reviewed and froze
#            with `freeze-file`; anywhere else it fails like an error.
#   warn   : printed, does not fail.
PATTERNS = [
    ("sorry", r"\bsorry\b", "error", "unfinished proof"),
    ("admit", r"\badmit\b", "error", "unfinished proof"),
    ("sorryAx", r"\bsorryAx\b", "error", "sorry written by hand"),
    ("axiom declaration", rf"^\s*{ATTRS}{MODS}axiom\s+\S+", "error",
     "a new axiom can make anything provable"),
    ("native_decide", r"\bnative_decide\b|\bdecide\s*\+\s*native\b|\bnative\s*:=\s*true\b", "error",
     "trusts the compiler instead of the kernel"),
    ("ofReduceBool / ofReduceNat", r"\bofReduce(Bool|Nat)\b", "error", "trusts the compiler"),
    ("trustCompiler", r"\btrustCompiler\b", "error", "trusts the compiler"),
    ("unsafe", r"\bunsafe\b", "error", "bypasses the kernel"),
    ("partial def", rf"^\s*{ATTRS}(?:(?:private|protected|noncomputable)\s+)*partial\s+def\b", "error",
     "the kernel cannot see its body"),
    ("implemented_by", r"\bimplemented_by\b", "error", "swaps in unchecked code"),
    ("extern", r"@\[\s*extern\b", "error", "swaps in unchecked code"),
    ("csimp", r"@\[\s*csimp\b", "error", "replaces compiled code"),
    ("kernel / debug option", r"set_option\s+(debug\.\S+|\S*skipKernelTC\S*|\S*[Kk]ernel\S*)", "error",
     "can switch off kernel checking"),
    ("autoImplicit true", r"set_option\s+(relaxedAutoImplicit|autoImplicit)\s+true", "error",
     "a misspelt name silently becomes a new variable, so the statement means something else"),
    ("environment hacking",
     r"\b(addDecl|addAndCompile|addDeclWithoutChecking|modifyEnv|setEnv|replaceConst)\b"
     r"|\bEnvironment\.(add|replay|ofKernelEnv)\b", "error",
     "adds or replaces declarations without the normal checks"),
    ("initialize", r"^\s*(builtin_)?initialize\b", "error", "runs arbitrary code when the file is loaded"),
    ("code execution command", r"^\s*(#eval|#exit|run_cmd|run_tac|run_elab|run_meta)\b", "error",
     "runs code during elaboration (#exit: skips the rest of the file)"),
    ("syntax extension", rf"^\s*{ATTRS}{MODS}(macro|macro_rules|syntax|elab|elab_rules|declare_syntax_cat)\b",
     "error", "can redefine a tactic or notation so that the proof is not what it looks like"),
    ("notation", rf"^\s*{ATTRS}{MODS}(notation|infix|infixl|infixr|prefix|postfix)\b", "review",
     "changes how a statement reads"),
    ("instance", rf"^\s*{ATTRS}{MODS}instance\b|attribute\s*\[[^\]]*\binstance\b|@\[[^\]]*\binstance\b",
     "review", "a local instance can change what +, ≤ or ∣ mean in a statement"),
    ("opaque", rf"^\s*{ATTRS}{MODS}opaque\s+\S+", "review", "its value is hidden from the kernel"),
    ("decide := true", r"\bdecide\s*:=\s*true\b", "warn", "slow kernel evaluation; check it is intended"),
]

# Packages Mathlib itself pins. Used only when .lake/packages/mathlib/lake-manifest.json
# (the exact list for the Mathlib version in use) is not there yet.
MATHLIB_PINNED = {"mathlib", "batteries", "qq", "aesop", "proofwidgets", "importgraph",
                  "leansearchclient", "plausible", "cli"}
TRUSTED_OWNERS = ("github.com/leanprover-community/", "github.com/leanprover/")
IMPORT_ROOTS = {"Init", "Std", "Lean", "Mathlib", "Batteries", "Aesop", "Qq", "ProofWidgets",
                "ImportGraph", "LeanSearchClient", "Plausible"}

DECL_KINDS = "theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|example"
STATEMENT_KINDS = {"theorem", "lemma"}
OPEN, CLOSE = "([{⟨⦃", ")]}⟩⦄"


# ---------------------------------------------------------------- text helpers

def strip_comments(src: str) -> str:
    out, i, depth, n = [], 0, 0, len(src)
    while i < n:
        if src.startswith("/-", i):
            depth += 1; i += 2; continue
        if depth and src.startswith("-/", i):
            depth -= 1; i += 2; continue
        if depth:
            out.append("\n" if src[i] == "\n" else " "); i += 1; continue
        if src.startswith("--", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if src[i] == '"':
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            out.append('"' + " " * max(0, j - i - 1) + '"'); i = j + 1; continue
        out.append(src[i]); i += 1
    return "".join(out)


def norm(s: str) -> str:
    return " ".join(s.replace("->", "→").split())


def sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def lean_files(paths):
    for p in map(Path, paths or ["."]):
        if p.is_dir():
            yield from sorted(q for q in p.rglob("*.lean")
                              if ".lake" not in q.parts and "lake-packages" not in q.parts)
        elif p.suffix == ".lean":
            yield p


def until_top_level(text: str, start: int, stops) -> int:
    depth, i = 0, start
    while i < len(text):
        c = text[i]
        if c in OPEN:
            depth += 1
        elif c in CLOSE:
            depth -= 1
        elif depth == 0 and any(text.startswith(s, i) for s in stops):
            return i
        i += 1
    return -1


def top_level_split(s: str, sep: str):
    parts, depth, cur, i = [], 0, [], 0
    while i < len(s):
        c = s[i]
        if c in OPEN:
            depth += 1
        elif c in CLOSE:
            depth -= 1
        if depth == 0 and s.startswith(sep, i):
            parts.append("".join(cur)); cur = []; i += len(sep); continue
        cur.append(c); i += 1
    parts.append("".join(cur))
    return [norm(p) for p in parts]


def top_groups(s: str):
    groups, depth, start = [], 0, 0
    for i, c in enumerate(s):
        if c in OPEN:
            if depth == 0:
                start = i
            depth += 1
        elif c in CLOSE:
            depth -= 1
            if depth == 0:
                groups.append(s[start + 1:i])
    return groups


def strip_outer(s: str) -> str:
    """Remove parentheses that enclose the whole expression."""
    s = s.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        for i, c in enumerate(s):
            depth += (c in OPEN) - (c in CLOSE)
            if depth == 0:
                break
        if i != len(s) - 1:
            break
        s = s[1:-1].strip()
    return s


def decl_matches(text: str, token: str):
    """Declaration headers that declare TOKEN as written (its kind in group 1)."""
    return re.finditer(rf"(?m)^[ \t]*{ATTRS}{MODS}({DECL_KINDS})\s+{re.escape(token)}(?=[\s:({{\[⦃]|$)", text)


def namespace_at(text: str, pos: int):
    """The namespace open at POS, as a list of name parts (tracks namespace / section / mutual / end)."""
    stack = []
    for m in re.finditer(r"(?m)^[ \t]*(?:(?:noncomputable|public)\s+)*(namespace|section|mutual|end)\b[ \t]*([^\s]*)",
                         text[:pos]):
        kw, arg = m.group(1), m.group(2)
        if kw == "namespace":
            stack.append(("ns", arg.split(".")))
        elif kw in ("section", "mutual"):
            stack.append((kw, []))
        else:
            n = len(arg.split(".")) if arg else 1
            while n > 0 and stack:
                n -= max(1, len(stack.pop()[1]))
    return [part for kind, parts in stack if kind == "ns" for part in parts]


def locate(text: str, name: str):
    """[(match, fully qualified name, token as written)] for declarations that NAME can refer to.
    NAME may be short (`foo`) or fully qualified (`Ns.foo`)."""
    parts = name.split(".")
    seen, out = set(), []
    for k in range(len(parts)):
        token = ".".join(parts[k:])
        for m in decl_matches(text, token):
            if m.start() in seen:
                continue
            q = token[len("_root_."):] if token.startswith("_root_.") else ".".join(namespace_at(text, m.start()) + [token])
            if q == name or q.endswith("." + name):
                seen.add(m.start()); out.append((m, q, token))
    return out


def decl_end(text: str, start: int) -> int:
    """End of the declaration at START: the next line that starts in column 0 with a new command."""
    nl = text.find("\n", start)
    if nl < 0:
        return len(text)
    m = re.compile(r"(?m)^(?![ \t|]|deriving\b|$)").search(text, nl + 1)
    return m.start() if m else len(text)


class Ambiguous(Exception):
    pass


def decl_parts(path: Path, name: str):
    """(kind, header up to ':=', whole declaration, proof body, qualified name, token as written),
    whitespace-normalized; None if absent. Raises Ambiguous if NAME fits more than one declaration."""
    text = strip_comments(path.read_text(encoding="utf-8"))
    hits = locate(text, name)
    if not hits:
        return None
    if len(hits) > 1:
        raise Ambiguous(f"{name} fits {', '.join(q for _, q, _ in hits)} in {path}; give the full name")
    m, qualified, token = hits[0]
    full = text[m.start():decl_end(text, m.start())]
    cut = until_top_level(full, 0, [":=", " where", "\nwhere", "\n|"])
    header = full if cut < 0 else full[:cut]
    body = "" if cut < 0 else full[cut:].lstrip(":= \n").strip()
    return m.group(1), norm(header), norm(full), norm(body), qualified, token


# ---------------------------------------------------------------- vacuity

def split_signature(header: str, name: str):
    """Types of the named binders, and the type after the top-level colon."""
    rest = header.split(name, 1)[1] if name in header else header
    colon = until_top_level(rest, 0, [":"])
    binders_txt, typ = (rest[:colon], rest[colon + 1:]) if colon >= 0 else (rest, "")
    types = []
    for g in top_groups(binders_txt):
        c = until_top_level(g, 0, [":"])
        if c >= 0:
            types.append(norm(g[c + 1:]))
    return types, norm(typ)


def squash(t: str) -> str:
    return re.sub(r"\s+", "", strip_outer(t))


def absurd(t: str) -> bool:
    t = strip_outer(t)
    if t in ("False", "¬True", "¬ True", "Empty"):
        return True
    m = re.fullmatch(r"(\d+)\s*=\s*(\d+)", t)
    if m and m.group(1) != m.group(2):
        return True
    m = re.fullmatch(r"(.+?)\s*(≠|<|>)\s*(.+)", t)
    return bool(m and squash(m.group(1)) == squash(m.group(3)))


def vacuity_problems(header: str, name: str):
    """Reasons a theorem statement may prove nothing. A heuristic screen, not a proof of meaning."""
    probs = []
    if re.search(r"\bTrue\b", header):
        probs.append("the statement mentions True; a statement that is or contains True can be proved "
                     "without proving anything")
    binders, typ = split_signature(header, name)
    if not typ:
        probs.append("no type found after the theorem's colon")
        return probs
    pieces = top_level_split(typ, "→")
    hyps = binders + pieces[:-1]
    concl = strip_outer(pieces[-1])
    while re.match(r"^(∀|∃|∃!)[^,]*,", concl):
        concl = strip_outer(re.sub(r"^(∀|∃|∃!)[^,]*,\s*", "", concl, count=1))
    for h in hyps:
        if absurd(h):
            probs.append(f"hypothesis `{h}` can never hold, so the theorem is vacuously true")
    for rel in ("=", "↔", "≤"):
        sides = top_level_split(concl, rel)
        if len(sides) == 2 and sides[0] and squash(sides[0]) == squash(sides[1]):
            probs.append(f"the conclusion `{concl}` is true by reflexivity")
    if concl and any(squash(h) == squash(concl) for h in hyps):
        probs.append(f"the conclusion `{concl}` is one of the hypotheses")
    return probs


TRIVIAL_PROOF = re.compile(r"^(by\s+)?(trivial|True\.intro|⟨⟩|\(\)|exact\s+trivial|simp|tauto|decide|rfl|aesop)$")
CONTRA_START = re.compile(r"^(by\s+)?(exfalso|contradiction|absurd|exact\s+absurd|False\.elim|nomatch|"
                          r"exact\s+False\.elim|exact\s+\(?\w+\)?\.elim|simp_all)\b")


# ---------------------------------------------------------------- lock

def lock_path() -> Path:
    return Path("STATEMENTS.lock")


def load_lock():
    if not lock_path().exists():
        return {"version": 2, "decls": {}, "files": {}}
    data = json.loads(lock_path().read_text(encoding="utf-8"))
    if "version" not in data:  # earlier format: {name: {file, claim, reviewed_by, statement, sha256}}
        decls = {k: {"file": v["file"], "claim": v["claim"], "reviewed_by": v["reviewed_by"], "kind": "theorem",
                     "role": "statement", "text": v["statement"], "sha256": v["sha256"]} for k, v in data.items()}
        return {"version": 2, "decls": decls, "files": {}}
    data.setdefault("files", {})
    return data


def save_lock(lock):
    lock_path().write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def frozen_text(kind: str, header: str, full: str) -> str:
    return header if kind in STATEMENT_KINDS else full


def reviewed_files(lock):
    ok = set()
    for f, rec in lock.get("files", {}).items():
        p = Path(f)
        if p.exists() and sha(p.read_text(encoding="utf-8")) == rec["sha256"]:
            ok.add(p.resolve())
    return ok


# ---------------------------------------------------------------- scan

def scan(paths, quiet=False) -> int:
    reviewed = reviewed_files(load_lock())
    errors = 0
    for f in lean_files(paths):
        text = strip_comments(f.read_text(encoding="utf-8"))
        is_reviewed = f.resolve() in reviewed
        for ln, line in enumerate(text.splitlines(), 1):
            for name, pat, sev, why in PATTERNS:
                if not re.search(pat, line):
                    continue
                if sev == "review":
                    tag = "ok" if is_reviewed else "REVIEW"
                else:
                    tag = sev.upper()
                errors += tag in ("ERROR", "REVIEW")
                if tag != "ok" or not quiet:
                    extra = " (allowed only in a file frozen with freeze-file)" if tag == "REVIEW" else ""
                    print(f"{tag:6} {f}:{ln}: {name}: {why}{extra}: {line.strip()[:90]}")
    print(f"scan: {errors} error(s)")
    return 1 if errors else 0


# ---------------------------------------------------------------- deps

def find_policy():
    for d in [Path.cwd(), *Path.cwd().parents]:
        if (d / "policy.toml").exists():
            try:
                import tomllib
                return tomllib.loads((d / "policy.toml").read_text(encoding="utf-8")).get("lean", {})
            except Exception as e:  # noqa: BLE001
                print(f"WARN   could not read {d / 'policy.toml'}: {e}")
                return {}
    return {}


def deps() -> int:
    bad = 0

    def err(msg):
        nonlocal bad
        bad += 1
        print(f"ERROR  {msg}")

    extra = {}
    for p in find_policy().get("extra_packages", []):
        n = str(p.get("name", "")).lower()
        if p.get("approved_by") and p.get("reason"):
            extra[n] = p
        else:
            err(f"policy.toml [lean] extra package '{n}' has no approved_by and reason, so it is not approved")

    lakefile = next((p for p in (Path("lakefile.lean"), Path("lakefile.toml")) if p.exists()), None)
    if not lakefile:
        err("no lakefile.lean or lakefile.toml here: run this inside the Lean project folder")
        print(f"deps: {bad} error(s)")
        return 1
    lf = strip_comments(lakefile.read_text(encoding="utf-8")) if lakefile.suffix == ".lean" else lakefile.read_text(encoding="utf-8")
    if not re.search(r"autoImplicit[^\n]*false", lf):
        err(f"{lakefile}: autoImplicit is not set to false (Mathlib sets it false). With it on, a misspelt name "
            "in a statement silently becomes a new variable. lakefile.toml: autoImplicit = false under "
            "[leanOptions]; lakefile.lean: leanOptions := #[⟨`autoImplicit, false⟩]")
    if not re.search(r"mathlib", lf, re.I):
        print(f"WARN   {lakefile} does not require Mathlib")
    elif not re.search(r"(@\s*\"[^\"]+\"|rev\s*=\s*\"[^\"]+\")", lf):
        print(f"WARN   {lakefile}: Mathlib is not pinned to a tag or commit in the lakefile (the manifest "
              "pins it; write the tag, e.g. @ \"v4.xx.0\", so the version is visible)")

    tc = Path("lean-toolchain").read_text().strip() if Path("lean-toolchain").exists() else ""
    if not tc:
        err("no lean-toolchain file: the Lean version is not pinned (`lean_audit.py toolchain --set`)")
    elif UNSTABLE.search(tc.split(":")[-1]):
        err(f"lean-toolchain is {tc}, a release candidate or nightly: use the newest stable release that Mathlib "
            "has a release for (`lean_audit.py toolchain --set`)")
    mtc = Path(".lake/packages/mathlib/lean-toolchain")
    if tc and mtc.exists() and mtc.read_text().strip() != tc:
        err(f"lean-toolchain is {tc} but the pinned Mathlib was made for {mtc.read_text().strip()}")

    man = Path("lake-manifest.json")
    pkgs = []
    if not man.exists():
        err("no lake-manifest.json: run `lake update` once and keep the manifest, so every dependency is pinned")
    else:
        pkgs = json.loads(man.read_text(encoding="utf-8")).get("packages", [])
    mman = Path(".lake/packages/mathlib/lake-manifest.json")
    pinned = ({p["name"].lower() for p in json.loads(mman.read_text()).get("packages", [])} | {"mathlib"}
              if mman.exists() else MATHLIB_PINNED)
    for p in pkgs:
        name, url = p.get("name", "?"), p.get("url", "") or ""
        low = name.lower()
        if low in extra:
            print(f"ok     {name}: approved by {extra[low]['approved_by']} ({extra[low]['reason']})")
        elif low not in pinned:
            err(f"dependency '{name}' ({url or p.get('type')}) is neither Mathlib nor a package Mathlib pins. "
                "Remove it, or ask the user to approve it in policy.toml [lean] extra_packages")
        elif p.get("type", "git") == "git" and not any(o in url.lower() for o in TRUSTED_OWNERS):
            err(f"dependency '{name}' comes from {url}, not from leanprover-community or leanprover")
        else:
            print(f"ok     {name} @ {str(p.get('rev', '?'))[:12]}")

    roots = set(IMPORT_ROOTS) | {r for p in extra.values() for r in p.get("import_roots", [])}
    imp = re.compile(r"(?m)^\s*(?:(?:public|private|meta)\s+)*import\s+(?:all\s+)?(.+)$")
    for f in lean_files(["."]):
        for m in imp.finditer(strip_comments(f.read_text(encoding="utf-8"))):
            for mod in m.group(1).split():
                if Path(*mod.split(".")).with_suffix(".lean").exists():
                    continue  # a file of this project
                root = mod.split(".")[0]
                if root == "Lean":
                    print(f"WARN   {f}: import {mod}: the metaprogramming API is not needed for proofs")
                elif root not in roots:
                    err(f"{f}: import {mod}: not Lean core, not Mathlib or a package it pins, "
                        "and not a file of this project")
    print(f"deps: {bad} error(s)")
    return 1 if bad else 0


# ---------------------------------------------------------------- statements

def local_decl_names():
    pat = re.compile(rf"(?m)^[ \t]*{ATTRS}{MODS}(def|abbrev|structure|class|inductive|opaque|instance)\s+([^\s:({{\[⦃]+)")
    names = {}
    for f in lean_files(["."]):
        for m in pat.finditer(strip_comments(f.read_text(encoding="utf-8"))):
            names[m.group(2).split(".")[-1]] = (m.group(2), f)
    return names


def statements(quiet=False) -> int:
    lock = load_lock()
    if not lock["decls"]:
        print("ERROR  no frozen statements (STATEMENTS.lock missing or empty)")
        print("statements: 1 error(s)")
        return 1
    bad = 0

    def err(msg):
        nonlocal bad
        bad += 1
        print(f"ERROR  {msg}")

    reviewed = reviewed_files(lock)
    for f, rec in lock["files"].items():
        p = Path(f)
        if not p.exists():
            err(f"reviewed file {f} is gone")
        elif p.resolve() not in reviewed:
            err(f"DRIFT reviewed file {f} changed after {rec['reviewed_by']} reviewed it")
        elif not quiet:
            print(f"ok     reviewed file {f}")

    locals_ = local_decl_names()
    frozen_short = {n.split(".")[-1] for n in lock["decls"]}
    for name, rec in lock["decls"].items():
        p = Path(rec["file"])
        try:
            parts = decl_parts(p, name) if p.exists() else None
        except Ambiguous as e:
            err(str(e)); continue
        if not parts:
            err(f"{name} ({rec['claim']}): not found in {rec['file']}")
            continue
        kind, header, full, body, _, token = parts
        now = frozen_text(kind, header, full)
        if sha(now) != rec["sha256"]:
            err(f"DRIFT {name} ({rec['claim']})\n  was: {rec['text']}\n  now: {now}")
            continue
        if not quiet:
            print(f"ok     {name} ({rec['claim']}, {rec.get('role', 'statement')})")
        if kind not in STATEMENT_KINDS:
            continue
        for prob in vacuity_problems(header, token):
            err(f"{name}: {prob}")
        if rec.get("role") == "statement":
            w = rec.get("witness")
            if w and w not in lock["decls"]:
                err(f"{name}: its witness {w} is not frozen")
            if not w and not rec.get("no_hypotheses"):
                err(f"{name}: no non-vacuity witness (freeze it again with --witness or --no-hypotheses)")
            if TRIVIAL_PROOF.match(body):
                print(f"WARN   {name}: one-step proof `{body}`; the reviewer confirms the statement is not trivial")
            if CONTRA_START.match(body):
                print(f"WARN   {name}: the proof starts by deriving a contradiction from the hypotheses; "
                      "check that the witness really satisfies all of them")
        src = strip_comments(p.read_text(encoding="utf-8"))
        if re.search(r"(?m)^\s*(variable|include|omit)\b", src) and p.resolve() not in reviewed:
            err(f"{name}: {rec['file']} uses variable/include/omit; hypotheses declared that way are not in the "
                "frozen text. State every hypothesis in the theorem itself")
        sig = header.split(token, 1)[-1]
        for short, (full_name, where) in locals_.items():
            if short in frozen_short or where.resolve() in reviewed:
                continue
            if re.search(rf"(?<![\w.']){re.escape(short)}(?![\w'])", sig):
                err(f"{name}: the statement uses this project's own definition {full_name} ({where}), which is "
                    "not frozen. After review, freeze it (freeze) or its whole file (freeze-file)")
    print(f"statements: {bad} error(s)")
    return 1 if bad else 0


# ---------------------------------------------------------------- steps that run Lean

def have_lake() -> bool:
    if shutil.which("lake"):
        return True
    print("FAIL   `lake` not found. Nothing was compiled, so nothing is verified. Install Lean with elan and run "
          "this inside the Lean project. Until then the result is NOT COMPILED.")
    return False


def run(cmd, timeout=None):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return out.returncode, out.stdout + out.stderr
    except FileNotFoundError as e:
        return 127, str(e)
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s: {' '.join(cmd)}"


def find_olean(src: Path):
    try:
        rel = src.resolve().relative_to(Path.cwd().resolve()).with_suffix(".olean")
    except ValueError:
        return None
    for k in range(len(rel.parts)):  # a lean_lib with srcDir drops the leading folders
        tail = Path(*rel.parts[k:])
        for base in (Path(".lake/build/lib/lean"), Path(".lake/build/lib")):
            if (base / tail).exists():
                return base / tail
    return None


def build(lock=None) -> int:
    if not have_lake():
        return 1
    rc, log = run(["lake", "build"])
    print(log[-6000:])
    bad = 0
    if rc != 0:
        bad += 1; print(f"FAIL   lake build exited with {rc}")
    if re.search(r"declaration uses ['`]sorry['`]", log):  # Lean writes 'sorry' or `sorry` by version
        bad += 1; print("FAIL   a declaration uses sorry")
    if re.search(r"(?m)^\s*error\b|: error:", log):
        bad += 1; print("FAIL   the build log contains errors")
    lock = lock or load_lock()
    files = sorted({rec["file"] for rec in lock["decls"].values()})
    for f in files:
        o = find_olean(Path(f))
        if not o:
            bad += 1
            print(f"FAIL   {f} was not compiled by `lake build` (no .olean). Import it from the library's root "
                  "file; a file Lake never compiled proves nothing")
        elif o.stat().st_mtime < Path(f).stat().st_mtime:
            bad += 1; print(f"FAIL   {f} changed after its last compile")
    for f in lean_files(["."]):
        if str(f) not in files and not find_olean(f):
            print(f"WARN   {f} is not compiled by `lake build`")
    print(f"build: {'ok' if not bad else str(bad) + ' failure(s)'}")
    return 1 if bad else 0


def module_name(src: Path):
    """Module name of a compiled source file, read off its .olean path; None if it was not compiled."""
    o = find_olean(src)
    if not o:
        return None
    for base in (Path(".lake/build/lib/lean"), Path(".lake/build/lib")):
        try:
            return ".".join(o.relative_to(base).with_suffix("").parts)
        except ValueError:
            continue
    return None


def axioms(file: str, names) -> int:
    """`#print axioms` on the compiled module (not on a fresh copy of the source), from a scratch file in the
    project root that only imports it."""
    if not have_lake():
        return 1
    mod = module_name(Path(file))
    if not mod:
        print(f"FAIL   {file} has no .olean, so there is nothing compiled to ask about (see the build step)")
        return 1
    tmp = Path(f"_lean_audit_axioms_{os.getpid()}.lean")
    tmp.write_text(f"import {mod}\n" + "\n".join(f"#print axioms {n}" for n in names) + "\n", encoding="utf-8")
    try:
        rc, text = run(["lake", "env", "lean", str(tmp)])
    finally:
        tmp.unlink(missing_ok=True)
    print(f"module {mod}")
    bad = 0
    for n in names:
        m = re.search(rf"'{re.escape(n)}' depends on axioms: \[([^\]]*)\]", text)
        if m:
            used = {s.strip() for s in m.group(1).split(",") if s.strip()}
            extra = used - STANDARD_AXIOMS
            bad += bool(extra)
            hint = ""
            if "sorryAx" in extra:
                hint = " (sorryAx: a sorry in this proof or in a lemma it uses)"
            elif extra & {"Lean.ofReduceBool", "Lean.ofReduceNat", "Lean.trustCompiler"} or any(
                    "_native" in x or "native_decide" in x for x in extra):
                hint = " (native evaluation: the compiler, not the kernel, decided a step)"
            print(f"{'FAIL' if extra else 'ok':6} {n}: {sorted(used)}"
                  + (f"  non-standard: {sorted(extra)}{hint}" if extra else ""))
        elif re.search(rf"'{re.escape(n)}' does not depend on any axioms", text):
            print(f"ok     {n}: no axioms")
        else:
            bad += 1
            print(f"FAIL   {n}: no #print axioms output. Lean said:\n{text[-1500:]}")
    if rc != 0:
        bad += 1
        print("FAIL   lean exited with errors")
    return 1 if bad else 0


def kernel_replay(modules):
    """('ok' | 'fail' | 'skipped', detail). Prefers `lake check` (Lean v4.35.0 and later), which rebuilds the
    project in a bubblewrap sandbox, replays it through the kernel and rejects non-standard axioms. Without
    bubblewrap it falls back to `leanchecker --fresh` on the compiled modules that hold frozen theorems."""
    note = ""
    rc, _ = run(["lake", "check", "--help"], timeout=120)
    if rc == 0:
        rc, log = run(["lake", "check"])
        if rc == 0:
            return "ok", "lake check:\n" + log[-3000:]
        if "bwrap" not in log:
            return "fail", "lake check:\n" + log[-3000:]
        note = ("lake check could not start its sandbox (bubblewrap is not installed; on Debian or Ubuntu: "
                "apt-get install bubblewrap). Fell back to leanchecker.\n")
    if not modules:
        return "skipped", note + "no compiled module holds a frozen theorem"
    for tool in ("leanchecker", "lean4checker"):
        rc, log = run(["lake", "env", tool, "--fresh", *modules])
        if rc == 127 or "No such file" in log[:300]:
            continue
        return ("ok" if rc == 0 else "fail"), note + f"{tool} --fresh {' '.join(modules)}:\n" + (log[-3000:] or "(no output)")
    return "skipped", note + "no `lake check` (needs Lean v4.35.0 or later) and no leanchecker / lean4checker found"


def version_info():
    info = {"lean-toolchain": Path("lean-toolchain").read_text().strip() if Path("lean-toolchain").exists() else "?"}
    if Path("lake-manifest.json").exists():
        for p in json.loads(Path("lake-manifest.json").read_text()).get("packages", []):
            if p.get("name", "").lower() == "mathlib":
                info["mathlib"] = f"{p.get('rev', '?')} {p.get('inputRev') or ''}".strip()
    return info


def verify(report) -> int:
    sections, results = [], {}

    def step(name, fn):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = fn()
        sections.append(f"## {name}\n{buf.getvalue().rstrip()}\n")
        results[name] = rc

    lock = load_lock()
    compiled = shutil.which("lake") is not None
    step("deps", deps)
    step("scan", lambda: scan(["."], quiet=True))
    step("statements", statements)
    step("build", lambda: build(lock))
    replay = "skipped"
    if compiled:
        by_file = {}
        for n, rec in lock["decls"].items():
            if rec.get("kind", "theorem") in STATEMENT_KINDS:
                by_file.setdefault(rec["file"], []).append(n)
        for f, names in sorted(by_file.items()):
            step(f"axioms {f}", lambda f=f, names=names: axioms(f, names))
        modules = sorted({m for m in (module_name(Path(f)) for f in by_file) if m})
        replay, detail = kernel_replay(modules)
        sections.append(f"## kernel replay\n{replay}: {detail}\n")
        if replay == "fail":
            results["kernel replay"] = 1
        if Path("comparator.json").exists():
            rc, log = run(["lake", "comparator"])
            sections.append(f"## comparator\n{log[-3000:]}\n")
            results["comparator"] = 0 if rc == 0 else 1

    ok = compiled and bool(lock["decls"]) and all(rc == 0 for rc in results.values())
    claims = sorted({rec["claim"] for rec in lock["decls"].values()})
    head = ["# lean_audit verify report",
            f"date: {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}",
            f"claims: {', '.join(claims) or '-'}",
            *[f"{k}: {v}" for k, v in version_info().items()],
            f"STATEMENTS.lock sha256: {sha(lock_path().read_text()) if lock_path().exists() else '-'}",
            "steps: " + ", ".join(f"{k}={'ok' if v == 0 else 'FAIL'}" for k, v in results.items())
            + ("" if "kernel replay" in results else f", kernel replay={replay}"), ""]
    tail = []
    if not compiled:
        tail.append("NOT COMPILED: lake is not installed here, so this is not formal evidence.")
    elif ok and replay == "skipped":
        tail.append("note: kernel replay did not run (see above); lake build and #print axioms did.")
    tail.append(f"lean_audit verify: {'PASS' if ok else 'FAIL'}")
    text = "\n".join(head + sections + tail) + "\n"
    print(text)
    if report:
        Path(report).parent.mkdir(parents=True, exist_ok=True)
        Path(report).write_text(text, encoding="utf-8")
    return 0 if ok else 1


# ---------------------------------------------------------------- freeze

def freeze(a) -> int:
    lock = load_lock()
    try:
        parts = decl_parts(Path(a.file), a.name)
    except Ambiguous as e:
        sys.exit(str(e))
    if not parts:
        sys.exit(f"{a.name} not found in {a.file}")
    kind, header, full, _, qname, token = parts
    if kind in STATEMENT_KINDS and re.match(r"(?:@\[[^\]]*\]\s*)?private\b", header):
        sys.exit("a private theorem cannot be checked from outside its file; make it public before freezing")
    if kind == "example":
        sys.exit("an example has no name; write it as a theorem so it can be frozen")
    rec = {"file": a.file, "claim": a.claim, "reviewed_by": a.reviewed_by, "kind": kind}
    if kind in STATEMENT_KINDS:
        probs = vacuity_problems(header, token)
        if probs:
            sys.exit("refusing to freeze a statement that may prove nothing:\n  " + "\n  ".join(probs))
        if a.witness:
            try:
                wfile, w = a.file, decl_parts(Path(a.file), a.witness)
                if not w:
                    hits = [q for q in lean_files(["."]) if decl_parts(q, a.witness)]
                    if not hits:
                        sys.exit(f"witness {a.witness} not found")
                    if len(hits) > 1:
                        sys.exit(f"witness {a.witness} is declared in several files; give the full name")
                    wfile, w = str(hits[0]), decl_parts(hits[0], a.witness)
            except Ambiguous as e:
                sys.exit(str(e))
            if w[0] not in STATEMENT_KINDS:
                sys.exit("the witness must be a theorem")
            wprobs = vacuity_problems(w[1], w[5])
            if wprobs:
                sys.exit("refusing the witness:\n  " + "\n  ".join(wprobs))
            lock["decls"][w[4]] = {"file": wfile, "claim": a.claim, "reviewed_by": a.reviewed_by,
                                   "kind": w[0], "role": "witness", "witness_of": qname,
                                   "text": w[1], "sha256": sha(w[1])}
            rec["witness"] = w[4]
        elif a.no_hypotheses:
            rec["no_hypotheses"] = True
        else:
            sys.exit("a theorem needs --witness NAME (a theorem showing that all its hypotheses can hold at "
                     "once) or --no-hypotheses (the reviewer attests it has no hypotheses that could contradict "
                     "each other)")
        rec["role"] = "statement"
    else:
        rec["role"] = "definition"
    text = frozen_text(kind, header, full)
    rec.update(text=text, sha256=sha(text))
    lock["decls"].pop(a.name, None) if a.name != qname else None
    lock["decls"][qname] = rec
    save_lock(lock)
    print(f"frozen {qname} ({kind}): {text[:120]}")
    return 0


CLOSING = re.compile(r"^:=\s*(by\s+)?(decide|norm_num|rfl|simp|omega|native_decide|ring_nf|norm_num\s*\[[^\]]*\]|"
                     r"simp\s*\[[^\]]*\]|Nat\.le_refl|le_refl\s*_?|by\s+exact\s+rfl|trivial)\s*$")


def stats(as_json=False) -> int:
    """Count theorems honestly: a closed arithmetic fact checked by decide/norm_num is bookkeeping, not a result."""
    decl = re.compile(rf"^[ \t]*{ATTRS}{MODS}(theorem|lemma)\s+([^\s:(\[{{]+)", re.M)
    lock = load_lock()
    frozen = {k for k, v in lock.get("decls", {}).items() if v.get("role") == "statement"}
    total, book, rows = 0, 0, []
    for f in lean_files(["."]):
        if f.name.startswith("lakefile"):
            continue
        text = strip_comments(f.read_text(encoding="utf-8", errors="replace"))
        for m in decl.finditer(text):
            end = decl_end(text, m.start())
            full = text[m.start():end]
            sig, _, proof = full.partition(":=")
            proof = ":= " + " ".join(proof.split())
            head = sig[m.end() - m.start():]
            binders = re.search(r"[(\[{⦃]|∀|∃|\bfun\b|λ", head.split(":", 1)[0] if ":" in head else "") or \
                re.search(r"∀|∃|\bfun\b|λ", head)
            closed_numeric = not binders and not re.search(r"[A-Za-z_][\w.']*\s*[A-Za-z_(]", head.split(":", 1)[-1]
                                                           .replace("Nat", "").replace("Int", ""))
            is_book = bool(CLOSING.match(proof.strip())) and (closed_numeric or not binders)
            total += 1
            book += is_book
            rows.append({"file": str(f), "name": m.group(2), "bookkeeping": is_book,
                         "frozen": m.group(2) in frozen or any(x.endswith("." + m.group(2)) for x in frozen)})
    n_frozen = sum(1 for r in rows if r["frozen"])
    out = {"theorems": total, "bookkeeping": book, "substantive": total - book, "frozen_statements": n_frozen}
    if as_json:
        print(json.dumps(out))
        return 0
    print(f"theorems and lemmas in the source: {total}")
    print(f"  arithmetic bookkeeping (no variables, closed by decide/norm_num/rfl/simp): {book}")
    print(f"  substantive: {total - book}")
    print(f"  frozen statements tied to ledger claims: {n_frozen}")
    print("Report as formalized results only the frozen statements that a `verify` run passed. Never quote the raw "
          "number of theorems, and never one that includes bookkeeping or files that were not compiled.")
    for r in rows:
        if r["bookkeeping"]:
            print(f"  bookkeeping: {r['name']} ({r['file']})")
    return 0


# ---------------------------------------------------------------- choosing the Lean version

LEAN_API = "https://api.github.com/repos/leanprover/lean4/releases/latest"
LEAN_PAGE = "https://github.com/leanprover/lean4/releases/latest"
LEAN_RAW = "https://raw.githubusercontent.com/leanprover/lean4/{tag}/README.md"
MATHLIB_RAW = "https://raw.githubusercontent.com/leanprover-community/mathlib4/{tag}/lean-toolchain"
STABLE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
UNSTABLE = re.compile(r"(rc\d*|nightly|-pre|beta|alpha|master|main)\b", re.I)


def _vt(tag):
    m = STABLE.match(tag or "")
    return tuple(map(int, m.groups())) if m else None


def _fetch(url, timeout=10):
    """(status, text, final url). Status 0 when the network cannot be reached."""
    import urllib.error
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "research-os-lean-audit",
                                               "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as ex:
        return ex.code, "", url
    except Exception:  # noqa: BLE001
        return 0, "", url


def latest_stable_lean():
    """The tag of the newest stable Lean release (GitHub marks rc builds as pre-releases), or None."""
    st_, body, _ = _fetch(LEAN_API)
    if st_ == 200:
        try:
            d = json.loads(body)
            if not d.get("prerelease") and _vt(d.get("tag_name")):
                return d["tag_name"]
        except ValueError:
            pass
    st_, _, final = _fetch(LEAN_PAGE)           # the page redirects to .../releases/tag/<latest stable>
    m = re.search(r"/releases/tag/(v[0-9][^/?#]*)$", final or "")
    if st_ == 200 and m and _vt(m.group(1)):
        return m.group(1)
    # last resort, from the raw files only: Mathlib's master builds against the next release candidate
    # (vX.Y.0-rcN) or the newest stable; the newest stable is the highest existing tag below that
    st_, body, _ = _fetch(MATHLIB_RAW.format(tag="master"))
    m = re.search(r"v(\d+)\.(\d+)\.(\d+)(-rc\d+)?", body if st_ == 200 else "")
    if not m:
        return None
    ma, mi, pa = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if m.group(4):                              # an rc of vX.Y.0: the stable releases are vX.(Y-1).*
        cands = [(ma, mi - 1, q) for q in range(9, -1, -1)]
    else:
        cands = [(ma, mi, q) for q in range(pa + 5, pa - 1, -1)]
    for v in cands:
        if lean_has("v%d.%d.%d" % v):
            return "v%d.%d.%d" % v
    return None


def mathlib_has(tag):
    st_, body, _ = _fetch(MATHLIB_RAW.format(tag=tag))
    return st_ == 200 and body.strip() == f"leanprover/lean4:{tag}"


def lean_has(tag):
    return _fetch(LEAN_RAW.format(tag=tag))[0] == 200


def choose_version(cache=True):
    """(newest stable Lean, newest stable Lean that Mathlib has a release for, note); (None, None, why) offline."""
    cf = Path(os.path.expanduser("~/.research-os/lean-latest.json"))
    if cache and cf.exists():
        try:
            c = json.loads(cf.read_text())
            if dt.datetime.now().timestamp() - c["t"] < 86400 and c.get("chosen"):
                return c["latest"], c["chosen"], (c.get("note") or "Mathlib has a release for it") + "; read within the last day"
        except (ValueError, KeyError):
            pass
    latest = latest_stable_lean()
    if not latest:
        return None, None, "the Lean release page could not be reached"
    chosen, note = None, ""
    if mathlib_has(latest):
        chosen = latest
    else:
        ma, mi, pa = _vt(latest)
        cands = [(ma, mi, q) for q in range(pa - 1, -1, -1)] + \
                [(ma, m2, q) for m2 in range(mi - 1, max(mi - 4, -1), -1) for q in range(4, -1, -1)]
        for v in cands:
            t = "v%d.%d.%d" % v
            if lean_has(t) and mathlib_has(t):
                chosen, note = t, f"Mathlib has no release for {latest} yet"
                break
    if chosen:
        try:
            cf.parent.mkdir(parents=True, exist_ok=True)
            cf.write_text(json.dumps({"t": dt.datetime.now().timestamp(), "latest": latest, "chosen": chosen,
                                      "note": note}))
        except OSError:
            pass
    return latest, chosen, note or "Mathlib has a release for it"


def toolchain(a):
    tcf = Path("lean-toolchain")
    cur = tcf.read_text().strip() if tcf.exists() else ""
    cur_tag = cur.split(":")[-1] if cur else ""
    problems = 0
    if cur and UNSTABLE.search(cur_tag):
        print(f"FLAG   lean-toolchain is {cur}: a release candidate or nightly. Use the newest stable release")
        problems += 1
    latest, chosen, note = (None, None, "--offline") if a.offline else choose_version()
    if not chosen:
        print(f"lean toolchain: the newest stable version could not be read ({note}). Do not write a version from "
              "memory: open https://github.com/leanprover/lean4/releases (the newest release not marked "
              "Pre-release) and https://github.com/leanprover-community/mathlib4/tags (a tag with the same name), "
              "or ask the human." + (f" Current: {cur}." if cur else ""))
        return 1 if problems else 3
    print(f"newest stable Lean: {latest}; use: {chosen} ({note})")
    print(f"lean-toolchain now: {cur or '(none)'}")
    if cur_tag and _vt(cur_tag) and _vt(cur_tag) < _vt(chosen) and not a.set:
        print(f"WARN   {cur_tag} is older than {chosen}: run `lean_audit.py toolchain --set` before the formal work "
              "goes on (upgrading later means redoing work)")
    if a.set:
        tcf.write_text(f"leanprover/lean4:{chosen}\n")
        for lf in (Path("lakefile.toml"), Path("lakefile.lean")):
            if not lf.exists():
                continue
            t = lf.read_text(encoding="utf-8")
            if lf.suffix == ".toml":
                t2 = re.sub(r'(\[\[require\]\][^\[]*?name\s*=\s*"mathlib"[^\[]*?rev\s*=\s*")[^"]*(")',
                            lambda m: m.group(1) + chosen + m.group(2), t, flags=re.S)
            else:
                t2 = re.sub(r'(require\s+(?:"[^"]*"\s*/\s*)?«?mathlib»?\s+from\s+git\s+"[^"]*"\s*@\s*")[^"]*(")',
                            lambda m: m.group(1) + chosen + m.group(2), t)
            if t2 != t:
                lf.write_text(t2, encoding="utf-8")
                print(f"set the Mathlib tag in {lf} to {chosen}")
            elif chosen not in t:
                print(f"WARN   could not find the Mathlib require in {lf}: set its tag to \"{chosen}\" by hand")
        print(f"wrote lean-toolchain: leanprover/lean4:{chosen}. Then `lake update mathlib`, `lake exe cache get`, "
              "`lake build`, and record the change in plan/decisions.md")
        return 0
    return 1 if problems else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan"); s.add_argument("paths", nargs="*")
    sub.add_parser("deps")
    f = sub.add_parser("freeze"); f.add_argument("file"); f.add_argument("name")
    f.add_argument("--claim", required=True); f.add_argument("--reviewed-by", required=True)
    g = f.add_mutually_exclusive_group()
    g.add_argument("--witness", help="a theorem showing that all hypotheses can hold at once")
    g.add_argument("--no-hypotheses", action="store_true",
                   help="the reviewer attests there are no hypotheses that could contradict each other")
    ff = sub.add_parser("freeze-file"); ff.add_argument("file")
    ff.add_argument("--claim", required=True); ff.add_argument("--reviewed-by", required=True)
    ff.add_argument("--reason", required=True)
    sub.add_parser("statements")
    sub.add_parser("build")
    x = sub.add_parser("axioms"); x.add_argument("file"); x.add_argument("names", nargs="+")
    v = sub.add_parser("verify"); v.add_argument("--report")
    sx = sub.add_parser("stats"); sx.add_argument("--json", action="store_true")
    tc = sub.add_parser("toolchain"); tc.add_argument("--set", action="store_true")
    tc.add_argument("--offline", action="store_true", help="do not read the release pages (only check what is set)")
    a = ap.parse_args(argv)

    if a.cmd == "scan":
        return scan(a.paths)
    if a.cmd == "deps":
        return deps()
    if a.cmd == "freeze":
        return freeze(a)
    if a.cmd == "freeze-file":
        p = Path(a.file)
        if not p.exists():
            sys.exit(f"{a.file} not found")
        lock = load_lock()
        lock["files"][a.file] = {"claim": a.claim, "reviewed_by": a.reviewed_by, "reason": a.reason,
                                 "sha256": sha(p.read_text(encoding="utf-8"))}
        save_lock(lock)
        print(f"frozen file {a.file} (reviewed by {a.reviewed_by})")
        return 0
    if a.cmd == "statements":
        return statements()
    if a.cmd == "build":
        return build()
    if a.cmd == "axioms":
        return axioms(a.file, a.names)
    if a.cmd == "verify":
        return verify(a.report)
    if a.cmd == "stats":
        return stats(a.json)
    if a.cmd == "toolchain":
        return toolchain(a)


if __name__ == "__main__":
    sys.exit(main() or 0)
