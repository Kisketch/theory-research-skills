#!/usr/bin/env python3
"""Claim ledger and the write gate for results/.

    ledger.py add C007 --type lemma --statement "..." --author agent-A [--depends C003,C004]
              [--assumes C009]             # used as a hypothesis: the result is stamped CONDITIONAL on it
              [--generalizes C003,C004]    # this claim contains those as special cases
              [--instance-of C020]         # this claim is a special case of C020
    ledger.py add C009 --type literature --statement "..." --author agent-A \
              --source "Author Year, journal vol:pages, Theorem 2" --ref-id doi:10.xxxx/yyyy \
              --standing formalized|peer-reviewed|checked|preprint|announced|dubious [--ref-key bibkey] \
              [--formal-ref URL] [--checked-by "who re-checked it, where"] \
              [--spot "5/2*n**2 - 3*n @ n=3 == 19"]   # a value the source itself states; checked now and at promote
    ledger.py size C007 --size minor|moderate|significant|major --by red-team-x --why "compared with ..."
    ledger.py lock C007 [--why "..."]        # fix the statement before the proof starts (the first evidence,
                                             # or a goal criterion naming the claim, locks it too)
    ledger.py unlock C007 --review redteam/RT###-C007-unlock.md --why "..."   # red team: about, kind: unlock,
                                             # verdict: allow, change: weaker|stronger|equivalent|correction
    ledger.py restate C007 --statement "..." --why "..."     # old evidence no longer counts; a locked
                                             # claim needs an unlock first, and the new statement is locked
    ledger.py evidence C007 --kind independent-review --by agent-B --level V2 \
              --artifact evidence/C007/review.md [--note "..."] [--open-critical 0 --open-major 0]
              [--reviewed evidence/C007/proof.md]   # what a review read; default: the files the self-check names
    ledger.py dispute C007 --report blueteam/BT012-C007.md --issue I3 --severity critical|major \
              --author-says "..." --reviewer-says "..." [--check "the computation that would settle it"]
                                  # the re-review kept an issue the author rebutted: no further fix round;
                                  # it waits for the check or the human (state.py lists it)
    ledger.py settle C007 --issue I3 --decision author|reviewer --by human:NAME|check:FILE --why "..."
    ledger.py settle C007 --decision review-again --by human:NAME --why "..."   # one more blue-team round
    ledger.py promote C007        # runs the gate; on success writes results/C007.md
    ledger.py demote C007 --reason "..."      # retract; dependents are suspended
    ledger.py refute C007 --by-claim C012     # a verified counterexample kills it
    ledger.py reopen C007 --why "..."         # after a retraction; all earlier evidence is void
    ledger.py belief C007 --p 0.7 --why "..." [--by agent-A]   # credence that it is true; never counted by the gate
    ledger.py calibration                     # how good were the credences of claims that have been settled?
    ledger.py changes C007        # what changed in the proof since it was last reviewed: the lines a re-review reads
    ledger.py show C007 | status | check
    ledger.py count [--status verified] [--type lemma]   # one number, for `% count:` markers in the paper

A review records the hash of every proof file it read, so a proof changed afterwards no longer counts as
reviewed. After a fix, one blue-team re-review of the changed lines brings the claim's earlier self-check and
independent review up to the new text (they are not repeated), as long as the fix changed at most
[review] recheck_max_change of the file. An independent review with open issues counts once a later blue-team
report has none open.

Source of truth: ledger/claims.jsonl (hash-chained, append-only). results/ is
written only by `promote` and `demote`; `check` reports any file there that the
ledger did not write. Rules live in policy.toml at the project root.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _store as st  # noqa: E402

LEVELS = ["V0", "V1", "V2", "V3", "V4", "V5"]
STANDINGS = ("formalized", "peer-reviewed", "checked", "preprint", "announced", "dubious")  # grades A-E: references/sources.md
SIZES = ("minor", "moderate", "significant", "major")
KIND_LEVEL = {"reference-check": "L", "self-check": "V1", "exact-check": "V2", "independent-method": "V2",
              "independent-implementation": "V2", "independent-review": "V2", "coverage-map": "V2",
              "counterexample-search": "V3", "blue-team": "V3", "certificate": "V4", "formal": "V4",
              "source-read": "L", "external": "V5"}


def die(msg):
    sys.exit(f"ledger: {msg}")


def lpath(root):
    return root / "ledger" / "claims.jsonl"


def shash(text: str) -> str:
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest()


# Signs that a new statement asks for less than the old one. Only a reminder for the red team, which decides.
WEAKER_SIGNS = [(r"\b(if|assume|assuming|provided|suppose|whenever|unless)\b", "a new hypothesis"),
                (r"\b(sufficiently large|large enough|for all but|except|generic(ally)?|almost (all|every)|"
                 r"up to|asymptotic(ally)?|eventually|at least one|some)\b", "a weaker quantifier or an exception"),
                (r"\b(over|in) (characteristic|char\.?) ?0\b|\bover (R|C|Q)\b|\breal\b|\bcomplex\b", "a narrower field"),
                (r"\bconditional(ly)?\b|\bmodulo\b|\bassuming\b", "a condition")]


def weaker_signs(old: str, new: str):
    out = []
    for rx, what in WEAKER_SIGNS:
        if len(re.findall(rx, new, re.I)) > len(re.findall(rx, old, re.I)):
            out.append(what)
    nums_old, nums_new = re.findall(r"\d+", old), re.findall(r"\d+", new)
    if nums_old != nums_new:
        out.append(f"numbers changed ({' '.join(nums_old[:6])} -> {' '.join(nums_new[:6])})")
    return out


def goal_claim_ids(root: Path):
    ids = set()
    for e in st.read(root / "log" / "events.jsonl"):
        if e.get("kind") == "goal_set":
            for c in e.get("criteria", []):
                for a in c.get("alts", []):
                    if a.get("kind") == "claim":
                        ids.add(a["spec"].partition("=")[0])
    return ids


def unlock_review(root: Path, path: str, cid: str):
    """(ok, change, message): a red-team unlock review in the project that allows this claim's change."""
    p = (root / path).resolve()
    if not p.is_file():
        return False, "", f"review not found: {path}"
    if "redteam" not in p.parts:
        return False, "", "the unlock review must be a red-team file in redteam/"
    txt = p.read_text(encoding="utf-8", errors="replace")
    fields = dict((m.group(1).lower(), m.group(2).strip()) for m in
                  re.finditer(r"(?mi)^(about|kind|verdict|change|by):\s*(.+)$", txt))
    if fields.get("about", "").split()[0:1] != [cid] or fields.get("kind", "").lower() != "unlock":
        return False, "", f"the review must say `about: {cid}` and `kind: unlock`"
    if fields.get("verdict", "").lower() != "allow":
        return False, "", f"the red team did not allow the change (verdict: {fields.get('verdict', 'missing')})"
    change = fields.get("change", "").lower().split()[0] if fields.get("change") else ""
    if change not in ("weaker", "stronger", "equivalent", "correction"):
        return False, "", "the review must classify the change: `change: weaker|stronger|equivalent|correction`"
    if not re.search(r"(?mi)^by:\s*red-team", txt):
        return False, "", "the review must be signed `by: red-team-<session>`"
    return True, change, ""


def spot_value(spec: str):
    """Evaluate 'EXPR @ n=3, m=2 == VALUE' exactly. Returns (ok, got, want, message)."""
    import ast
    from fractions import Fraction
    if "==" not in spec:
        return False, None, None, "a spot check looks like 'EXPR @ n=3 == VALUE'"
    left, want_s = spec.rsplit("==", 1)
    expr, _, env_s = left.partition("@")
    env = {}
    for part in [x for x in env_s.replace(";", ",").split(",") if x.strip()]:
        k, _, v = part.partition("=")
        env[k.strip()] = Fraction(v.strip())

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return Fraction(str(node.value))
        if isinstance(node, ast.Name) and node.id in env:
            return env[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            v = ev(node.operand)
            return -v if isinstance(node.op, ast.USub) else v
        if isinstance(node, ast.BinOp):
            a, b = ev(node.left), ev(node.right)
            ops = {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b,
                   ast.Div: lambda: a / b, ast.Pow: lambda: a ** int(b) if b.denominator == 1 else None}
            f = ops.get(type(node.op))
            if f is None or f() is None:
                raise ValueError("only + - * / and integer powers are allowed")
            return f()
        raise ValueError(f"cannot evaluate {ast.dump(node)[:40]}")
    try:
        got = ev(ast.parse(expr.strip().replace("^", "**"), mode="eval"))
        want = ev(ast.parse(want_s.strip().replace("^", "**"), mode="eval"))
    except Exception as e:  # noqa: BLE001
        return False, None, None, f"cannot evaluate {spec!r}: {e}"
    fmt = lambda x: str(x) if x.denominator == 1 else f"{float(x):g}"
    ok = got == want
    return ok, fmt(got), fmt(want), ("" if ok else
        f"the formula as recorded gives {fmt(got)} at {env_s.strip() or 'these values'}, but the source states "
        f"{fmt(want)}. The formula was probably copied wrongly: read it again in the source")


def formal_report_ok(path: Path, cid: str) -> bool:
    """Does PATH look like a passing `lean_audit.py verify` report covering claim CID?"""
    if not path.is_file():
        return False
    lines = path.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    claims_line = next((ln for ln in lines if ln.startswith("claims:")), "")
    return (bool(lines) and lines[0].startswith("# lean_audit verify report")
            and lines[-1].strip() == "lean_audit verify: PASS"
            and cid in [c.strip() for c in claims_line[len("claims:"):].split(",")])


REVIEW_DEFAULTS = {"merge_types": ["lemma", "computation"], "max_fix_rounds": 1, "recheck_max_change": 0.5}
REVIEW_KINDS = ("blue-team", "independent-review")
# evidence that rests on reading the argument: a re-review of the changed lines keeps it valid after a fix
READ_KINDS = ("self-check",) + REVIEW_KINDS
SETTLE = ("author", "reviewer", "review-again")


def policy(root):
    p = root / "policy.toml"
    if not p.exists():
        die("policy.toml missing at project root")
    return tomllib.loads(p.read_text(encoding="utf-8"))


def claims(root):
    C = {}
    for e in st.read(lpath(root)):
        k, cid = e["kind"], e.get("id")
        if k == "claim_add":
            C[cid] = {"id": cid, "type": e["type"], "statement": e["statement"], "shash": e["shash"],
                      "author": e["author"], "depends": e["depends"], "status": "open",
                      "evidence": [], "history": [e], "beliefs": [], "assumes": e.get("assumes", []),
                      "generalizes": e.get("generalizes", []), "instance_of": e.get("instance_of"),
                      "source": e.get("source"), "standing": e.get("standing"), "ref_id": e.get("ref_id"),
                      "ref_key": e.get("ref_key"), "spots": e.get("spots", []), "size": None,
                      "locked": None, "unlock": None, "changes": [], "disputes": [], "review_again": 0}
        elif cid in C:
            c = C[cid]
            c["history"].append(e)
            if k == "restate":
                if c["locked"] and c["unlock"]:
                    c["changes"].append({"from": c["locked"]["statement"], "to": e["statement"],
                                         "change": c["unlock"]["change"], "review": c["unlock"]["review"]})
                    c["locked"] = {"shash": e["shash"], "statement": e["statement"], "seq": e["seq"]}
                    c["unlock"] = None
                c.update(statement=e["statement"], shash=e["shash"])
                if c["status"] == "verified":
                    c["status"] = "suspended"
            elif k == "lock":
                if not c["locked"] or c["unlock"]:      # a lock while an unlock is open closes it unchanged
                    c["locked"] = {"shash": e["shash"], "statement": e["statement"], "seq": e["seq"]}
                    c["unlock"] = None
            elif k == "unlock":
                c["unlock"] = e
            elif k == "evidence":
                c["evidence"].append(e)
                if not c["locked"]:          # the first evidence means the proof has started
                    c["locked"] = {"shash": e["shash"], "statement": c["statement"], "seq": e["seq"]}
            elif k == "dispute":
                c["disputes"].append({**e, "settled": None})
            elif k == "settle":
                if e.get("decision") in ("review-again", "reviewer"):
                    c["review_again"] += 1          # one more round: to try again, or to check the fix
                    c["review_again_at"] = e["seq"]
                for d in c["disputes"]:
                    if d["settled"] is None and (e.get("issue") in (None, "", d["issue"])) \
                            and e.get("decision") != "review-again":
                        d["settled"] = e
            elif k == "belief":
                c["beliefs"].append(e)
            elif k == "size":
                c["size"] = e
            elif k == "standing":
                c["standing"] = e["standing"]
            elif k == "promote":
                c["status"] = "verified"; c["promoted"] = e
            elif k == "reopen":
                c["status"] = "open"; c["reopened_at"] = e["seq"]
            elif k in ("demote", "refute"):
                c["status"] = "retracted" if k == "demote" else "refuted"
            elif k == "suspend":
                c["status"] = "suspended"
    return C


def current_evidence(c):
    """Evidence on the present statement, since the last reopen (its files may have changed)."""
    return [e for e in c["evidence"] if e["shash"] == c["shash"] and e["seq"] >= c.get("reopened_at", 0)]


def seen_files(e):
    """[{path, sha256}] an evidence record rests on: its artifacts, and for a review the files it read."""
    return [*e["artifacts"], *(e.get("reviewed") or [])]


def still_seen(c, path, old, now):
    """Is the text NOW covered by a check of the text OLD? Yes if equal, or if later blue-team reports read the
    file after each change in between (their `carries` say from which text to which)."""
    reach, todo = {old}, [old]
    while todo:
        h = todo.pop()
        if h == now:
            return True
        for e in current_evidence(c):
            for x in e.get("carries") or []:
                if x["path"] == path and x["from"] == h and x["to"] not in reach:
                    reach.add(x["to"])
                    todo.append(x["to"])
    return False


def live_evidence(root, c):
    """Evidence that still counts: same statement, files unchanged or their changes re-reviewed."""
    good, stale = [], []
    for e in c["evidence"]:
        why = None
        if e["shash"] != c["shash"]:
            why = "statement changed after this evidence"
        elif e["seq"] < c.get("reopened_at", 0):
            why = "recorded before the claim was withdrawn and reopened"
        else:
            for f in seen_files(e):
                p = root / f["path"]
                if not p.exists():
                    why = f"artifact {f['path']} is gone"
                elif f["sha256"]:
                    now = st.sha256_file(p)
                    if now != f["sha256"] and not (e["ev_kind"] in READ_KINDS
                                                   and still_seen(c, f["path"], f["sha256"], now)):
                        why = f"artifact {f['path']} changed after this evidence"
        (stale if why else good).append((e, why))
    return [e for e, _ in good], stale


def proof_files(root, c):
    """The files that hold the claim's argument: what its self-checks name and what earlier reviews read."""
    out = []
    for e in current_evidence(c):
        if e["ev_kind"] == "self-check":
            out += [a["path"] for a in e["artifacts"]]
        elif e["ev_kind"] in REVIEW_KINDS:
            out += [a["path"] for a in e.get("reviewed") or []] + [a["path"] for a in e["artifacts"][1:]]
    if not out:
        out = [p.relative_to(root).as_posix() for p in sorted((root / "evidence" / c["id"]).glob("proof*"))]
    return [x for x in dict.fromkeys(out) if (root / x).is_file()]


def change_share(root, sha, path):
    """Share of the words of PATH that differ from its earlier text SHA (0..1), or None if that text is not in
    the backup store (keep.py)."""
    try:
        import difflib
        import keep
        old_f = keep._obj(keep.store_dir(root), sha)
        if not old_f.is_file():
            return None
        old = old_f.read_text(encoding="utf-8", errors="replace").split()
        new = (root / path).read_text(encoding="utf-8", errors="replace").split()
        same = sum(b.size for b in difflib.SequenceMatcher(None, old, new, autojunk=False).get_matching_blocks()) \
            if len(old) * len(new) < 4_000_000 else len(set(old) & set(new)) / max(1, len(set(old) | set(new))) * max(len(old), len(new))
        return 1 - same / max(1, len(old), len(new))
    except Exception:  # noqa: BLE001
        return None


def changes(root, c):
    """Unified diff of each proof file from the text its last review read to the present one."""
    import difflib
    last = {}
    for e in current_evidence(c):
        if e["ev_kind"] in REVIEW_KINDS:
            last.update({f["path"]: (f["sha256"], e["artifacts"][0]["path"] if e["artifacts"] else f"#{e['seq']}")
                         for f in e.get("reviewed") or []})
    if not last:
        return [f"{c['id']}: no review of the present statement has recorded which files it read"]
    out = []
    for path, (sha, rep) in last.items():
        p = root / path
        if not p.is_file():
            out.append(f"{path}: gone since {rep}")
        elif st.sha256_file(p) == sha:
            out.append(f"{path}: unchanged since {rep}")
        else:
            try:
                import keep
                old = keep._obj(keep.store_dir(root), sha).read_text(encoding="utf-8", errors="replace")
            except (OSError, ImportError):
                out.append(f"{path}: changed since {rep}, but that text is not in the backup store; try `git diff`")
                continue
            out += [x.rstrip("\n") for x in difflib.unified_diff(
                old.splitlines(True), p.read_text(encoding="utf-8", errors="replace").splitlines(True),
                f"{path} (read by {rep})", f"{path} (now)", n=2)]
    return out


def carries(root, c, reviewed, limit):
    """For a new blue-team report: from which earlier texts of the files it read to the present one it carries
    the claim's other checks, and notes on the changes that are too large for that."""
    out, notes = [], []
    for f in reviewed:
        olds = {x["sha256"] for e in current_evidence(c) if e["ev_kind"] in READ_KINDS for x in seen_files(e)
                if x["path"] == f["path"] and x["sha256"] and x["sha256"] != f["sha256"]}
        for h in sorted(olds):
            share = change_share(root, h, f["path"])
            if share is not None and share > limit:
                notes.append(f"{f['path']}: {share:.0%} of it changed since an earlier check of this claim (more than "
                             f"recheck_max_change = {limit:.0%}), so that check is not carried over: record the "
                             "self-check again and have the new text reviewed in full")
            else:
                out.append({"path": f["path"], "from": h, "to": f["sha256"]})
    return out, notes


def store_texts(root, paths):
    """Keep the text a review read in the backup store, so that a later fix can be measured against it."""
    try:
        import keep
        keep.backup_paths(root, paths, "reviewed")
    except Exception:  # noqa: BLE001  the ledger never fails because the store did
        pass


def counted(pol, c, ev):
    """From live evidence, keep what the gate counts; say why the rest is ignored."""
    reasons = []
    indep = set(pol.get("independence", {}).get("kinds", []))
    usable = []
    for e in ev:
        if e["ev_kind"] in indep and e["by"] == c["author"]:
            reasons.append(f"ignored evidence #{e['seq']} ({e['ev_kind']}): by the author '{c['author']}', not independent")
            continue
        usable.append(e)
    bts = [e for e in usable if e["ev_kind"] == "blue-team"]
    for e in bts[:-1]:
        reasons.append(f"ignored evidence #{e['seq']} (blue-team): superseded by the later report #{bts[-1]['seq']}")
    if bts:
        last = bts[-1]
        usable = [e for e in usable if e["ev_kind"] != "blue-team"]
        oc, om = last.get("open_critical", 1), last.get("open_major", 1)
        arts = {a["path"] for a in last.get("artifacts") or []}
        for d in c.get("disputes", []):
            s_ = d.get("settled")
            if s_ and s_.get("decision") == "author" and d.get("report") in arts:
                if d.get("severity") == "critical":
                    oc = max(0, (oc or 0) - 1)
                else:
                    om = max(0, (om or 0) - 1)
                reasons.append(f"note: issue {d['issue']} of {d['report']} settled for the author by {s_['by']}")
        if oc or om:
            reasons.append(f"latest blue-team report #{last['seq']} still has open issues "
                           f"(critical {oc}, major {om})")
        else:
            usable.append(last)
    for e in [x for x in usable if x["ev_kind"] == "independent-review"
              and (x.get("open_critical") or x.get("open_major"))]:
        if not any(b["seq"] > e["seq"] and b in usable for b in bts):
            usable.remove(e)
            reasons.append(f"independent review #{e['seq']} left open issues (critical {e.get('open_critical')}, major "
                           f"{e.get('open_major')}): fix them, then one blue-team re-review (the `recheck` subagent)")
    return usable, reasons


def gate(root, C, cid):
    """Return (ok, reasons, level). Never writes."""
    pol = policy(root)
    c = C[cid]
    rule = pol.get("types", {}).get(c["type"])
    if rule is None:
        return False, [f"type '{c['type']}' has no rule in policy.toml"], "V0"
    reasons = []
    if c["status"] in ("retracted", "refuted"):
        reasons.append(f"claim is {c['status']}")
    ev, stale = live_evidence(root, c)
    for e, why in stale:
        reasons.append(f"ignored evidence #{e['seq']} ({e['ev_kind']}): {why}")
    usable, notes = counted(pol, c, ev)
    reasons += notes
    have = {e["ev_kind"] for e in usable}
    for req in rule.get("require", []):
        opts = req.split("|")
        if not have.intersection(opts):
            reasons.append(f"missing evidence: {' or '.join(opts)}")
    if rule.get("min_level") == "L":
        level = "L" if "source-read" in have else "V0"
    else:
        lv = [KIND_LEVEL[k] for k in have if KIND_LEVEL.get(k, "V0") in LEVELS]
        level = max(lv, key=LEVELS.index) if lv else "V0"
        if LEVELS.index(level) < LEVELS.index(rule["min_level"]):
            reasons.append(f"level {level} < required {rule['min_level']}")
    if c["type"] == "literature":
        accept = pol.get("literature", {}).get("accept_standing", ["peer-reviewed", "formalized"])
        if c.get("standing") not in accept:
            reasons.append(f"standing '{c.get('standing')}' is not accepted as established "
                           f"(policy.toml [literature] accept_standing = {accept}). A result that is only announced "
                           "or in a preprint may be used only as an assumption: --assumes, and the paper must say so")
        for sp in c.get("spots", []):
            ok_, _, _, msg = spot_value(sp)
            if not ok_:
                reasons.append(f"spot check {sp!r} fails: {msg}")
    for d in c["depends"]:
        if d not in C:
            reasons.append(f"depends on unknown claim {d}")
        elif C[d]["status"] != "verified":
            hint = (" (a literature result that is not established can be used with --assumes instead, and the "
                    "result is then stamped CONDITIONAL)" if C[d]["type"] == "literature" else "")
            reasons.append(f"depends on {d}, which is {C[d]['status']}, not verified{hint}")
    for d in c.get("assumes", []):
        if d not in C:
            reasons.append(f"assumes unknown claim {d}")
        elif C[d]["status"] in ("refuted", "retracted"):
            reasons.append(f"assumes {d}, which is {C[d]['status']}")
        elif C[d].get("standing") == "dubious":
            reasons.append(f"assumes {d}, a dubious source: a lead at most, never an assumption (references/sources.md §3)")
    if pol.get("review", {}).get("lock_statements", True) and c.get("locked") and c["locked"]["shash"] != c["shash"]:
        reasons.append("the statement differs from the locked statement and no reviewed unlock explains it")
    if c.get("unlock"):
        reasons.append(f"an unlock ({c['unlock']['review']}) is open: restate the claim, or lock it again "
                       f"(`ledger.py lock {cid}`), before promoting")
    hard = [r for r in reasons if not r.startswith(("ignored evidence", "note:"))]
    try:
        import survey
        nv = survey.novelty_reasons(root, c)
        reasons += nv
        hard += nv
    except ImportError:
        pass
    try:
        import plant
        hard_s, notes_s = plant.gate_reasons(root, c)
        reasons += hard_s + notes_s
        hard += hard_s
    except ImportError:
        pass
    return (not hard), reasons, level


def bt_reports(c):
    """Blue-team reports recorded for the current statement since the last reopen."""
    return [e for e in current_evidence(c) if e.get("ev_kind") == "blue-team"]


def fix_loop(c):
    """The reports of the present fix loop: blue-team reports since the last one that left nothing open."""
    run = {}
    for e in bt_reports(c):
        if e.get("open_critical") or e.get("open_major"):
            run[tuple(a["path"] for a in e["artifacts"])] = e
        else:
            run = {}
    return run


def open_disputes(root, C):
    """One line per dispute that waits for its check or the human."""
    out = []
    for c in C.values():
        for d in c.get("disputes", []):
            if d.get("settled") is None:
                chk = f"; settle it by: {d['check']}" if d.get("check") else "; the human decides"
                out.append(f"{c['id']} {d['issue']} ({d['severity']}, {d['report']}): author: {d['author_says']} | "
                           f"reviewer: {d['reviewer_says']}{chk}")
    return out


def weakened(c):
    """The changes after the lock that the red team classed as weaker."""
    return [x for x in c.get("changes", []) if x["change"] == "weaker"]


def write_result(root, c, level, note, banner=None):
    res = root / "results"
    res.mkdir(exist_ok=True)
    pol = policy(root)
    prefer = pol["types"].get(c["type"], {}).get("prefer")
    ev, _ = counted(pol, c, live_evidence(root, c)[0])
    kinds = {e["ev_kind"] for e in ev}
    stamp = []
    if c["type"] == "numerical":
        stamp.append("SUPPORTED (numerical evidence, not a proof)")
    if c.get("assumes"):
        stamp.append("CONDITIONAL on " + ", ".join(c["assumes"]))
    try:
        import survey
        stamp += [x for x in [survey.known_stamp(root, c)] if x]
    except ImportError:
        pass
    for x in weakened(c):
        stamp.append(f"WEAKENED after the statement was locked ({x['review']})")
    if prefer and prefer not in kinds:
        stamp.append(f"NOT {prefer.upper()}ISED" if prefer == "formal" else f"no {prefer} evidence")
    L = [f"# {c['id']} ({c['type']})", ""]
    if banner:
        L += [f"> **{banner}**", ""]
    L += [f"**Status:** {c['status']} · level {level}" + (f" · {' · '.join(stamp)}" if stamp else ""), "",
          "## Statement", "", c["statement"], "", f"Statement hash: `{c['shash'][:16]}`", ""]
    if c.get("changes"):
        L += ["## Statement history (after it was locked)", ""]
        for x in c["changes"]:
            L.append(f"- {x['change']} ({x['review']}): from \"{x['from']}\"")
        L.append("")
    if c["depends"]:
        L += ["## Depends on", ""] + [f"- [{d}]({d}.md)" for d in c["depends"]] + [""]
    L += ["## Evidence that counted", ""]
    for e in ev:
        arts = ", ".join(f"`{a['path']}`" for a in e["artifacts"]) or "no artifact"
        L.append(f"- {e['ev_kind']} ({KIND_LEVEL.get(e['ev_kind'])}) by {e['by']}, {e['ts']}: {e['note']} [{arts}]")
    if note:
        L += ["", f"Note: {note}"]
    L += ["", "Written by `ledger.py`. Do not edit by hand.", ""]
    text = "\n".join(L)
    (res / f"{c['id']}.md").write_text(text, encoding="utf-8")
    h = hashlib.sha256(text.encode()).hexdigest()
    st.append(lpath(root), {"kind": "result_written", "id": c["id"], "sha256": h})
    return h


def write_index(root, C):
    L = ["# Results index", "", "Generated by `ledger.py`. Only claims that passed the gate appear as verified.", "",
         "| Claim | Type | Status | Statement |", "|---|---|---|---|"]
    for c in C.values():
        if (root / "results" / f"{c['id']}.md").exists():
            s = c["statement"].replace("|", "\\|").replace("\n", " ")
            L.append(f"| [{c['id']}]({c['id']}.md) | {c['type']} | {c['status']} | {s[:110]} |")
    (root / "results").mkdir(exist_ok=True)
    text = "\n".join(L) + "\n"
    (root / "results" / "INDEX.md").write_text(text, encoding="utf-8")
    st.append(lpath(root), {"kind": "result_written", "id": "INDEX",
                            "sha256": hashlib.sha256(text.encode()).hexdigest()})


def cascade(root, C, cid, reason):
    for d in [x for x in C.values() if cid in x["depends"] and x["status"] == "verified"]:
        st.append(lpath(root), {"kind": "suspend", "id": d["id"], "reason": f"{cid}: {reason}"})
        d["status"] = "suspended"
        write_result(root, d, "-", "", banner=f"SUSPENDED: depends on {cid}, which was withdrawn ({reason}). "
                     "Re-verify before use.")
        print(f"suspended {d['id']}")
        cascade(root, C, d["id"], reason)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("id"); a.add_argument("--type", required=True)
    a.add_argument("--statement", required=True); a.add_argument("--author", required=True)
    a.add_argument("--depends", default="")
    a.add_argument("--assumes", default="", help="claims used as hypotheses; the result is stamped CONDITIONAL")
    a.add_argument("--generalizes", default="", help="claims that are special cases of this one")
    a.add_argument("--instance-of", help="the general claim this one is a special case of")
    a.add_argument("--source", help="literature: author, year, venue, theorem number")
    a.add_argument("--standing", choices=STANDINGS, help="literature: how established the result is")
    a.add_argument("--ref-id", help="literature: doi:..., arXiv:..., isbn:... or a publisher URL")
    a.add_argument("--ref-key", help="literature: the bibliography key the paper cites it with")
    a.add_argument("--spot", action="append", default=[], help="'EXPR @ n=3 == VALUE', a value the source states")
    a.add_argument("--formal-ref", help="literature, formalized: where the formal proof files are")
    a.add_argument("--checked-by", help="literature, checked: who re-checked it independently, where")
    z = sub.add_parser("size"); z.add_argument("id"); z.add_argument("--size", choices=SIZES, required=True)
    z.add_argument("--by", required=True); z.add_argument("--why", required=True)
    sd = sub.add_parser("standing"); sd.add_argument("id"); sd.add_argument("--standing", choices=STANDINGS, required=True)
    sd.add_argument("--why", required=True)
    lk = sub.add_parser("lock"); lk.add_argument("id"); lk.add_argument("--why", default="")
    ul = sub.add_parser("unlock"); ul.add_argument("id"); ul.add_argument("--review", required=True)
    ul.add_argument("--why", required=True)
    r = sub.add_parser("restate"); r.add_argument("id"); r.add_argument("--statement", required=True)
    r.add_argument("--why", required=True)
    e = sub.add_parser("evidence"); e.add_argument("id"); e.add_argument("--kind", required=True)
    e.add_argument("--by", required=True); e.add_argument("--note", default="")
    e.add_argument("--artifact", action="append"); e.add_argument("--open-critical", type=int)
    e.add_argument("--open-major", type=int)
    e.add_argument("--reviewed", action="append", help="a file the review read (default: the files the self-check names)")
    e.add_argument("--also", choices=["independent-review"],
                   help="the blue-team report also read every line; counts as independent-review for the claim types in [review] merge_types")
    dp = sub.add_parser("dispute"); dp.add_argument("id"); dp.add_argument("--report", required=True)
    dp.add_argument("--issue", required=True); dp.add_argument("--severity", choices=["critical", "major"], required=True)
    dp.add_argument("--author-says", required=True); dp.add_argument("--reviewer-says", required=True)
    dp.add_argument("--check", default="", help="a computation or small case whose result decides it")
    sl = sub.add_parser("settle"); sl.add_argument("id"); sl.add_argument("--issue", default="")
    sl.add_argument("--decision", choices=SETTLE, required=True); sl.add_argument("--by", required=True)
    sl.add_argument("--why", required=True)
    p = sub.add_parser("promote"); p.add_argument("id"); p.add_argument("--note", default="")
    d = sub.add_parser("demote"); d.add_argument("id"); d.add_argument("--reason", required=True)
    f = sub.add_parser("refute"); f.add_argument("id"); f.add_argument("--by-claim", required=True)
    ro = sub.add_parser("reopen"); ro.add_argument("id"); ro.add_argument("--why", required=True)
    b = sub.add_parser("belief"); b.add_argument("id"); b.add_argument("--p", type=float, required=True)
    b.add_argument("--why", required=True); b.add_argument("--by", default="")
    s = sub.add_parser("show"); s.add_argument("id")
    ch = sub.add_parser("changes"); ch.add_argument("id")
    sub.add_parser("status"); sub.add_parser("check"); sub.add_parser("calibration")
    cn = sub.add_parser("count"); cn.add_argument("--status"); cn.add_argument("--type")
    o = ap.parse_args(argv)
    root = Path(o.root).resolve() if o.root else st.find_root()
    C = claims(root)
    pol = policy(root)

    if o.cmd == "add":
        if o.id in C:
            die(f"{o.id} exists; use restate to change its statement")
        if o.type not in pol.get("types", {}):
            die(f"unknown type {o.type}; policy.toml has {', '.join(pol['types'])}")
        deps = [x for x in o.depends.split(",") if x]
        assumes = [x for x in o.assumes.split(",") if x]
        gens = [x for x in o.generalizes.split(",") if x]
        for x in deps + assumes + gens + ([o.instance_of] if o.instance_of else []):
            if x not in C:
                die(f"{x} is not in the ledger")
        rec = {"kind": "claim_add", "id": o.id, "type": o.type, "statement": o.statement,
               "shash": shash(o.statement), "author": o.author, "depends": deps}
        if o.type == "literature":
            missing = [f for f, v in (("--source", o.source), ("--standing", o.standing), ("--ref-id", o.ref_id))
                       if not v]
            if missing:
                die(f"a literature claim needs {', '.join(missing)}: who proved it, where (with the theorem "
                    "number), how established it is, and a DOI, arXiv id, ISBN or publisher URL")
            if not re.match(r"^(doi:10\.\S+/\S+|arxiv:\S+|isbn:[\d-]{10,17}X?|https://\S+)$",
                                          o.ref_id, re.I):
                die("--ref-id must look like doi:10.xxxx/..., arXiv:2301.01234, isbn:978-... or https://...")
            for sp in o.spot:
                ok_, _, _, msg = spot_value(sp)
                if not ok_:
                    die(f"spot check {sp!r} fails: {msg}")
            if o.standing == "formalized" and not o.formal_ref:
                die("--standing formalized needs --formal-ref: where the formal proof files are (repository URL "
                    "and commit or tag); a paper that only says it was formalized is peer-reviewed or a preprint")
            if o.standing == "checked" and not o.checked_by:
                die("--standing checked needs --checked-by: who re-checked the result independently and where "
                    "(a later paper, a reproduction, our own evidence id)")
            if o.standing == "dubious":
                print("note: a dubious source is never a basis: it can be promoted, assumed or depended on by "
                      "nothing (references/sources.md §3); record it only to say why it was not used")
            rec.update(source=o.source, standing=o.standing, ref_id=o.ref_id, ref_key=o.ref_key, spots=o.spot)
            for k in ("formal_ref", "checked_by"):
                if getattr(o, k):
                    rec[k] = getattr(o, k)
        if assumes:
            rec["assumes"] = assumes
        if gens:
            rec["generalizes"] = gens
        if o.instance_of:
            rec["instance_of"] = o.instance_of
        st.append(lpath(root), rec)
        print(f"{o.id} added ({o.type}, open)" + (f"; CONDITIONAL on {', '.join(assumes)}" if assumes else ""))
        if o.id in goal_claim_ids(root):
            st.append(lpath(root), {"kind": "lock", "id": o.id, "shash": rec["shash"], "statement": o.statement,
                                    "why": "named by the goal"})
            print(f"{o.id} locked: the goal names it, so its statement is fixed from now on")
    elif o.cmd == "size":
        c = C.get(o.id) or die(f"no claim {o.id}")
        if o.by == c["author"]:
            die("the size of a contribution is judged by someone other than its author (the red team)")
        if len(o.why.split()) < 6:
            die("--why: compare with the previous best result or the field's standard, in a sentence")
        st.append(lpath(root), {"kind": "size", "id": o.id, "size": o.size, "by": o.by, "why": o.why})
        print(f"{o.id} rated {o.size} by {o.by}")
    elif o.cmd == "standing":
        c = C.get(o.id) or die(f"no claim {o.id}")
        if c["type"] != "literature":
            die("standing applies to literature claims")
        st.append(lpath(root), {"kind": "standing", "id": o.id, "standing": o.standing, "why": o.why})
        print(f"{o.id} standing is now {o.standing}")
    elif o.cmd == "lock":
        c = C.get(o.id) or die(f"no claim {o.id}")
        if c["locked"] and not c["unlock"]:
            print(f"{o.id} is already locked (hash {c['locked']['shash'][:12]})")
            return 0
        st.append(lpath(root), {"kind": "lock", "id": o.id, "shash": c["shash"], "statement": c["statement"],
                                "why": o.why})
        print(f"{o.id} locked: the proof is of this statement; changing it needs a red-team unlock")
    elif o.cmd == "unlock":
        c = C.get(o.id) or die(f"no claim {o.id}")
        if not c["locked"]:
            die(f"{o.id} is not locked; restate it directly")
        if len(o.why.split()) < 6:
            die("--why: say in a sentence why the statement must change")
        ok, change, msg = unlock_review(root, o.review, o.id)
        if not ok:
            die(f"unlock refused: {msg}")
        st.append(lpath(root), {"kind": "unlock", "id": o.id, "review": o.review, "change": change, "why": o.why})
        print(f"{o.id} unlocked for one restatement ({change}, {o.review})")
        if change == "weaker":
            print("note: a weaker statement does not meet a goal criterion that names this claim, and its result "
                  "file is stamped WEAKENED")
    elif o.cmd == "restate":
        c = C.get(o.id) or die(f"no claim {o.id}")
        lock_on = pol.get("review", {}).get("lock_statements", True)
        if lock_on and c["locked"] and not c["unlock"] and shash(o.statement) != c["locked"]["shash"]:
            signs = weaker_signs(c["locked"]["statement"], o.statement)
            die(f"{o.id} is locked: its proof started from the locked statement. To change it, a red-team review "
                f"must allow it and classify the change (`ledger.py unlock {o.id} --review "
                f"redteam/RT###-{o.id}-unlock.md --why ...`; template redteam/unlock-review.md)"
                + (f". The new text looks weaker: {', '.join(signs)}" if signs else ""))
        if c["unlock"]:
            signs = weaker_signs(c["locked"]["statement"], o.statement)
            if signs and c["unlock"]["change"] != "weaker":
                print(f"warning: the review called the change {c['unlock']['change']}, but the new text shows "
                      f"{', '.join(signs)}; the red team should check")
        st.append(lpath(root), {"kind": "restate", "id": o.id, "statement": o.statement,
                                "shash": shash(o.statement), "why": o.why})
        if c["status"] == "verified":
            c.update(statement=o.statement, shash=shash(o.statement), status="suspended")
            write_result(root, c, "-", "", banner="SUSPENDED: statement changed; earlier evidence no longer counts.")
            cascade(root, C, o.id, "statement changed")
        print(f"{o.id} restated; earlier evidence no longer counts")
    elif o.cmd == "evidence":
        # One report may cover several claims (a bundle: a theorem and the lemmas it uses, reviewed in one
        # fresh-context session). Each claim gets its own record, tied to its own statement hash, so a later
        # change to any one of them voids that claim's evidence only.
        ids = [x.strip() for x in o.id.split(",") if x.strip()]
        rcfg = {**REVIEW_DEFAULTS, **pol.get("review", {})}
        if o.also:
            if o.kind != "blue-team" or o.also != "independent-review":
                die("--also is only for a blue-team report that also read every line: --kind blue-team --also independent-review")
            bad = [x for x in ids if x in C and C[x]["type"] not in rcfg["merge_types"]]
            if bad:
                die(f"{', '.join(bad)}: claims of type {', '.join(sorted({C[x]['type'] for x in bad}))} need the "
                    "independent review and the blue team in two separate sessions (policy.toml [review] merge_types)")
        missing = [x for x in ids if x not in C]
        if missing:
            die(f"no claim {', '.join(missing)}")
        own = [x for x in ids if o.by == C[x]["author"]]
        if own and o.kind in set(pol.get("independence", {}).get("kinds", [])):
            die(f"{o.kind} evidence must come from someone other than the author of {', '.join(own)} "
                "(a fresh-context agent, another person or another tool)")
        for cid in ids:
            c = C[cid]
            if o.kind not in KIND_LEVEL:
                die(f"unknown kind {o.kind}; known: {', '.join(KIND_LEVEL)}")
            if o.kind == "blue-team" and (o.open_critical is None or o.open_major is None):
                die("blue-team evidence needs --open-critical N --open-major N from the report")
            if o.kind == "blue-team":
                this = tuple(str((root / q).resolve().relative_to(root)) for q in o.artifact or [])
                done = set(fix_loop(c))
                last = (bt_reports(c) or [None])[-1]
                if last and not done and not o.open_critical and not o.open_major \
                        and c.get("review_again_at", 0) < last["seq"] and last in live_evidence(root, c)[0] \
                        and this != tuple(a["path"] for a in last["artifacts"]) and not any(
                        e["ev_kind"] == "independent-review" and e["seq"] > last["seq"]
                        and (e.get("open_critical") or e.get("open_major")) for e in current_evidence(c)):
                    die(f"{cid}: {last['artifacts'][0]['path']} left nothing open and still counts (same statement, same "
                        "files), so no further review of it is recorded. Promote the claim")
                allowed = 1 + int(rcfg["max_fix_rounds"]) + c.get("review_again", 0)
                if this not in done and len(done) >= allowed:
                    die(f"{cid} already has {len(done)} blue-team reports with open issues on this statement (one review and "
                        f"max_fix_rounds = {rcfg['max_fix_rounds']} re-review): no further fix round. Record what is "
                        f"still open: `ledger.py dispute {cid} ...` for an issue you rebutted, or leave the claim "
                        "unpromoted and work elsewhere. A human can allow one more round: "
                        f"`ledger.py settle {cid} --decision review-again --by human:<name> --why ...`")
            indep = set(pol.get("independence", {}).get("kinds", []))
            if o.kind in indep and o.by == c["author"]:
                die(f"{o.kind} evidence must come from someone other than the author '{c['author']}' "
                    "(a fresh-context agent, another person or another tool)")
            if not o.artifact and o.kind not in ("self-check",):
                die(f"{o.kind} evidence needs --artifact (the script, certificate, review or report)")
            arts = []
            for pth in o.artifact or []:
                fp = (root / pth).resolve()
                if not fp.exists():
                    die(f"artifact not found: {pth}")
                arts.append({"path": str(fp.relative_to(root)), "sha256": st.sha256_file(fp) if fp.is_file() else None})
            scripts = [root / pth for pth in o.artifact or [] if Path(pth).suffix in (".py", ".sage", ".jl", ".m", ".gp", ".mpl")]
            if o.kind in ("exact-check", "independent-implementation", "independent-method", "certificate") and scripts \
                    and not any(re.search(r"^\s*(assert\b|raise\b|sys\.exit\(|error\(|@assert\b)|\bassert\s*\(",
                                          q.read_text(encoding="utf-8", errors="replace"), re.M) for q in scripts if q.is_file()):
                die(f"{o.kind} evidence from a script needs the script to check the property it claims, so that it fails "
                    "when the property fails: for example `assert sympy.gcd(p1, p2) == 1` for a coprime pair, or "
                    "`assert rank(T) == 7`. A script that only prints values is not a check")
            if o.kind == "formal" and not any(formal_report_ok(root / pth, cid) for pth in o.artifact or []):
                die("formal evidence needs, among its --artifact files, the report written by "
                    "`lean_audit.py verify --report FILE` that lists this claim and ends with "
                    "'lean_audit verify: PASS'. A Lean file that was not compiled and audited is not evidence")
            rec = {"kind": "evidence", "id": cid, "ev_kind": o.kind, "by": o.by, "note": o.note,
                   "shash": c["shash"], "artifacts": arts}
            if o.kind in REVIEW_KINDS:
                read = o.reviewed or proof_files(root, c)
                gone = [x for x in read if not (root / x).is_file()]
                if gone:
                    die(f"--reviewed file not found: {', '.join(gone)}")
                rec["reviewed"] = [{"path": str((root / x).resolve().relative_to(root)),
                                    "sha256": st.sha256_file(root / x)} for x in read]
                store_texts(root, [x["path"] for x in rec["reviewed"]])
                if o.open_critical is not None or o.open_major is not None:
                    rec.update(open_critical=o.open_critical or 0, open_major=o.open_major or 0)
            if o.kind == "blue-team":
                if any(e["ev_kind"] in REVIEW_KINDS and e["artifacts"] != arts for e in current_evidence(c)):
                    rec["recheck"] = True          # a review of this statement ran before: reviews.py counts it as its fix
                rec["carries"], notes_ = carries(root, c, rec["reviewed"], float(rcfg["recheck_max_change"]))
                for n_ in notes_:
                    print(f"note: {n_}")
            elif o.kind == "self-check":
                store_texts(root, [a["path"] for a in arts])
            st.append(lpath(root), rec)
            print(f"evidence recorded for {cid}: {o.kind} ({KIND_LEVEL[o.kind]}) by {o.by}"
                  + (f"; read: {', '.join(x['path'] for x in rec['reviewed'])}" if rec.get("reviewed") else ""))
            if o.kind in REVIEW_KINDS and not rec["reviewed"]:
                print(f"note: no proof file is on record for {cid}, so a later change to it would go unnoticed: name "
                      "what the review read with --reviewed FILE")
            if o.also:
                st.append(lpath(root), {**rec, "ev_kind": o.also, "note": (o.note + " " if o.note else "")
                                        + "same fresh-context session as the blue-team report, which read every line"})
                print(f"evidence recorded for {cid}: {o.also} ({KIND_LEVEL[o.also]}) by {o.by}, same session"
                      + ("; it does not count until a re-review leaves no critical or major issue open"
                         if o.open_critical or o.open_major else ""))
    elif o.cmd == "changes":
        print("\n".join(changes(root, C.get(o.id) or die(f"no claim {o.id}"))))
    elif o.cmd == "dispute":
        c = C.get(o.id) or die(f"no claim {o.id}")
        rp = (root / o.report).resolve()
        if not rp.is_file():
            die(f"report not found: {o.report}")
        rel = str(rp.relative_to(root))
        if rel not in {a["path"] for e in bt_reports(c) for a in e["artifacts"]}:
            die(f"{rel} is not a blue-team report recorded for {o.id} on its current statement")
        if any(d["issue"] == o.issue and d["report"] == rel for d in c["disputes"]):
            die(f"{o.issue} of {rel} is already disputed")
        for t, n in ((o.author_says, "--author-says"), (o.reviewer_says, "--reviewer-says")):
            if len(t.split()) < 4:
                die(f"{n}: say the position in a sentence (with the evidence it rests on)")
        st.append(lpath(root), {"kind": "dispute", "id": o.id, "report": rel, "issue": o.issue,
                                "severity": o.severity, "author_says": o.author_says,
                                "reviewer_says": o.reviewer_says, "check": o.check or ""})
        print(f"{o.id} {o.issue}: disputed. No further fix round on it. "
              + (f"Run the check ({o.check}) and settle by its result: `ledger.py settle {o.id} --issue {o.issue} "
                 "--decision author|reviewer --by check:<file> --why ...`." if o.check else
                 "It waits for the human (state.py lists it); work on something else."))
    elif o.cmd == "settle":
        c = C.get(o.id) or die(f"no claim {o.id}")
        if o.decision == "review-again" or not o.by.startswith("check:"):
            if not o.by.startswith("human:"):
                die("--by must be human:<name> (or check:<file> for a dispute settled by its check)")
        if o.by.startswith("check:"):
            f = root / o.by[len("check:"):]
            if not f.is_file():
                die(f"the check {f.relative_to(root) if f.is_relative_to(root) else f} is not in the project")
        if o.decision != "review-again":
            live = [d for d in c["disputes"] if d["settled"] is None and (not o.issue or d["issue"] == o.issue)]
            if not live:
                die(f"no open dispute{' ' + o.issue if o.issue else ''} on {o.id}")
            if o.by.startswith("check:") and not all(d.get("check") for d in live):
                die("a dispute with no check named when it was recorded is settled by the human")
        st.append(lpath(root), {"kind": "settle", "id": o.id, "issue": o.issue or "", "decision": o.decision,
                                "by": o.by, "why": o.why})
        print(f"{o.id}: {o.decision}" + (f" on {o.issue}" if o.issue else "") + f" ({o.by})")
    elif o.cmd == "promote":
        if o.id not in C:
            die(f"no claim {o.id}")
        ok, reasons, level = gate(root, C, o.id)
        if not ok:
            st.append(lpath(root), {"kind": "refused", "id": o.id, "reasons": reasons})
            print(f"REFUSED: {o.id} stays out of results/ (refusal recorded):")
            for r in reasons:
                print("  -", r)
            return 2
        c = C[o.id]
        files = {f["path"]: st.sha256_file(root / f["path"]) for e in live_evidence(root, c)[0] for f in seen_files(e)
                 if (root / f["path"]).is_file()}
        c["status"] = "verified"
        h = write_result(root, c, level, o.note)
        st.append(lpath(root), {"kind": "promote", "id": o.id, "level": level, "result_sha256": h,
                                "shash": c["shash"], "files": files})          # from now on these are frozen (keep.py)
        store_texts(root, list(files))
        C = claims(root)
        write_index(root, C)
        for r in reasons:
            print("  note:", r)
        print(f"PROMOTED {o.id} at level {level} -> results/{o.id}.md")
    elif o.cmd in ("demote", "refute"):
        c = C.get(o.id) or die(f"no claim {o.id}")
        if o.cmd == "refute":
            k = C.get(o.by_claim) or die(f"no claim {o.by_claim}")
            if k["status"] != "verified" or k["type"] != "counterexample":
                die(f"{o.by_claim} must be a verified counterexample")
            reason = f"refuted by {o.by_claim}"
            st.append(lpath(root), {"kind": "refute", "id": o.id, "by_claim": o.by_claim})
        else:
            reason = o.reason
            st.append(lpath(root), {"kind": "demote", "id": o.id, "reason": reason})
        c["status"] = "retracted" if o.cmd == "demote" else "refuted"
        if (root / "results" / f"{o.id}.md").exists():
            write_result(root, c, "-", "", banner=f"WITHDRAWN: {reason}. Kept for the record; do not cite.")
        cascade(root, C, o.id, reason)
        write_index(root, claims(root))
        print(f"{o.id} {c['status']}: {reason}")
    elif o.cmd == "reopen":
        c = C.get(o.id) or die(f"no claim {o.id}")
        if c["status"] not in ("retracted", "suspended"):
            die(f"{o.id} is {c['status']}; only a retracted or suspended claim is reopened "
                "(a refuted claim stays refuted: add a new, corrected claim instead)")
        st.append(lpath(root), {"kind": "reopen", "id": o.id, "why": o.why})
        print(f"{o.id} open again; all earlier evidence is void, verify it afresh")
    elif o.cmd == "belief":
        c = C.get(o.id) or die(f"no claim {o.id}")
        if not 0.0 <= o.p <= 1.0:
            die("--p is a probability between 0 and 1")
        if c["status"] in ("verified", "refuted"):
            die(f"{o.id} is already {c['status']}: credence is for claims still open")
        prev = c["beliefs"][-1]["p"] if c["beliefs"] else None
        st.append(lpath(root), {"kind": "belief", "id": o.id, "p": o.p, "why": o.why, "by": o.by})
        print(f"{o.id} credence {o.p:.2f}" + (f" (was {prev:.2f})" if prev is not None else "") +
              ". Credence guides what to try next; it never counts as evidence.")
    elif o.cmd == "count":
        print(sum(1 for c in C.values() if (not o.status or c["status"] == o.status)
                  and (not o.type or c["type"] == o.type)))
    elif o.cmd == "calibration":
        rows = []
        for c in C.values():
            if c["status"] in ("verified", "refuted") and c["beliefs"]:
                rows.append((c["id"], c["beliefs"][-1]["p"], 1.0 if c["status"] == "verified" else 0.0))
        if not rows:
            print("no settled claim had a recorded credence yet")
            return 0
        brier = sum((p - y) ** 2 for _, p, y in rows) / len(rows)
        for cid, p_, y in rows:
            print(f"{cid:6} said {p_:.2f}  ->  {'true' if y else 'false'}")
        print(f"{len(rows)} settled claims, Brier score {brier:.3f} (0 is perfect; always saying 0.5 scores 0.250)")
    elif o.cmd == "show":
        c = C.get(o.id) or die(f"no claim {o.id}")
        ok, reasons, level = gate(root, C, o.id)
        print(f"{c['id']} [{c['type']}] {c['status']} · current level {level} · gate {'PASS' if ok else 'FAIL'}"
              + (f" · size {c['size']['size']}" if c.get("size") else "")
              + (f" · {c['standing']}" if c.get("standing") else ""))
        print(f"  {c['statement']}")
        for e in c["evidence"]:
            print(f"  ev #{e['seq']} {e['ev_kind']} by {e['by']}: {e['note']}")
        for e in c["beliefs"]:
            print(f"  credence {e['p']:.2f} ({e['ts'][:10]}): {e['why']}")
        for r in reasons:
            print("  -", r)
    elif o.cmd == "status":
        for c in C.values():
            ok, _, level = gate(root, C, c["id"])
            cr = f"p={c['beliefs'][-1]['p']:.2f}" if c["beliefs"] and c["status"] not in ("verified", "refuted") else ""
            print(f"{c['id']:6} {c['type']:14} {c['status']:10} {level:3} gate={'PASS' if ok else 'fail'} {cr:6} "
                  f"{c['statement'][:70]}")
    elif o.cmd == "check":
        probs = st.verify_chain(lpath(root))
        written = {}
        for e in st.read(lpath(root)):
            if e["kind"] == "result_written":
                written[e["id"]] = e["sha256"]
        res = root / "results"
        for f in sorted(res.glob("*.md")) if res.exists() else []:
            cid = f.stem
            if cid == "README":
                continue
            if cid not in written:
                probs.append(f"results/{f.name} was not written by ledger.py: written by hand?")
            elif hashlib.sha256(f.read_bytes()).hexdigest() != written[cid]:
                probs.append(f"results/{f.name} differs from what ledger.py wrote: edited by hand?")
        for cid in written:
            if not (res / f"{cid}.md").exists():
                probs.append(f"results/{cid}.md was written by ledger.py and has since been deleted")
        for c in C.values():
            if c["status"] == "verified":
                ok, reasons, _ = gate(root, C, c["id"])
                if not ok:
                    probs.append(f"{c['id']} is verified but no longer passes the gate: " + "; ".join(reasons))
        for p_ in probs:
            print("ERROR", p_)
        print(f"{len(C)} claims, {len(probs)} problems")
        return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main() or 0)
