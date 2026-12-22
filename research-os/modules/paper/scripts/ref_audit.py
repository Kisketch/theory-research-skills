#!/usr/bin/env python3
"""Check that every reference in a paper exists, is cited, and is cited for what it actually proves.

AI-written papers invent authors and titles, cite a result that was only announced as if it were proved,
and copy formulas wrongly. This script finds the first two kinds of error; the third is caught by
`ledger.py add --type literature --spot ...` in a research-os project.

    ref_audit.py check paper/main.tex [--records paper/refs-verified.json] [--project .] [--online]
    ref_audit.py record KEY --title "..." --first-author Surname --year 2003 --id doi:10.xxxx/... \
                 --by crossref|arxiv|openalex|publisher|semantic-scholar [--records ...] [--tex paper/main.tex]
    ref_audit.py list paper/main.tex           # the entries, with what was found in each

`record` stores what a lookup tool returned for an entry (any tool: Crossref, arXiv, OpenAlex, a reference
lookup MCP server, the publisher's page) and compares it with the entry in the paper: title, first author
and year must agree. `check` reports:

  R1  entry has no identifier (DOI, arXiv id, ISBN or publisher URL)
  R2  entry not verified (no record), or the record does not match the entry (title, first author, year)
  R3  entry looks invented or damaged: placeholder authors, "et al." without a first author, HTML entities
      (&amp;), replacement characters or mojibake (Ã©, â€™)
  R4  cited key with no entry; entry never cited (Annals: every entry must be cited)
  R5  (with --project) a sentence says a cited work proved something, but the ledger has no literature
      claim with that bibliography key, or its standing is not peer-reviewed or formalized and the
      sentence does not say "announced", "claimed", "preprint", "conditional" or "assuming"

Exit code 1 when anything is reported. --online asks Crossref for entries with a DOI (no key needed); if the
network is closed, verify with any other tool and use `record`.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

PROOF_VERBS = re.compile(r"\b(proved|proves|proven|showed|shows|shown|established|establishes|theorem of|"
                         r"result of|bound of|lower bound|upper bound|it is known)\b", re.I)
HEDGES = re.compile(r"\b(announced|claimed|claims|preprint|conditional|assuming|conjectured|unpublished|"
                    r"has announced)\b", re.I)
PLACEHOLDER = re.compile(r"\b(anonymous|unknown author|todo|tbd|xxx|author name|lastname|firstname|et al\.?\s*$)",
                         re.I)
MOJIBAKE = re.compile(r"(\ufffd|Ã[\u0080-\u00bf©¨§¶¼½¾]|â€[™œ\u009d\u0093\u0094˜]|&amp;|&lt;|&gt;|&quot;)")


def strip_comments(t):
    return re.sub(r"(?<!\\)%.*", "", t)


def read_tex(path: Path, depth=0):
    t = strip_comments(path.read_text(encoding="utf-8", errors="replace"))
    if depth < 3:
        def inc(m):
            q = path.parent / m.group(2)
            q = q if q.suffix else q.with_suffix(".tex")
            return read_tex(q, depth + 1) if q.exists() else ""
        t = re.sub(r"\\(input|include)\{([^}]+)\}", inc, t)
    return t


ACCENT = re.compile(r"\\[\"'`^~=.Hvcuk]\s*\{?\s*([A-Za-z])\}?|\{\\([oOlLij])\}|\\(ss|ae|AE|oe|OE|o|O|l|L)\b")


def detex(s):
    return ACCENT.sub(lambda m: m.group(1) or m.group(2) or m.group(3), s)


def braced_after(s, i):
    """s[i] == '{': the balanced content."""
    d, j = 0, i
    while j < len(s):
        d += {"{": 1, "}": -1}.get(s[j], 0)
        if d == 0:
            return s[i + 1:j]
        j += 1
    return s[i + 1:]


def norm(s):
    s = unicodedata.normalize("NFKD", detex(s))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\\[a-zA-Z]+|[{}\\$'`\"~^]", " ", s)
    return re.findall(r"[a-z0-9]+", s.lower())


def similar(a, b):
    A, B = set(norm(a)), set(norm(b))
    return len(A & B) / max(1, len(A | B))


def parse_bib(text):
    out = {}
    for m in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", text):
        start, depth, i = m.end(), 1, m.end()
        while i < len(text) and depth:
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        body = text[start:i - 1]
        fields = {}
        for f in re.finditer(r"(\w+)\s*=\s*", body):
            j = f.end()
            if j < len(body) and body[j] in "{\"":
                close, d, k = ("}" if body[j] == "{" else "\""), 0, j
                while k < len(body):
                    if body[k] == "{":
                        d += 1
                    elif body[k] == "}":
                        d -= 1
                    if (close == "}" and d == 0 and k > j) or (close == "\"" and body[k] == "\"" and k > j):
                        break
                    k += 1
                fields[f.group(1).lower()] = body[j + 1:k].strip()
            else:
                v = re.match(r"[^,\n]+", body[j:])
                fields[f.group(1).lower()] = v.group(0).strip() if v else ""
        out[m.group(2)] = {"type": m.group(1).lower(), **fields, "raw": body}
    return out


def parse_thebib(text):
    out = {}
    m = re.search(r"\\begin\{thebibliography\}.*?\n(.*?)\\end\{thebibliography\}", text, re.S)
    if not m:
        return out
    items = re.split(r"\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}", m.group(1))
    for key, body in zip(items[1::2], items[2::2]):
        body = " ".join(body.split())
        tm = re.search(r"\\(emph|textit)\{", body)
        title_s = braced_after(body, tm.end() - 1) if tm else (re.search(r"``([^']*)''", body) or [None, ""])[1]
        year = re.search(r"\((1[89]\d\d|20\d\d)\)|\b(1[89]\d\d|20\d\d)\b", body)
        author = body.split(",")[0]
        out[key] = {"type": "bibitem", "title": title_s,
                    "author": author, "year": next((g for g in (year.groups() if year else []) if g), ""),
                    "raw": body}
    return out


def identifiers(e):
    raw = e.get("raw", "")
    ids = []
    if e.get("doi") or re.search(r"\b10\.\d{4,9}/\S+", raw):
        d = e.get("doi") or re.search(r"\b10\.\d{4,9}/[^\s,}]+", raw).group(0)
        ids.append("doi:" + d.rstrip("."))
    a = e.get("eprint") or (re.search(r"arXiv[:\s]*([0-9]{4}\.[0-9]{4,5}|[a-z\-]+/\d{7})", raw, re.I) or [None, None])[1]
    if a:
        ids.append("arxiv:" + a)
    if e.get("isbn"):
        ids.append("isbn:" + e["isbn"])
    if e.get("url") or re.search(r"https?://", raw):
        ids.append("url")
    return ids


def first_author(e):
    a = re.sub(r"[{}]", "", detex(e.get("author", "")))
    first = re.split(r"\s+and\s+|,\s*(?=[A-Z][a-z])|;", a)[0] if a else ""
    if "," in first and e.get("type") != "bibitem":
        return first.split(",")[0].strip()
    toks = [t for t in re.split(r"[\s~]+", first.replace(".", ". ")) if t and not re.match(r"^[A-Z]\.?$|^\\", t)]
    return toks[-1] if toks else ""


def load_entries(tex_path: Path, tex: str):
    entries = {}
    for m in re.finditer(r"\\bibliography\{([^}]+)\}|\\addbibresource\{([^}]+)\}", tex):
        for name in (m.group(1) or m.group(2)).split(","):
            p = tex_path.parent / name.strip()
            p = p if p.suffix else p.with_suffix(".bib")
            if p.exists():
                entries.update(parse_bib(p.read_text(encoding="utf-8", errors="replace")))
    entries.update(parse_thebib(tex))
    return entries


def cites(tex):
    out = []
    for m in re.finditer(r"\\(?:cite|citet|citep|citeauthor|parencite|textcite)\*?(?:\[[^\]]*\]){0,2}\{([^}]+)\}", tex):
        for k in m.group(1).split(","):
            out.append((k.strip(), m.start()))
    return out


def records_path(a, tex_path):
    return Path(a.records) if getattr(a, "records", None) else tex_path.parent / "refs-verified.json"


def load_records(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def compare(entry, rec):
    probs = []
    if entry.get("title") and similar(entry["title"], rec["title"]) < 0.7:
        probs.append(f"title differs (paper: {entry['title'][:60]!r}; found: {rec['title'][:60]!r})")
    fa = first_author(entry)
    if fa and norm(fa) and norm(rec["first_author"]) and norm(fa)[-1] != norm(rec["first_author"])[-1]:
        probs.append(f"first author differs (paper: {fa!r}; found: {rec['first_author']!r})")
    if entry.get("year") and rec.get("year") and str(entry["year"])[:4] != str(rec["year"])[:4]:
        probs.append(f"year differs (paper: {entry['year']}; found: {rec['year']})")
    return probs


def online_lookup(doi):
    import urllib.request
    url = "https://api.crossref.org/works/" + doi
    req = urllib.request.Request(url, headers={"User-Agent": "ref_audit/1.0 (research-os skill)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        msg = json.load(r)["message"]
    au = (msg.get("author") or [{}])[0]
    year = (msg.get("issued", {}).get("date-parts") or [[None]])[0][0]
    return {"title": (msg.get("title") or [""])[0], "first_author": au.get("family", ""), "year": year,
            "id": "doi:" + doi, "by": "crossref"}


def ledger_literature(project: Path):
    sys.path.insert(0, str(project / "tools" / "research-os"))
    try:
        import ledger  # type: ignore
    except ImportError:
        sys.exit(f"ref_audit: no research-os tools under {project}/tools/research-os")
    C = ledger.claims(project)
    pol = ledger.policy(project).get("literature", {}).get("accept_standing", ["peer-reviewed", "formalized"])
    return {c["ref_key"]: c for c in C.values() if c["type"] == "literature" and c.get("ref_key")}, pol


def sentence_around(tex, pos):
    start = max(tex.rfind(". ", 0, pos), tex.rfind("\n\n", 0, pos)) + 1
    end_candidates = [i for i in (tex.find(". ", pos), tex.find("\n\n", pos)) if i != -1]
    end = min(end_candidates) if end_candidates else len(tex)
    return " ".join(tex[start:end + 1].split())


def cmd_check(a):
    tex_path = Path(a.tex)
    tex = read_tex(tex_path)
    entries = load_entries(tex_path, tex)
    recs = load_records(records_path(a, tex_path))
    findings = []
    cited = cites(tex)
    keys = {k for k, _ in cited}
    for k in sorted(keys - set(entries)):
        findings.append(("R4", k, "cited but has no bibliography entry"))
    for k in sorted(set(entries) - keys):
        findings.append(("R4", k, "in the bibliography but never cited"))
    for k, e in entries.items():
        ids = identifiers(e)
        if not ids:
            findings.append(("R1", k, "no DOI, arXiv id, ISBN or URL: add one, or it cannot be checked"))
        text = " ".join(str(e.get(f, "")) for f in ("author", "title", "journal", "raw"))
        if PLACEHOLDER.search(e.get("author", "")) or not first_author(e):
            findings.append(("R3", k, f"author field looks like a placeholder: {e.get('author', '')[:60]!r}"))
        bad = MOJIBAKE.search(text)
        if bad:
            findings.append(("R3", k, f"damaged characters {bad.group(0)!r}: retype the entry from the source"))
        rec = recs.get(k)
        if rec is None and a.online:
            doi = next((i[4:] for i in ids if i.startswith("doi:")), None)
            if doi:
                try:
                    rec = online_lookup(doi)
                    rec["status"] = "verified" if not compare(e, rec) else "mismatch"
                    recs[k] = rec
                except Exception as ex:  # noqa: BLE001
                    findings.append(("R2", k, f"online lookup failed ({type(ex).__name__}); verify with another tool and run `record`"))
                    continue
        if rec is None:
            findings.append(("R2", k, "not verified: look it up (Crossref, arXiv, OpenAlex, the publisher) and run `record`"))
        else:
            probs = compare(e, rec)
            if probs:
                findings.append(("R2", k, "does not match what " + rec.get("by", "the lookup") + " found: " + "; ".join(probs)))
    if a.online:
        records_path(a, tex_path).write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
    if a.project:
        lit, accept = ledger_literature(Path(a.project).resolve())
        seen = set()
        for k, pos in cited:
            s = sentence_around(tex, pos)
            if (k, s) in seen or not PROOF_VERBS.search(s):
                continue
            seen.add((k, s))
            c = lit.get(k)
            if c is None:
                findings.append(("R5", k, f"cited as proving something, but no literature claim in the ledger has "
                                          f"--ref-key {k}: record what it proves (ledger.py add --type literature) "
                                          f"[{s[:90]}...]"))
            elif c.get("standing") not in accept and not HEDGES.search(re.sub(r"\\\w+\*?(\[[^\]]*\])*\{[^}]*\}", " ", s)):
                findings.append(("R5", k, f"{c['id']} is only {c.get('standing')}, but the sentence presents it as "
                                          f"proved: say 'announced'/'claimed' or 'assuming', or cite a proof "
                                          f"[{s[:90]}...]"))
            elif c["status"] != "verified" and c.get("standing") in accept:
                findings.append(("R5", k, f"{c['id']} is not yet verified in the ledger (source-read and "
                                          "reference-check)"))
    for code, k, msg in findings:
        print(f"{code} {k}: {msg}")
    print(f"ref_audit: {len(entries)} entries, {len(keys)} cited keys, {len(findings)} finding(s)")
    return 1 if findings else 0


def cmd_record(a):
    p = Path(a.records) if a.records else (Path(a.tex).parent / "refs-verified.json" if a.tex else
                                           Path("refs-verified.json"))
    recs = load_records(p)
    rec = {"title": a.title, "first_author": a.first_author, "year": a.year, "id": a.id, "by": a.by}
    status = "recorded"
    if a.tex:
        tex_path = Path(a.tex)
        entries = load_entries(tex_path, read_tex(tex_path))
        e = entries.get(a.key)
        if e is None:
            sys.exit(f"ref_audit: no entry {a.key} in {a.tex}")
        probs = compare(e, rec)
        status = "mismatch" if probs else "verified"
        for pr in probs:
            print(f"MISMATCH {a.key}: {pr}")
    rec["status"] = status
    recs[a.key] = rec
    p.write_text(json.dumps(recs, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{a.key}: {status} ({a.by})")
    return 1 if status == "mismatch" else 0


def cmd_list(a):
    tex_path = Path(a.tex)
    tex = read_tex(tex_path)
    for k, e in load_entries(tex_path, tex).items():
        print(f"{k}: {first_author(e)!r}, {e.get('year', '')}, {e.get('title', '')[:70]!r}, ids={identifiers(e)}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("tex"); c.add_argument("--records"); c.add_argument("--project")
    c.add_argument("--online", action="store_true")
    r = sub.add_parser("record"); r.add_argument("key"); r.add_argument("--title", required=True)
    r.add_argument("--first-author", required=True); r.add_argument("--year", required=True)
    r.add_argument("--id", required=True); r.add_argument("--by", required=True)
    r.add_argument("--records"); r.add_argument("--tex")
    li = sub.add_parser("list"); li.add_argument("tex")
    a = ap.parse_args(argv)
    return {"check": cmd_check, "record": cmd_record, "list": cmd_list}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
