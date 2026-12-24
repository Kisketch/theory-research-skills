#!/usr/bin/env python3
"""Self-test for the prior-work table (kb.py table) and the new-paper watch (watch.py), offline.
Run: python tests/research-os/test_literature.py"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "research-os"
fails = 0


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


def run(cwd, *args):
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, env=env)
    return r.returncode, r.stdout + r.stderr


ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
 <entry><id>http://arxiv.org/abs/2612.01234v2</id><published>{d1}T10:00:00Z</published>
  <title>A new lower bound for the tensor rank of 3x3 matrix multiplication</title>
  <summary>We prove that the rank of the 3x3 matrix multiplication tensor is at least 20. The proof uses
  substitution. A second sentence. A third sentence that should not be shown.</summary>
  <author><name>A. Author</name></author><author><name>B. Author</name></author></entry>
 <entry><id>http://arxiv.org/abs/2612.09999v1</id><published>{d1}T09:00:00Z</published>
  <title>Graph colouring games</title><summary>Unrelated.</summary><author><name>C. Author</name></author></entry>
 <entry><id>http://arxiv.org/abs/2101.00001v1</id><published>2021-01-01T09:00:00Z</published>
  <title>An old paper</title><summary>Old.</summary><author><name>D. Author</name></author></entry>
</feed>"""

with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "proj"
    run(tmp, SKILL / "scripts/rinit.py", "new", p, "--title", "rank of 3x3 matrix multiplication")
    T = p / "tools/research-os"
    (p / "RESEARCH.md").write_text((p / "RESEARCH.md").read_text() + "\nWe study the tensor rank of 3x3 matrix "
                                   "multiplication and lower bounds by substitution.\n")

    # ------------------------------------------------------------ kb.py table
    nd = p / "methodology/prior/notes"
    (nd / "Smith2021.md").write_text("Problem: rank of the 3x3 tensor\nMethod: substitution | border\n"
                                     "Result: rank >= 19\nAssumptions: any field\nLimits: stops at 19 (paper says)\n"
                                     "Open: is the rank 21 or 22?\n\n# Notes\narXiv:2012.11111\n")
    (nd / "Lee2019.md").write_text("- **Problem:** border rank\n- **Method:** geometry\nResult: border rank >= 17\n")
    rc, out = run(p, T / "kb.py", "table")
    tab = (p / "methodology/prior/TABLE.md")
    txt = tab.read_text() if tab.exists() else ""
    expect("kb.py table writes TABLE.md with one row per note", rc == 0 and "`Smith2021`" in txt and "`Lee2019`" in txt, out + txt)
    expect("bold and bulleted field lines are read too", "border rank >= 17" in txt and "geometry" in txt, txt)
    expect("a | inside a cell is escaped", "substitution \\| border" in txt, txt)
    expect("the open questions the sources name are listed with their source", "is the rank 21 or 22? (`Smith2021`)" in txt, txt)
    expect("notes missing fields are listed", "`Lee2019.md`: no Assumptions, Limits, Open" in txt, txt)
    rc, out = run(p, T / "kb.py", "table", "geometry")
    txt2 = tab.read_text()
    expect("kb.py table <words> keeps only matching notes", "`Lee2019`" in txt2 and "`Smith2021`" not in txt2, txt2)
    expect("the notes README asks for the comparison fields", "Problem:" in (nd / "README.md").read_text())
    expect("plan/questions.md has the questions back to the human",
           "only one result" in (p / "plan/questions.md").read_text())

    # ------------------------------------------------------------ watch.py
    W = T / "watch.py"
    rc, out = run(p, W, "run")
    expect("with no queries in policy.toml the watch does nothing", rc == 2 and "no queries" in out, out)
    import datetime as dt
    d1 = dt.date.today().isoformat()
    oa = {"results": [
        {"id": "https://openalex.org/W1", "doi": "https://doi.org/10.1000/xyz.1", "title": "Same tensor, journal version",
         "publication_date": d1, "authorships": [{"author": {"display_name": "E. Author"}}],
         "abstract_inverted_index": {"We": [0], "bound": [2], "the": [1]}},
        {"id": "https://openalex.org/W2", "doi": None, "title": "Graph colouring games", "publication_date": d1,
         "authorships": [], "abstract_inverted_index": None}]}
    fx = Path(tmp) / "fx.json"
    fx.write_text(json.dumps({"arxiv": [{"query": "matrix multiplication", "xml": ATOM.format(d1=d1)}],
                              "openalex": [{"query": "matrix multiplication", "json": oa}]}))
    rc, out = run(p, W, "run", "--from-file", fx)
    digs = sorted((p / "methodology/prior/watch").glob("*.md"))
    dg = digs[0].read_text() if digs else ""
    expect("a digest is written to methodology/prior/watch/<date>.md", rc == 0 and len(digs) == 1, out)
    expect("it has title, authors, link, the query and the start of the abstract",
           "3x3 matrix multiplication" in dg and "A. Author, B. Author" in dg and "https://arxiv.org/abs/2612.01234" in dg
           and "Found by: \"matrix multiplication\"" in dg and "at least 20" in dg, dg)
    expect("only the first two sentences of an abstract are kept", "should not be shown" not in dg, dg)
    expect("papers older than the window are left out", "An old paper" not in dg, dg)
    i1, i2 = dg.find("3x3 matrix multiplication"), dg.find("Graph colouring games")
    expect("the paper sharing more words with the project comes first", 0 <= i1 < i2, dg)
    expect("OpenAlex abstracts are rebuilt in word order", "We the bound" in dg, dg)
    expect("the digest says it holds leads only", "Leads only" in dg)
    rc, out = run(p, W, "run", "--from-file", fx)
    digs = sorted((p / "methodology/prior/watch").glob("*.md"))
    second = [f for f in digs if f.stem.endswith("-2")]
    expect("a second run leaves out what the first one listed", len(digs) == 2 and second and "Nothing new." in second[0].read_text(), out)
    (nd / "Ng2026.md").write_text("Problem: x\nSee arXiv:2612.09999 and doi 10.1000/xyz.1.\n")
    for f in (p / "methodology/prior/watch").glob("*.md"):
        f.unlink()
    rc, out = run(p, W, "run", "--from-file", fx)
    dg = sorted((p / "methodology/prior/watch").glob("*.md"))[0].read_text()
    expect("papers already in methodology/prior (arXiv id or DOI) are left out",
           "2612.09999" not in dg and "journal version" not in dg and "2612.01234" in dg, dg)
    rc, out = run(p, W, "list")
    expect("watch.py list counts the papers per digest", "paper(s)" in out, out)

print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
