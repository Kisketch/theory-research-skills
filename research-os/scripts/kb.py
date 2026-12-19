#!/usr/bin/env python3
"""Long-term knowledge base: case library, methods, theorem catalogue, pitfalls.

A research project runs for months. The log (rlog.py) records everything as it
happens; this tool keeps what is worth remembering in a form that can be found
again and reused, in this project and in later ones.

    kb.py add case    --title "..." --situation "..." --tried "..." --outcome failed \
                      --why "..." --lesson "..." [--revive-if "..."] --source S02.R01.A3 [--tag t ...]
    kb.py add method  --name "..." --when "..." --steps "..." [--prereq "..."] [--pitfalls "..."] \
                      --source M002 [--tag t ...]
    kb.py add theorem --name "..." --statement "..." --hyp "..." [--hyp "..."] --conclusion "..." \
                      --applies-when "..." (--claim C004 | --lit "Author Year, Thm 2.1") [--tag t ...]
    kb.py add pitfall --name "..." --signals "..." --why "..." --instead "..." [--source ...]
    kb.py link KM003 worked-in S04.R02.A1 [--note "..."]   # relations: see RELS below
    kb.py revise KT002 --set applies_when="..." --why "..."
    kb.py retire KC010 --why "duplicate of KC004"
    kb.py skip S01.R01.A2 --why "typo-level attempt, nothing to learn"
    kb.py search <words> [--global]        # FTS5 trigram index: English and non-Latin scripts
    kb.py brief "<what you are about to try>" [--limit 8] [--global]
    kb.py pending                          # log/ledger items not yet distilled into the kb
    kb.py render                           # knowledge/HANDBOOK.md, the handbook
    kb.py show KT002 | check | seed
    kb.py publish KM003                    # copy to the cross-project library
    kb.py library                          # list the library
    kb.py analogies <words>                # methods/theorems/pitfalls elsewhere that look alike
    kb.py stuck S03                        # a step is not moving: failures together, ranked next moves

Source of truth: knowledge/entries.jsonl (hash-chained, append-only, edited only
through this tool). The search index knowledge/.index.sqlite and HANDBOOK.md are
generated and can be deleted at any time.

Cross-project library: a folder named by $RESEARCH_LIBRARY or by `library` under
[knowledge] in policy.toml. It holds its own hash-chained entries.jsonl.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _store as st  # noqa: E402

TYPES = {
    "case": ("KC", ["title", "situation", "tried", "outcome", "why", "lesson"]),
    "method": ("KM", ["name", "when", "steps"]),
    "theorem": ("KT", ["name", "statement", "conclusion", "applies_when"]),
    "pitfall": ("KP", ["name", "signals", "why", "instead"]),
}
OUTCOMES = ("worked", "failed", "partial", "inconclusive", "abandoned")
RELS = ("worked-in", "failed-in", "used-in", "unlocked", "instance-of", "generalizes", "see-also", "refines")
TEXT_FIELDS = ("title", "name", "situation", "tried", "why", "lesson", "revive_if", "when", "steps", "prereq",
               "pitfalls", "statement", "hypotheses", "conclusion", "applies_when", "signals", "instead", "lit")
DISTIL_KINDS = ("lemma", "theorem", "computation", "counterexample", "nonexistence", "literature")
STOP = set("the and for with from that this into over under then than when what which will have been are was "
           "not but use using try trying show prove find via its our their can".split())


def die(msg):
    sys.exit(f"kb: {msg}")


def kpath(root):
    return root / "knowledge" / "entries.jsonl"


def policy(root):
    try:
        import tomllib
        return tomllib.loads((root / "policy.toml").read_text(encoding="utf-8")).get("knowledge", {})
    except Exception:
        return {}


def library_dir(root) -> Path | None:
    p = os.environ.get("RESEARCH_LIBRARY") or policy(root).get("library")
    return Path(p).expanduser().resolve() if p else None


# ---------------------------------------------------------------- state

def entries(path: Path):
    """Fold the record stream into current entries."""
    E, links, skips = {}, [], {}
    for r in st.read(path):
        k = r["kind"]
        if k == "entry":
            E[r["id"]] = {**r["fields"], "id": r["id"], "type": r["type"], "sources": r.get("sources", []),
                          "tags": r.get("tags", []), "claim": r.get("claim", ""), "retired": "",
                          "created": r["ts"], "revisions": 0, "origin": r.get("origin", "")}
        elif k == "revise" and r["id"] in E:
            E[r["id"]].update(r["fields"])
            E[r["id"]]["revisions"] += 1
        elif k == "retire" and r["id"] in E:
            E[r["id"]]["retired"] = r["why"]
        elif k == "link":
            links.append(r)
        elif k == "skip":
            skips[r["target"]] = r["why"]
    return E, links, skips


def log_events(root):
    return st.read(root / "log" / "events.jsonl")


def ledger_claims(root):
    try:
        import ledger
        return ledger.claims(root)
    except SystemExit:
        return {}
    except Exception:
        return {}


def trust(e, C):
    """How far a theorem entry can be relied on, read live from the ledger."""
    if e["type"] != "theorem":
        return ""
    if e.get("claim"):
        c = C.get(e["claim"])
        if not c:
            return f"claim {e['claim']} not in ledger"
        return f"{c['status']} ({e['claim']}, {c['type']})"
    if e.get("origin") == "seed":
        return "seed: not checked in this project"
    return "literature, not checked against the source here"


def method_record(e, links):
    w = [l for l in links if l["from"] == e["id"] and l["rel"] == "worked-in"]
    f = [l for l in links if l["from"] == e["id"] and l["rel"] == "failed-in"]
    tag = "seed, untested here" if e.get("origin") == "seed" and not w else ("tested" if w else "untested")
    return f"worked {len(w)} / failed {len(f)}, {tag}"


# ---------------------------------------------------------------- ids and checks

def known_ids(root):
    ids = {e.get("id") for e in log_events(root) if e.get("id")}
    ids |= set(ledger_claims(root))
    ids |= set(entries(kpath(root))[0])
    return ids


def check_refs(root, refs):
    ids = known_ids(root)
    bad = [r for r in refs if r not in ids]
    if bad:
        die(f"unknown id(s): {', '.join(bad)} (use log ids like S01.R02.A1 / M003 / L004, claim ids, or kb ids)")


def next_id(E, prefix):
    n = 1 + sum(1 for i in E if i.startswith(prefix))
    return f"{prefix}{n:03d}"


# ---------------------------------------------------------------- commands

def cmd_add(a, root):
    E, _, _ = entries(kpath(root))
    prefix, need = TYPES[a.type]
    f = {k: v for k, v in {
        "title": a.title, "situation": a.situation, "tried": a.tried, "outcome": a.outcome, "why": a.why,
        "lesson": a.lesson, "revive_if": a.revive_if, "name": a.name, "when": a.when, "steps": a.steps,
        "prereq": a.prereq, "pitfalls": a.pitfalls, "statement": a.statement,
        "hypotheses": a.hyp or None, "conclusion": a.conclusion, "applies_when": a.applies_when,
        "signals": a.signals, "instead": a.instead, "lit": a.lit}.items() if v}
    missing = [k for k in need if not f.get(k)]
    if missing:
        die(f"a {a.type} needs --{' --'.join(m.replace('_', '-') for m in missing)}")
    if a.type == "case" and f["outcome"] not in OUTCOMES:
        die(f"--outcome must be one of {OUTCOMES}")
    if a.type == "theorem":
        if not f.get("hypotheses"):
            die("a theorem needs at least one --hyp (write 'none' if it really has no hypotheses)")
        if not (a.claim or a.lit or a.origin == "seed"):
            die("a theorem needs --claim (a ledger claim) or --lit (a published source)")
    if a.type in ("case", "method") and not a.source and a.origin != "seed":
        die("a case or method needs --source: the log ids it was distilled from")
    refs = list(a.source or []) + ([a.claim] if a.claim else [])
    if refs:
        check_refs(root, refs)
    rid = next_id(E, prefix)
    st.append(kpath(root), {"kind": "entry", "id": rid, "type": a.type, "fields": f, "sources": a.source or [],
                            "tags": [t.lower() for t in a.tag or []], "claim": a.claim or "",
                            "origin": a.origin or ""})
    print(rid)
    if a.type == "theorem" and a.claim:
        c = ledger_claims(root).get(a.claim)
        if c and c["status"] != "verified":
            print(f"note: {a.claim} is {c['status']}; the handbook will show it as such until it is verified")


def cmd_link(a, root):
    if a.rel not in RELS:
        die(f"relation must be one of {RELS}")
    E, _, _ = entries(kpath(root))
    if a.src not in E:
        die(f"no kb entry {a.src}")
    check_refs(root, [a.dst])
    st.append(kpath(root), {"kind": "link", "from": a.src, "rel": a.rel, "to": a.dst, "note": a.note or ""})
    print(f"{a.src} {a.rel} {a.dst}")


def cmd_revise(a, root):
    E, _, _ = entries(kpath(root))
    if a.id not in E:
        die(f"no kb entry {a.id}")
    fields = {}
    for kv in a.set or []:
        if "=" not in kv:
            die("--set takes field=value")
        k, v = kv.split("=", 1)
        if k not in TEXT_FIELDS and k != "outcome":
            die(f"cannot set {k}; fields: {', '.join(TEXT_FIELDS)}")
        fields[k] = v
    if not fields or not a.why:
        die("give at least one --set and --why")
    st.append(kpath(root), {"kind": "revise", "id": a.id, "fields": fields, "why": a.why})
    print(f"revised {a.id}")


def cmd_retire(a, root):
    if a.id not in entries(kpath(root))[0]:
        die(f"no kb entry {a.id}")
    st.append(kpath(root), {"kind": "retire", "id": a.id, "why": a.why})
    print(f"retired {a.id}")


def cmd_skip(a, root):
    check_refs(root, [a.target])
    st.append(kpath(root), {"kind": "skip", "target": a.target, "why": a.why})
    print(f"skipped {a.target}")


# ---------------------------------------------------------------- search

def _docs(root, include_library=False):
    """Everything searchable: kb entries, log dead ends/methods/lessons, ledger claims, library."""
    docs = []
    E, links, _ = entries(kpath(root))
    C = ledger_claims(root)
    for e in E.values():
        if e["retired"]:
            continue
        body = " ".join(str(e.get(k, "")) if not isinstance(e.get(k), list) else " ".join(e[k]) for k in TEXT_FIELDS)
        docs.append(("kb", e["id"], e["type"], e.get("title") or e.get("name"), body + " " + " ".join(e["tags"])))
    for ev in log_events(root):
        if ev["kind"] == "attempt":
            docs.append(("log", ev["id"], f"attempt:{ev['result']}", ev["method"],
                         " ".join([ev["method"], ev.get("why", ""), ev.get("lesson", ""), ev.get("revive_if", ""),
                                   ev.get("evidence", ""), " ".join(ev.get("tags", []))])))
        elif ev["kind"] in ("method", "lesson"):
            docs.append(("log", ev["id"], ev["kind"], ev.get("name") or ev.get("text"),
                         " ".join(str(ev.get(k, "")) for k in ("name", "when", "steps", "limits", "text"))))
    for c in C.values():
        docs.append(("ledger", c["id"], f"claim:{c['type']}:{c['status']}", c["statement"], c["statement"]))
    lib = library_dir(root) if include_library else None
    if lib:
        for e in entries(lib / "entries.jsonl")[0].values():
            if not e["retired"]:
                body = " ".join(str(e.get(k, "")) for k in TEXT_FIELDS)
                docs.append(("library", e["id"], e["type"], e.get("title") or e.get("name"),
                             body + " " + " ".join(e["tags"])))
    return docs


def terms(text: str):
    """Split a query into FTS terms. Latin words >= 3 letters; CJK runs cut into overlapping trigrams."""
    out = []
    for w in re.findall(r"[A-Za-z0-9_\-\.]+|[\u3400-\u9fff\uf900-\ufaff]+", text):
        if re.match(r"[\u3400-\u9fff\uf900-\ufaff]", w):
            out += [w] if len(w) <= 3 else [w[i:i + 3] for i in range(len(w) - 2)]
            out += [w[i:i + 2] for i in range(len(w) - 1)] if len(w) > 2 else []   # bigrams: weaker matches
        elif len(w) >= 3 and w.lower() not in STOP:
            out.append(w.lower())
    return list(dict.fromkeys(out))


def search(root, query, limit=20, include_library=False):
    docs = _docs(root, include_library)
    ts = terms(query)
    if not ts or not docs:
        return []
    long_t = [t for t in ts if len(t) >= 3]
    short_t = [t for t in ts if len(t) < 3]
    hits = {}
    try:
        db = sqlite3.connect(":memory:")
        db.execute("CREATE VIRTUAL TABLE d USING fts5(src, id, kind, title, body, tokenize='trigram')")
        db.executemany("INSERT INTO d VALUES (?,?,?,?,?)", [(s, i, k, t or "", b) for s, i, k, t, b in docs])
        if long_t:
            q = " OR ".join('"' + t.replace('"', '""') + '"' for t in long_t)
            for s, i, k, t, b, rank in db.execute(
                    "SELECT src,id,kind,title,body,bm25(d,0,0,0,3,1) FROM d WHERE d MATCH ? ORDER BY 6", (q,)):
                hits[(s, i)] = [-rank, s, i, k, t, b]
    except sqlite3.OperationalError:          # no FTS5 in this Python: plain substring scoring
        for s, i, k, t, b in docs:
            low = ((t or "") + " " + b).lower()
            sc = sum(low.count(x) for x in long_t)
            if sc:
                hits[(s, i)] = [float(sc), s, i, k, t, b]
    for s, i, k, t, b in docs:               # short CJK terms (1-2 characters): weaker substring bonus
        low = ((t or "") + " " + b).lower()
        sc = 0.3 * sum(1 for x in short_t if x in low)
        if sc:
            hits.setdefault((s, i), [0.0, s, i, k, t, b])[0] += sc
    # rank: score, plus a small bonus for distilled knowledge over raw log lines
    bonus = {"kb": 0.5, "library": 0.4, "ledger": 0.2, "log": 0.0}
    floor = 0.6 if long_t else 0.0          # drop hits that matched only one weak bigram
    out = sorted((h for h in hits.values() if h[0] >= floor), key=lambda h: -(h[0] + bonus[h[1]]))
    return out[:limit]


def cmd_search(a, root):
    for sc, s, i, k, t, b in search(root, " ".join(a.words), a.limit, a.global_):
        print(f"[{s}] {i} {k}: {(t or b)[:110]}")


def brief(root, goal, limit=8, include_library=True, out=print):
    """The consult step: what do we already know that bears on this goal?"""
    E, links, _ = entries(kpath(root))
    C = ledger_claims(root)
    hits = search(root, goal, limit * 3, include_library)
    if not hits:
        out("brief: nothing in the knowledge base, log or ledger matches this goal yet.")
        return 0
    groups = {"pitfall": [], "dead": [], "method": [], "theorem": [], "case": [], "other": []}
    distilled = {x for e in E.values() if not e["retired"] for x in e["sources"]}
    for sc, s, i, k, t, b in hits:
        if s == "log" and i in distilled:      # already summed up in a kb entry, which is shown instead
            continue
        if s == "log" and k.startswith("attempt:") and not k.endswith("worked"):
            groups["dead"].append((s, i, k, t))
        elif k in groups:
            groups[k].append((s, i, k, t))
        else:
            groups["other"].append((s, i, k, t))
    labels = [("pitfall", "Pitfalls that match"), ("dead", "Dead ends already hit in this project"),
              ("method", "Methods to consider"), ("theorem", "Theorems and lemmas that may apply"),
              ("case", "Similar cases"), ("other", "Other related records")]
    out(f"brief for: {goal}")
    shown = 0
    evs = {e.get("id"): e for e in log_events(root) if e.get("id")}
    for key, lab in labels:
        rows = groups[key][: max(2, limit // 3)]
        if not rows:
            continue
        out(f"  {lab}:")
        for s, i, k, t in rows:
            line = f"    [{s}] {i}: {(t or '')[:100]}"
            if s == "kb" and i in E:
                e = E[i]
                if e["type"] == "method":
                    line += f"  ({method_record(e, links)})"
                elif e["type"] == "theorem":
                    line += f"  ({trust(e, C)})"
                    line += f"\n        applies when: {e.get('applies_when', '')[:120]}"
                elif e["type"] == "pitfall":
                    line += f"\n        instead: {e.get('instead', '')[:120]}"
                elif e["type"] == "case":
                    line += f"  [{e.get('outcome')}]\n        lesson: {e.get('lesson', '')[:120]}"
            elif s == "log" and i in evs and evs[i].get("why"):
                line += f"\n        why: {evs[i]['why'][:120]}"
                if evs[i].get("revive_if"):
                    line += f"\n        revive if: {evs[i]['revive_if'][:120]}"
            out(line)
            shown += 1
    out("  Before you start: say in the attempt how this differs from the dead ends above, "
        "or why their revive-if condition now holds.")
    return shown


def cmd_brief(a, root):
    brief(root, " ".join(a.goal), a.limit, not a.local)


# ---------------------------------------------------------------- consolidation

def pending(root):
    """Log and ledger items that no kb entry cites and nobody skipped."""
    E, links, skips = entries(kpath(root))
    cited = set()
    for e in E.values():
        cited |= set(e["sources"])
        if e.get("claim"):
            cited.add(e["claim"])
    cited |= {l["to"] for l in links}
    items = []
    for ev in log_events(root):
        i = ev.get("id")
        if not i or i in cited or i in skips:
            continue
        if ev["kind"] == "attempt" and ev["result"] != "inconclusive":
            items.append((i, f"attempt [{ev['result']}]", ev["method"]))
        elif ev["kind"] in ("method", "lesson"):
            items.append((i, ev["kind"], ev.get("name") or ev.get("text")))
    for c in ledger_claims(root).values():
        if c["id"] in cited or c["id"] in skips:
            continue
        if c["status"] == "verified" and c["type"] in DISTIL_KINDS:
            items.append((c["id"], f"verified {c['type']}", c["statement"]))
        elif c["status"] == "refuted":
            items.append((c["id"], "refuted claim", c["statement"]))
    return items


def rounds_since_consolidation(root):
    marks = [r.get("log_seq", 0) for r in st.read(kpath(root)) if r["kind"] == "consolidated"]
    last = marks[-1] if marks else 0
    return sum(1 for e in log_events(root) if e["kind"] == "round_close" and e["seq"] > last)


def cmd_pending(a, root):
    items = pending(root)
    for i, k, t in items:
        print(f"{i:14} {k:22} {(t or '')[:90]}")
    print(f"{len(items)} item(s) to distil (add a case/method/theorem/pitfall citing them, link them, or skip them)")


# ---------------------------------------------------------------- handbook

def cell(s):
    return (s or "").replace("\n", " ").strip()


def render(root):
    E, links, skips = entries(kpath(root))
    C = ledger_claims(root)
    live = [e for e in E.values() if not e["retired"]]
    by = {t: [e for e in live if e["type"] == t] for t in TYPES}
    rel = lambda i, r: [l for l in links if l["from"] == i and l["rel"] == r]
    back = lambda i: [l for l in links if l["to"] == i]
    pend = pending(root)
    H = ["# Research handbook", "",
         "Generated by `kb.py render` from `knowledge/entries.jsonl`. Do not edit by hand. "
         "Each method and theorem is linked here to the cases where it worked and where it failed.", "",
         f"Methods {len(by['method'])} · theorems/lemmas {len(by['theorem'])} · pitfalls {len(by['pitfall'])} · "
         f"cases {len(by['case'])} · pending curation {len(pend)}", "",
         "## Quick reference", "", "Read this before starting work; details are in the sections below.", ""]
    seed_only = lambda e: e.get("origin") == "seed" and not back(e["id"]) and not rel(e["id"], "worked-in") \
        and not rel(e["id"], "used-in") and not [l for l in links if l["from"] == e["id"]]
    quiet = []
    for e in by["pitfall"]:
        H.append(f"- **{e['id']} Avoid: {e['name']}**. Signals: {cell(e['signals'])}. Instead: {cell(e['instead'])}")
    for e in sorted(by["method"], key=lambda e: -rel_count(links, e["id"], "worked-in")):
        if seed_only(e):
            quiet.append(f"{e['id']} {e['name']}")
            continue
        H.append(f"- **{e['id']} {e['name']}** ({method_record(e, links)}): {cell(e['when'])}")
    for e in sorted(by["theorem"], key=lambda e: not trust(e, C).startswith("verified")):
        if seed_only(e):
            quiet.append(f"{e['id']} {e['name']}")
            continue
        H.append(f"- **{e['id']} {e['name']}** ({trust(e, C)}): applies when {cell(e['applies_when'])}")
    if quiet:
        H += ["", "Seed entries not yet used in this project (general heuristics and standard theorems; details below): "
              + "; ".join(quiet)]
    H += ["", "## Methods", ""]
    for e in by["method"]:
        H += [f"### {e['id']} {e['name']}", "", f"- Record: {method_record(e, links)}",
              f"- When to use: {cell(e['when'])}", f"- Steps: {cell(e['steps'])}"]
        for k, lab in (("prereq", "Prerequisites"), ("pitfalls", "Pitfalls")):
            if e.get(k):
                H.append(f"- {lab}: {cell(e[k])}")
        for r, lab in (("worked-in", "Worked in"), ("failed-in", "Failed in")):
            for l in rel(e["id"], r):
                H.append(f"- {lab}: {l['to']}" + (f" ({cell(l['note'])})" if l["note"] else ""))
        if e["sources"]:
            H.append(f"- Sources: {', '.join(e['sources'])}")
        if e.get("origin") == "seed":
            H.append("- Seed entry: general heuristic, not yet tested in this project")
        H.append("")
    H += ["## Theorem catalog", "",
          "Status is read live from the claims ledger. Only entries with status verified may be cited "
          "directly in a proof; every other entry is a lead, not evidence.", ""]
    for e in by["theorem"]:
        H += [f"### {e['id']} {e['name']}", "", f"- Status: {trust(e, C)}", f"- Statement: {cell(e['statement'])}",
              "- Hypotheses: " + "; ".join(cell(h) for h in e.get("hypotheses", [])),
              f"- Conclusion: {cell(e['conclusion'])}", f"- Applies when: {cell(e['applies_when'])}"]
        if e.get("lit"):
            H.append(f"- Literature: {cell(e['lit'])}")
        for r, lab in (("used-in", "Used in"), ("unlocked", "Unlocked")):
            for l in rel(e["id"], r):
                H.append(f"- {lab}: {l['to']}" + (f" ({cell(l['note'])})" if l["note"] else ""))
        H.append("")
    H += ["## Pitfalls", ""]
    for e in by["pitfall"]:
        H += [f"### {e['id']} {e['name']}", "", f"- Signals: {cell(e['signals'])}", f"- Why it fails: {cell(e['why'])}",
              f"- Instead: {cell(e['instead'])}"]
        for l in rel(e["id"], "instance-of") + back(e["id"]):
            other = l["to"] if l["from"] == e["id"] else l["from"]
            H.append(f"- Instance: {other}")
        H.append("")
    H += ["## Case library", ""]
    for oc in OUTCOMES:
        rows = [e for e in by["case"] if e["outcome"] == oc]
        if rows:
            H += [f"### {oc} ({len(rows)})", ""]
            for e in rows:
                H += [f"- **{e['id']} {e['title']}** (from {', '.join(e['sources']) or '—'})",
                      f"  - Situation: {cell(e['situation'])}", f"  - Tried: {cell(e['tried'])}",
                      f"  - Why: {cell(e['why'])}", f"  - Lesson: {cell(e['lesson'])}"]
                if e.get("revive_if"):
                    H.append(f"  - Revive if: {cell(e['revive_if'])}")
            H.append("")
    tags = {}
    for e in live:
        for t in e["tags"]:
            tags.setdefault(t, []).append(e["id"])
    if tags:
        H += ["## Tag index", ""] + [f"- {t}: {', '.join(v)}" for t, v in sorted(tags.items())] + [""]
    gone = [e for e in E.values() if e["retired"]]
    if gone:
        H += ["## Retired", ""] + [f"- {e['id']} {e.get('title') or e.get('name')}: {cell(e['retired'])}"
                                  for e in gone] + [""]
    (root / "knowledge").mkdir(exist_ok=True)
    (root / "knowledge" / "HANDBOOK.md").write_text("\n".join(H) + "\n", encoding="utf-8")
    if pend:
        print(f"rendered knowledge/HANDBOOK.md; {len(pend)} item(s) still pending (kb.py pending)")
    else:
        st.append(kpath(root), {"kind": "consolidated", "entries": len(live), "log_seq": len(log_events(root))})
        print("rendered knowledge/HANDBOOK.md; nothing pending, consolidation recorded")


# ---------------------------------------------------------------- show / check / seed

def cmd_show(a, root):
    E, links, _ = entries(kpath(root))
    e = E.get(a.id)
    if not e:
        die(f"no kb entry {a.id}")
    print(json.dumps(e, ensure_ascii=False, indent=2))
    C = ledger_claims(root)
    if e["type"] == "theorem":
        print("trust:", trust(e, C))
    if e["type"] == "method":
        print("record:", method_record(e, links))
    for l in links:
        if a.id in (l["from"], l["to"]):
            print(f"link: {l['from']} {l['rel']} {l['to']} {l['note']}")


def check(root) -> int:
    probs = st.verify_chain(kpath(root))
    E, links, _ = entries(kpath(root))
    C = ledger_claims(root)
    ids = known_ids(root)
    warns = []
    for e in E.values():
        for s in e["sources"]:
            if s not in ids:
                probs.append(f"{e['id']} cites {s}, which is not in the log, ledger or kb")
        if e["type"] == "theorem" and e.get("claim") and not e["retired"]:
            c = C.get(e["claim"])
            if c and c["status"] in ("refuted", "retracted"):
                warns.append(f"{e['id']} rests on {e['claim']}, which is now {c['status']}: revise or retire it")
    for l in links:
        if l["to"] not in ids:
            probs.append(f"link {l['from']} {l['rel']} {l['to']}: target unknown")
    n = len(pending(root))
    every = policy(root).get("consolidate_every")
    if n and every and rounds_since_consolidation(root) >= every:
        warns.append(f"{n} item(s) pending and {rounds_since_consolidation(root)} rounds since the last "
                     f"consolidation (policy: every {every}): run kb.py pending")
    for p in probs:
        print("ERROR", p)
    for w in warns:
        print("warn ", w)
    print(f"{len(E)} entries, {len(links)} links, {len(probs)} errors, {len(warns)} warnings")
    return 1 if probs else 0


def cmd_seed(a, root):
    """Load the general starter library (proof heuristics, pitfalls) once."""
    src = Path(a.file) if a.file else Path(__file__).resolve().parent / "seeds" / "heuristics.jsonl"
    if not src.exists():
        die(f"seed file not found: {src}")
    E, _, _ = entries(kpath(root))
    have = {(e["type"], e.get("name")) for e in E.values()}
    n = 0
    for line in src.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        s = json.loads(line)
        if (s["type"], s["fields"].get("name")) in have:
            continue
        E2, _, _ = entries(kpath(root))
        st.append(kpath(root), {"kind": "entry", "id": next_id(E2, TYPES[s["type"]][0]), "type": s["type"],
                                "fields": s["fields"], "sources": [], "tags": s.get("tags", []), "claim": "",
                                "origin": "seed"})
        n += 1
    print(f"seeded {n} entries from {src.name} (marked as seeds: general heuristics, not tested in this project)")


# ---------------------------------------------------------------- library

def cmd_publish(a, root):
    lib = library_dir(root)
    if not lib:
        die("no library: set $RESEARCH_LIBRARY or `library = \"~/research-library\"` under [knowledge] in policy.toml")
    E, links, _ = entries(kpath(root))
    e = E.get(a.id)
    if not e or e["retired"]:
        die(f"no live kb entry {a.id}")
    C = ledger_claims(root)
    t = trust(e, C)
    if e["type"] == "theorem" and not t.startswith("verified"):
        die(f"{a.id} is '{t}': only theorems verified in the ledger go to the library")
    if e["type"] == "method" and not rel_count(links, a.id, "worked-in"):
        die(f"{a.id} has no worked-in link: publish a method after it has worked at least once")
    proj = root.name
    title = (root / "RESEARCH.md").read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
    LE, _, _ = entries(lib / "entries.jsonl")
    rid = next_id(LE, TYPES[e["type"]][0])
    fields = {k: e[k] for k in TEXT_FIELDS + ("outcome",) if e.get(k)}
    st.append(lib / "entries.jsonl", {"kind": "entry", "id": rid, "type": e["type"], "fields": fields,
                                      "sources": [], "tags": e["tags"], "claim": "", "origin": "library",
                                      "provenance": {"project": proj, "title": title, "entry": a.id,
                                                     "trust": t, "record": method_record(e, links)
                                                     if e["type"] == "method" else ""}})
    print(f"published {a.id} -> library {rid} ({lib})")


def rel_count(links, i, r):
    return sum(1 for l in links if l["from"] == i and l["rel"] == r)


def cmd_library(a, root):
    lib = library_dir(root)
    if not lib:
        die("no library configured")
    probs = st.verify_chain(lib / "entries.jsonl")
    for r in st.read(lib / "entries.jsonl"):
        if r["kind"] == "entry":
            p = r.get("provenance", {})
            print(f"{r['id']} {r['type']}: {r['fields'].get('title') or r['fields'].get('name')}  "
                  f"(from {p.get('project')} {p.get('entry')}, {p.get('trust') or p.get('record')})")
    for p in probs:
        print("ERROR", p)



# ---------------------------------------------------------------- thinking aids

MOVES = [  # the standard ways to change a problem when the direct attack stalls
    ("specialize", "Specialize: the smallest case, a degenerate case, or add a symmetry"),
    ("compute", "Compute examples: compute a batch of small cases exactly and look at the data"),
    ("draw", "Draw it: plot the quantity, sweep a parameter, sketch small configurations (scratch/figures/); record the figure with --artifact and the idea it gave with --origin"),
    ("generalize", "Generalize: a more general statement is sometimes easier to prove (a stronger induction hypothesis)"),
    ("represent", "Change representation: duality, generating functions, another flattening, a geometric or algebraic reformulation"),
    ("analogy", "Analogy: how structurally similar problems in the handbook and the cross-project library were solved (kb.py analogies)"),
    ("weaken", "Weaken the conclusion: first prove a weaker, asymptotic or average-case version"),
    ("strengthen-hyp", "Strengthen the hypotheses: first prove it under an extra assumption, then try to remove it"),
    ("decompose", "Decompose: split into cases or steps and solve the hardest piece first"),
    ("backward", "Work backward: start from the conclusion and ask what is needed to prove it"),
    ("falsify", "Falsify: search seriously for a counterexample; a failed search often shows the shape of the proof"),
]


def cmd_analogies(a, root):
    """Methods, theorems and pitfalls (here and in the library) whose wording matches the problem."""
    E, links, _ = entries(kpath(root))
    C = ledger_claims(root)
    lib = library_dir(root)
    LE = entries(lib / "entries.jsonl")[0] if lib else {}
    prov = {}
    if lib:
        for r in st.read(lib / "entries.jsonl"):
            if r["kind"] == "entry":
                prov[r["id"]] = r.get("provenance", {})
    rows = [h for h in search(root, " ".join(a.words), 40, True)
            if h[1] in ("kb", "library") and h[3] in ("method", "theorem", "pitfall", "case")]
    if not rows:
        print("no analogous entries yet: the handbook grows as you consolidate (kb.py pending)")
        return 0
    for sc, src, i, k, t, b in rows[: a.limit]:
        e = (E if src == "kb" else LE).get(i, {})
        where = f"from project {prov.get(i, {}).get('project')}" if src == "library" else "this project"
        print(f"[{src}] {i} {k}: {t}  ({where})")
        hint = e.get("applies_when") or e.get("when") or e.get("lesson") or e.get("instead") or ""
        if hint:
            print(f"    applies when: {hint[:140]}")
    print("Ask of each: what in my problem plays the role of its objects? which hypothesis would I need, "
          "and does my problem have it? Record a tried analogy as an attempt with --tag move:analogy.")
    return 0


def cmd_stuck(a, root):
    """A structured look at a step that is not moving, ending in a ranked list of next moves."""
    evs = log_events(root)
    sid = a.step
    opened = next((e for e in evs if e["kind"] == "step_open" and e["id"] == sid), None)
    if not opened:
        die(f"no step {sid} in the log")
    rounds = [e for e in evs if e["kind"] == "round_open" and e["id"].startswith(sid + ".")]
    atts = [e for e in evs if e["kind"] == "attempt" and e["id"].startswith(sid + ".")]
    budget = None
    try:
        import tomllib
        budget = tomllib.loads((root / "policy.toml").read_text())["budget"]["rounds_per_step"]
    except Exception:
        pass
    by = {}
    for t in atts:
        by[t["result"]] = by.get(t["result"], 0) + 1
    print(f"{sid}: {opened['goal']}")
    print(f"  rounds {len(rounds)}" + (f" of {budget}" if budget else "") + "; attempts "
          + (", ".join(f"{v} {k}" for k, v in by.items()) or "none"))
    dead = [t for t in atts if t["result"] in ("failed", "partial", "abandoned")]
    if dead:
        print("  What the failures say (read them together: is there one common cause?):")
        for t in dead[-6:]:
            print(f"    {t['id']}: {t['method'][:70]}  why: {t['why'][:90]}")
    used = {tag.split(":", 1)[1] for t in atts for tag in t.get("tags", []) if tag.startswith("move:")}
    E, links, _ = entries(kpath(root))
    tried_here = {l["from"] for l in links if l["to"].startswith(sid + ".")}
    cand = [h for h in search(root, opened["goal"] + " " + " ".join(t["method"] for t in atts[-3:]), 30, True)
            if h[1] in ("kb", "library") and h[3] == "method" and h[2] not in tried_here]
    C = ledger_claims(root)
    open_c = [c for c in C.values() if c["status"] == "open" and c["beliefs"]
              and 0.15 <= c["beliefs"][-1]["p"] <= 0.85]   # only claims we are genuinely unsure of
    open_c.sort(key=lambda c: abs(c["beliefs"][-1]["p"] - 0.5))
    print("  Next moves, in order:")
    n = 0
    if budget and len(rounds) >= budget:
        n += 1
        print(f"   {n}. Over budget: narrow the step (a special case, an extra hypothesis) or close it as "
              "abandoned with a revive-if. Changing RESEARCH.md scope needs the human.")
    if open_c:
        c = open_c[0]
        n += 1
        print(f"   {n}. Test the most uncertain claim cheaply: {c['id']} (p={c['beliefs'][-1]['p']:.2f}) "
              f"{c['statement'][:70]}. Look for a counterexample in small cases first.")
    for key, lab in MOVES:
        if key not in used and n < 6:
            n += 1
            print(f"   {n}. [move:{key}] {lab}")
    for sc, src, i, k, t, b in cand[:3]:
        n += 1
        e = (E.get(i) or {})
        print(f"   {n}. Method {i} {t}" + (f"  ({method_record(e, links)})" if e else " (library)"))
    if used:
        print(f"  Moves already tried in {sid}: {', '.join(sorted(used))}")
    print("  Pick one, say in the round's hypothesis why it beats the others, and tag the attempt move:<name>.")
    return 0


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ad = sub.add_parser("add"); ad.add_argument("type", choices=list(TYPES))
    for f in ("title", "situation", "tried", "outcome", "why", "lesson", "revive-if", "name", "when", "steps",
              "prereq", "pitfalls", "statement", "conclusion", "applies-when", "signals", "instead", "lit",
              "claim", "origin"):
        ad.add_argument("--" + f)
    ad.add_argument("--hyp", action="append"); ad.add_argument("--source", action="append")
    ad.add_argument("--tag", action="append")
    lk = sub.add_parser("link"); lk.add_argument("src"); lk.add_argument("rel"); lk.add_argument("dst")
    lk.add_argument("--note")
    rv = sub.add_parser("revise"); rv.add_argument("id"); rv.add_argument("--set", action="append")
    rv.add_argument("--why")
    rt = sub.add_parser("retire"); rt.add_argument("id"); rt.add_argument("--why", required=True)
    sk = sub.add_parser("skip"); sk.add_argument("target"); sk.add_argument("--why", required=True)
    se = sub.add_parser("search"); se.add_argument("words", nargs="+"); se.add_argument("--limit", type=int, default=20)
    se.add_argument("--global", dest="global_", action="store_true")
    br = sub.add_parser("brief"); br.add_argument("goal", nargs="+"); br.add_argument("--limit", type=int, default=8)
    br.add_argument("--local", action="store_true", help="leave the cross-project library out")
    sub.add_parser("pending"); sub.add_parser("render"); sub.add_parser("check")
    sh = sub.add_parser("show"); sh.add_argument("id")
    sd = sub.add_parser("seed"); sd.add_argument("--file")
    pb = sub.add_parser("publish"); pb.add_argument("id")
    sub.add_parser("library")
    an = sub.add_parser("analogies"); an.add_argument("words", nargs="+"); an.add_argument("--limit", type=int, default=10)
    sk2 = sub.add_parser("stuck"); sk2.add_argument("step")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve() if a.root else st.find_root()
    return {"add": cmd_add, "link": cmd_link, "revise": cmd_revise, "retire": cmd_retire, "skip": cmd_skip,
            "search": cmd_search, "brief": cmd_brief, "pending": cmd_pending,
            "render": lambda a, r: render(r), "check": lambda a, r: check(r), "show": cmd_show,
            "seed": cmd_seed, "publish": cmd_publish, "library": cmd_library,
            "analogies": cmd_analogies, "stuck": cmd_stuck}[a.cmd](a, root)


if __name__ == "__main__":
    sys.exit(main() or 0)
