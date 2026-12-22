#!/usr/bin/env python3
"""Check a submission package the way an editor or a referee will meet it: unpacked, in a clean folder.

    package_check.py paper-package.tar.gz [--build] [--codenames REGEX] [--allow-version v2.3]
    package_check.py paper/ [--build]
    package_check.py specimens/ --no-ai-statement "style specimens, not a submission"   (skips K9, says why)

The package (a .tar.gz, .tgz, .zip or a folder) is copied into an empty temporary folder, so that nothing
from the author's working tree can hide a missing file. Then:

  K1  build: every Lean `import` resolves to a file inside the package or to a library the lakefile
      requires; with --build, the LaTeX main file is compiled (pdflatex, twice) and `lake build` is run
      when a lakefile is present
  K2  internal code names and process labels that must not reach a reader (Wave, Strike, Team 3, RT5-P0,
      round ids such as S03.R02, TODO/FIXME), plus anything matching --codenames
  K3  private or local links: Google Drive or Docs, Dropbox, OneDrive, SharePoint, Notion, Slack, localhost,
      file://, home-folder paths
  K4  broken text: invalid UTF-8, replacement characters, mojibake (Ã©, â€™), HTML entities in LaTeX
  K5  version drift: more than one version string in one document, or a version in a file name that the
      file's own header contradicts
  K6  section order: numbered headings that go backwards (section 7 before section 5)
  K7  unfinished Lean: sorry, admit, or `axiom` declarations in a .lean file
  K8  checksums: if the package or its folder carries a SHA256SUMS / *.sha256 file, every listed file
      must match it
  K9  AI use: a paper (a .tex file with \\documentclass) carries a statement on the use of AI tools, and its
      template placeholder has been replaced. Most venues require one; it also keeps the record honest.
  K10 copied literature: files from the project's methodology/prior/ (statements quoted from other people's
      papers) do not belong in a submission or a public package

Exit code 1 when anything is found, 0 when the package is clean.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

AI_STATEMENT = re.compile(r"(use of (generative |artificial intelligence |AI )?(AI|artificial intelligence|language model)"
                          r"|AI[- ](tools?|assistance|use|statement|disclosure)|generative AI|large language model"
                          r"|language models?|\bLLMs?\b|no AI tools)", re.I)
AI_PLACEHOLDER = re.compile(r"<Describe which AI tools")
TEXT_EXT = {".tex", ".bib", ".md", ".txt", ".lean", ".py", ".toml", ".cls", ".sty", ".bbl"}
READER_EXT = {".tex", ".bib", ".md", ".txt", ".bbl"}
CODENAMES = re.compile(r"\b(Wave[ _-]?\d+|Strike[ _-]?\w*|Team[ _-]?\d+|RT\d+[-_]P\d+(-\d+)?|P[0-2][ -]level|"
                       r"S\d{2}\.R\d{2}(\.A\d+)?|R\d{2}[-_ ]\w+|TODO|FIXME|XXX|internal only|do not distribute)\b")
PRIVATE = re.compile(r"(drive\.google\.com|docs\.google\.com|dropbox\.com|1drv\.ms|onedrive\.live\.com|"
                     r"sharepoint\.com|notion\.so|slack\.com|localhost|127\.0\.0\.1|file://|/home/\w+|/Users/\w+|"
                     r"[A-Z]:\\\\Users)", re.I)
MOJIBAKE = re.compile(r"(\ufffd|Ã[\u0080-\u00bf©¨§¶¼½¾]|â€[™œ\u009d\u0093\u0094˜]|&amp;|&lt;|&gt;)")
VERSION = re.compile(r"(?<![\w.])[vV](\d+(?:\.\d+){0,3})(?!\w)(?!\.\d)")
LEAN_EXTERNAL = {"Mathlib", "Std", "Lean", "Init", "Batteries", "Aesop", "Qq", "ProofWidgets", "Plausible",
                 "ImportGraph", "LeanSearchClient", "Lake"}


def unpack(src: Path, dest: Path):
    if src.is_dir():
        shutil.copytree(src, dest / src.name, ignore=shutil.ignore_patterns(".git", ".lake", "__pycache__"))
        return dest / src.name
    if tarfile.is_tarfile(src):
        with tarfile.open(src) as t:
            t.extractall(dest, filter="data")
    elif zipfile.is_zipfile(src):
        with zipfile.ZipFile(src) as z:
            z.extractall(dest)
    else:
        sys.exit(f"package_check: {src} is not a folder, tar or zip archive")
    kids = [p for p in dest.iterdir()]
    return kids[0] if len(kids) == 1 and kids[0].is_dir() else dest


def text_files(root):
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix.lower() in TEXT_EXT and ".lake" not in p.parts:
            yield p


def read(p):
    raw = p.read_bytes()
    try:
        return raw.decode("utf-8"), None
    except UnicodeDecodeError as e:
        return raw.decode("utf-8", errors="replace"), f"invalid UTF-8 at byte {e.start}"


def lean_requires(root):
    req = set()
    for lf in list(root.rglob("lakefile.lean")) + list(root.rglob("lakefile.toml")):
        t = lf.read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r'require\s+"?([\w-]+)"?|name\s*=\s*"([\w-]+)"', t):
            name = m.group(1) or m.group(2)
            req.add(name[0].upper() + name[1:] if name.islower() else name)
    return req


def lean_modules(root):
    mods = {}
    for p in root.rglob("*.lean"):
        if ".lake" in p.parts or p.name.startswith("lakefile"):
            continue
        for base in [root] + [lf.parent for lf in root.rglob("lakefile.*")]:
            try:
                rel = p.relative_to(base).with_suffix("")
            except ValueError:
                continue
            mods[".".join(rel.parts)] = p
    return mods


def check(pkg: Path, a):
    findings = []
    add = lambda code, where, msg: findings.append((code, where, msg))
    rel = lambda p: str(p.relative_to(pkg))
    extra = re.compile(a.codenames) if a.codenames else None
    # K1 imports
    mods = lean_modules(pkg)
    allowed = LEAN_EXTERNAL | lean_requires(pkg)
    for p in pkg.rglob("*.lean"):
        if ".lake" in p.parts or p.name.startswith("lakefile"):
            continue
        t, _ = read(p)
        for m in re.finditer(r"^[ \t]*import[ \t]+([\w.]+(?:[ \t]+[\w.]+)*)", t, re.M):
            for mod in m.group(1).split():
                top = mod.split(".")[0]
                if top in allowed or mod in mods or any(k.endswith("." + mod) for k in mods):
                    continue
                add("K1", rel(p), f"imports {mod}, which is neither a file in the package nor a required library: "
                                  "the build will fail on a clean machine")
    for p in text_files(pkg):
        t, bad = read(p)
        r = rel(p)
        is_reader = p.suffix.lower() in READER_EXT
        if bad:
            add("K4", r, bad)
        if is_reader:
            lines = t.splitlines()
            hits = [(i + 1, m.group(0)) for i, ln in enumerate(lines) for m in CODENAMES.finditer(ln)]
            if extra:
                hits += [(i + 1, m.group(0)) for i, ln in enumerate(lines) for m in extra.finditer(ln)]
            if hits:
                sample = ", ".join(f"{w!r} (line {n})" for n, w in hits[:4])
                add("K2", r, f"{len(hits)} internal label(s): {sample}. Use standard names and section numbers")
            ph = [(i + 1, m.group(0)) for i, ln in enumerate(lines) for m in PRIVATE.finditer(ln)]
            if ph:
                add("K3", r, f"{len(ph)} private or local link(s): " + ", ".join(f"{w!r} (line {n})" for n, w in ph[:3])
                    + ". Cite a public repository or archive (with a DOI) instead")
            mj = [(i + 1, m.group(0)) for i, ln in enumerate(lines) for m in MOJIBAKE.finditer(ln)]
            if mj and p.suffix.lower() in (".tex", ".bib", ".md", ".txt"):
                add("K4", r, f"{len(mj)} damaged character sequence(s), first {mj[0][1]!r} on line {mj[0][0]}")
            vers = sorted({m.group(1) for m in VERSION.finditer(t)} - set(a.allow_version or []))
            if len(vers) > 1:
                add("K5", r, f"several versions in one document: {', '.join('v' + v for v in vers[:6])}. "
                             "One document, one version; move the history to a changelog")
            fv = VERSION.search(p.stem.replace("_", " ").replace("-", " "))
            if fv and vers and fv.group(1) not in vers:
                add("K5", r, f"the file name says v{fv.group(1)}, its text says {', '.join('v' + v for v in vers[:3])}")
            nums = []
            for ln in lines:
                m = (re.match(r"^\s*#{1,3}\s*(?:Chapter|Section|§)?\s*(\d+)[.)\s]", ln) or
                     re.match(r"^\s*\\(?:section|chapter)\*\{\s*(\d+)[.\s]", ln) or
                     re.match(r"^\s*(?:Chapter|CHAPTER)\s+(\d+)\b", ln))
                if m:
                    nums.append(int(m.group(1)))
            back = [(x, y) for x, y in zip(nums, nums[1:]) if y < x]
            if back:
                add("K6", r, f"numbered headings go backwards: {back[0][0]} is followed by {back[0][1]}")
        if p.suffix == ".lean":
            code = re.sub(r"/-.*?-/|--[^\n]*", "", t, flags=re.S)
            for kw in ("sorry", "admit"):
                n = len(re.findall(rf"\b{kw}\b", code))
                if n:
                    add("K7", r, f"{n} {kw}: an unfinished proof in the package. Finish it or move the file out "
                                 "of the package")
            ax = re.findall(r"^\s*axiom\s+(\w+)", code, re.M)
            if ax:
                add("K7", r, f"declares axiom(s) {', '.join(ax[:4])}: a proof that rests on an axiom of your own is "
                             "not a proof (lean_audit.py verify refuses it)")
    # K8 checksums
    for sums in list(pkg.rglob("SHA256SUMS*")) + list(pkg.rglob("*.sha256")) + [Path(str(a.package) + ".sha256")]:
        if not sums.exists() or not sums.is_file():
            continue
        for ln in sums.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"^([0-9a-f]{64})\s+\*?(.+)$", ln.strip())
            if not m:
                continue
            target = (sums.parent / m.group(2)) if sums.parent != Path(a.package).parent else Path(a.package).parent / m.group(2)
            if not target.exists():
                cand = pkg / m.group(2)
                target = cand if cand.exists() else target
            if not target.exists():
                add("K8", sums.name, f"lists {m.group(2)}, which is not there")
                continue
            h = hashlib.sha256(target.read_bytes()).hexdigest()
            if h != m.group(1):
                add("K8", sums.name, f"{m.group(2)}: SHA-256 is {h[:16]}..., the file says {m.group(1)[:16]}...")
    # K10 quoted prior work
    prior = sorted({rel(q) for q in pkg.rglob("*") if q.is_file() and "prior" in q.parts
                    and ("methodology" in q.parts or "notes" in q.parts)})
    if prior:
        add("K10", prior[0], f"{len(prior)} file(s) from methodology/prior/ (quotations from other people's work): "
                             "leave them out of the package; cite the sources in the paper instead")
    # K9 statement on AI use
    texs = {p: read(p)[0] for p in pkg.rglob("*.tex")}
    mains = [p for p, t in texs.items() if re.search(r"\\documentclass", t)]
    if mains and not a.no_ai_statement:
        body = "\n".join(re.sub(r"(?<!\\)%[^\n]*", "", t) for t in texs.values())
        if AI_PLACEHOLDER.search(body):
            add("K9", rel(mains[0]), "the statement on AI use still holds the template text in angle brackets: "
                                     "write what was used, for what, and how it was checked")
        elif not AI_STATEMENT.search(body):
            add("K9", rel(mains[0]), "no statement on the use of AI tools. Add one (the paper templates have a "
                                     "section for it) that follows the venue's rules in RESEARCH.md")
    # K1 build
    if a.build:
        mains = [p for p in pkg.rglob("*.tex") if re.search(r"\\documentclass", read(p)[0])]
        for mp in mains:
            if not shutil.which("pdflatex"):
                add("K1", rel(mp), "pdflatex not installed: LaTeX build NOT RUN")
                break
            for _ in range(2):
                r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", mp.name], cwd=mp.parent,
                                   capture_output=True, text=True, timeout=600)
            if r.returncode:
                err = next((ln for ln in r.stdout.splitlines() if ln.startswith("!")), "see the log")
                add("K1", rel(mp), f"LaTeX does not compile in a clean folder: {err}")
        for lf in pkg.rglob("lakefile.*"):
            if not shutil.which("lake"):
                add("K1", rel(lf), "lake not installed: Lean build NOT RUN (the static import check above still ran)")
                break
            r = subprocess.run(["lake", "build"], cwd=lf.parent, capture_output=True, text=True, timeout=3600)
            if r.returncode:
                tail = (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
                add("K1", rel(lf), f"lake build fails in a clean folder: {tail[0][:160]}")
    return findings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("package", type=Path)
    ap.add_argument("--build", action="store_true", help="compile LaTeX and run lake build in the clean copy")
    ap.add_argument("--codenames", help="extra regex of internal names to forbid (project, team or file code names)")
    ap.add_argument("--allow-version", action="append", help="a version string that may appear (repeatable)")
    ap.add_argument("--no-ai-statement", metavar="REASON",
                    help="skip K9 for a folder that is not a submission (the reason is printed)")
    a = ap.parse_args(argv)
    if not a.package.exists():
        sys.exit(f"package_check: {a.package} not found")
    with tempfile.TemporaryDirectory() as tmp:
        pkg = unpack(a.package.resolve(), Path(tmp))
        findings = check(pkg, a)
    for code, where, msg in findings:
        print(f"{code} {where}: {msg}")
    if a.no_ai_statement:
        print(f"K9 skipped: {a.no_ai_statement}")
    print(f"package_check: {len(findings)} finding(s) in {a.package.name}" + ("" if a.build else
          " (build not run; add --build to compile in a clean folder)"))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
