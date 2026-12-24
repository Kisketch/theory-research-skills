#!/usr/bin/env python3
"""New-paper watch: list papers that appeared since the last run on the project's topics.

    watch.py run [--days 7] [--dry-run]      # query arXiv and OpenAlex with policy.toml [watch]
    watch.py run --from-file results.json   # use saved API answers instead (tests, offline work)
    watch.py list                           # the digests written so far

Each run writes methodology/prior/watch/<date>.md: title, authors, date, link, the start of the abstract,
which query found it, and how many words it shares with RESEARCH.md and plan/plan.md (a rough sign of
relevance, nothing more). Papers already seen in an earlier digest, or already in methodology/prior, are left
out. Only the query words in policy.toml leave the computer; nothing else from the project is sent.

A digest is a list of leads. Reading a paper and writing its note (methodology/prior/notes/, with the
comparison fields of references/knowledge.md §8) is still the reader subagent's job, and a paper is used in a
proof only after its statement is read in the original.

To run it on a schedule, use a Claude Code routine, a Codex automation or cron with this command; the
schedule is outside the skill (references/knowledge.md §8).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import tomllib
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ATOM = "{http://www.w3.org/2005/Atom}"
UA = "research-os-watch/1.0"
STOP = set("the a an of and or in on for to with by from is are be we this that our its as at via into new "
           "using under over between any all some these those which such than then also".split())


def find_root(start: Path) -> Path:
    for d in (start, *start.parents):
        if (d / "RESEARCH.md").exists():
            return d
    sys.exit("watch: run it inside a research-os project (no RESEARCH.md found)")


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z0-9-]{2,}", text.lower()) if w not in STOP}


def get(url: str, timeout=30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def arxiv_query(q: str, cats: list[str], authors: list[str], n: int) -> str:
    parts = []
    if q:
        parts.append(f'all:"{q}"' if " " in q else f"all:{q}")
    if authors:
        parts.append("(" + " OR ".join(f'au:"{a}"' for a in authors) + ")")
    if cats:
        parts.append("(" + " OR ".join(f"cat:{c}" for c in cats) + ")")
    sq = " AND ".join(parts)
    return ("https://export.arxiv.org/api/query?" + urllib.parse.urlencode(
        {"search_query": sq, "sortBy": "submittedDate", "sortOrder": "descending", "max_results": n}))


def parse_arxiv(xml: bytes, query: str) -> list[dict]:
    out = []
    root = ET.fromstring(xml)
    for e in root.findall(f"{ATOM}entry"):
        aid = (e.findtext(f"{ATOM}id") or "").rsplit("/abs/", 1)[-1]
        out.append({"id": "arXiv:" + re.sub(r"v\d+$", "", aid), "title": " ".join((e.findtext(f"{ATOM}title") or "").split()),
                    "authors": [a.findtext(f"{ATOM}name") or "" for a in e.findall(f"{ATOM}author")],
                    "date": (e.findtext(f"{ATOM}published") or "")[:10],
                    "link": f"https://arxiv.org/abs/{re.sub(r'v[0-9]+$', '', aid)}",
                    "abstract": " ".join((e.findtext(f"{ATOM}summary") or "").split()), "query": query, "source": "arXiv"})
    return out


def openalex_url(q: str, since: str, n: int) -> str:
    return "https://api.openalex.org/works?" + urllib.parse.urlencode(
        {"search": q, "filter": f"from_publication_date:{since}", "sort": "publication_date:desc", "per-page": n})


def parse_openalex(data: bytes, query: str) -> list[dict]:
    out = []
    for w in json.loads(data).get("results", []):
        inv = w.get("abstract_inverted_index") or {}
        pos = sorted((i, t) for t, idx in inv.items() for i in idx)
        doi = (w.get("doi") or "").replace("https://doi.org/", "")
        arx = next((x for x in [((w.get("ids") or {}).get("arxiv") or "")] if x), "")
        out.append({"id": ("doi:" + doi.lower()) if doi else (w.get("id") or ""), "title": w.get("title") or "",
                    "authors": [(a.get("author") or {}).get("display_name", "") for a in w.get("authorships", [])],
                    "date": w.get("publication_date") or "", "link": w.get("doi") or arx or w.get("id") or "",
                    "abstract": " ".join(t for _, t in pos), "query": query, "source": "OpenAlex"})
    return out


def first_sentences(text: str, n=2, cap=400) -> str:
    s = " ".join(re.split(r"(?<=[.!?])\s+", text.strip())[:n])
    return s if len(s) <= cap else s[:cap].rsplit(" ", 1)[0] + " ..."


def seen_ids(wdir: Path, root: Path) -> set[str]:
    ids = set()
    for f in wdir.glob("*.md"):
        ids |= set(re.findall(r"<!-- id: (\S+) -->", f.read_text(encoding="utf-8")))
    notes = root / "methodology" / "prior"
    for f in notes.rglob("*.md") if notes.exists() else []:
        if f.parent.name == "watch":
            continue
        t = f.read_text(encoding="utf-8", errors="replace").lower()
        ids |= {"arxiv:" + m for m in re.findall(r"arxiv[:/ ]+(\d{4}\.\d{4,5})", t)}
        ids |= {"doi:" + m.rstrip(".,)") for m in re.findall(r"\b(10\.\d{4,9}/\S+)", t)}
    return {i.lower() for i in ids}


def cmd_run(a) -> int:
    root = find_root(Path.cwd().resolve())
    pol = tomllib.loads((root / "policy.toml").read_text(encoding="utf-8")).get("watch", {}) \
        if (root / "policy.toml").exists() else {}
    queries, cats, authors = pol.get("queries", []), pol.get("arxiv_categories", []), pol.get("authors", [])
    if not (queries or authors) and not a.from_file:
        print("watch: no queries or authors in policy.toml [watch]; add the topic words first (the human's choice)")
        return 2
    wdir = root / "methodology" / "prior" / "watch"
    state = wdir / ".last_run"
    since = (dt.date.today() - dt.timedelta(days=a.days or pol.get("days", 7))).isoformat()
    if state.exists() and not a.days:
        since = state.read_text().strip() or since
    n = int(pol.get("max_per_query", 25))
    sources = pol.get("sources", ["arxiv", "openalex"])
    items, errors = [], []
    if a.from_file:
        saved = json.loads(Path(a.from_file).read_text(encoding="utf-8"))
        for blob in saved.get("arxiv", []):
            items += parse_arxiv(blob["xml"].encode(), blob["query"])
        for blob in saved.get("openalex", []):
            items += parse_openalex(json.dumps(blob["json"]).encode(), blob["query"])
    else:
        for q in queries or [""]:
            if "arxiv" in sources:
                try:
                    items += parse_arxiv(get(arxiv_query(q, cats, authors, n)), q or "authors")
                except Exception as e:  # noqa: BLE001
                    errors.append(f"arXiv \"{q}\": {e}")
            if "openalex" in sources and q:
                try:
                    items += parse_openalex(get(openalex_url(q, since, n)), q)
                except Exception as e:  # noqa: BLE001
                    errors.append(f"OpenAlex \"{q}\": {e}")
    seen = seen_ids(wdir, root)
    ctx = ""
    for f in ("RESEARCH.md", "plan/plan.md"):
        if (root / f).exists():
            ctx += (root / f).read_text(encoding="utf-8", errors="replace")
    cw = words(ctx)
    new, ids = [], set()
    for it in items:
        key = it["id"].lower()
        if not it["title"] or key in seen or key in ids or (it["date"] and it["date"] < since):
            continue
        ids.add(key)
        it["overlap"] = len(words(it["title"] + " " + it["abstract"]) & cw)
        new.append(it)
    new.sort(key=lambda x: x["date"], reverse=True)            # newest first ...
    new.sort(key=lambda x: x["overlap"], reverse=True)         # ... within the same overlap
    today = dt.date.today().isoformat()
    L = [f"# New papers since {since} (watch run {today})", "",
         "Leads only: the overlap count is shared words with RESEARCH.md and the plan, not a judgement. A paper is "
         "used only after its statement is read in the original and noted in methodology/prior/notes/.", ""]
    for it in new:
        au = ", ".join(it["authors"][:4]) + (" et al." if len(it["authors"]) > 4 else "")
        L += [f"## {it['title']}", f"<!-- id: {it['id'].lower()} -->",
              f"- {au}; {it['date']}; {it['source']}; {it['link']}",
              f"- Found by: \"{it['query']}\"; shared words with the project: {it['overlap']}",
              f"- Abstract (start): {first_sentences(it['abstract'])}", ""]
    if errors:
        L += ["## Not reached", ""] + [f"- {e}" for e in errors] + [""]
    if not new:
        L += ["Nothing new.", ""]
    if a.dry_run:
        print("\n".join(L))
        return 0
    wdir.mkdir(parents=True, exist_ok=True)
    out = wdir / f"{today}.md"
    k = 2
    while out.exists():
        out, k = wdir / f"{today}-{k}.md", k + 1
    out.write_text("\n".join(L), encoding="utf-8")
    if not errors:
        state.write_text(today + "\n")
    print(f"watch: {len(new)} new paper(s), {len(items) - len(new)} already seen or older; "
          f"{out.relative_to(root)}" + (f"; {len(errors)} source(s) not reached" if errors else ""))
    return 0 if not errors or new else 1


def cmd_list(a) -> int:
    root = find_root(Path.cwd().resolve())
    wdir = root / "methodology" / "prior" / "watch"
    fs = sorted(wdir.glob("*.md")) if wdir.exists() else []
    for f in fs:
        print(f"{f.name}: {f.read_text(encoding='utf-8').count('<!-- id:')} paper(s)")
    if not fs:
        print("no watch digests yet")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--days", type=int)
    r.add_argument("--from-file")
    r.add_argument("--dry-run", action="store_true")
    sub.add_parser("list")
    a = ap.parse_args(argv)
    return {"run": cmd_run, "list": cmd_list}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
