#!/usr/bin/env python3
"""Self-test for ref_audit.py and package_check.py. Run: python tests/paper/test_integrity_tools.py"""
import json, subprocess, sys, tarfile, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = Path(__file__).resolve().parents[2]
PKG = REPO / "research-os"   # the one installable skill
MOD = PKG / "modules"
RA = MOD / "paper" / "scripts" / "ref_audit.py"
PK = MOD / "paper" / "scripts" / "package_check.py"
EKR = REPO / "extras" / "venue" / "examples" / "ekr"
fails = 0


def run(*args, cwd=None):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + out.strip().replace("\n", "\n     ")[:900])


with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    # ------------------------------------------------ ref_audit on the real specimen
    rc, out = run(RA, "check", EKR / "journal.tex", "--records", EKR / "refs-verified.json")
    expect("the EKR specimen's three references are verified and cited", rc == 0 and "0 finding" in out, out)
    rc, out = run(RA, "check", EKR / "journal.tex", "--records", t / "none.json")
    expect("without records every entry is reported as not verified", rc == 1 and out.count("R2") == 3, out)

    bib = r"""@article{Blaser2003, author = {Bl{\"a}ser, Markus}, title = {On the complexity of the multiplication of
matrices of small formats}, journal = {J. Complexity}, year = {2003}, doi = {10.1016/S0885-064X(02)00007-9}}
@article{Rudich, author = {Anonymous}, title = {A unified theory of matrix rank}, year = {2021}}
@article{Mojibake, author = {Wang, C.}, title = {Tensor rank â€™ bounds}, year = {2020}, doi = {10.1/abc}}
@article{Unused, author = {Smith, J.}, title = {Never cited}, year = {2001}, doi = {10.1/def}}
@article{Announced, author = {Yang, J.}, title = {Rank 21 is optimal}, year = {2025}, eprint = {2501.00001}}
"""
    (t / "refs.bib").write_text(bib)
    tex = r"""\documentclass{amsart}
\begin{document}
Bl\"aser proved the lower bound~\cite{Blaser2003}. See also~\cite{Rudich,Mojibake,Missing}.

Yang showed that rank 21 is optimal~\cite{Announced}.
\bibliography{refs}
\end{document}
"""
    (t / "p.tex").write_text(tex)
    rc, out = run(RA, "check", t / "p.tex")
    expect("R1: an entry with no identifier", "R1 Rudich" in out, out)
    expect("R3: a placeholder author and damaged characters", "R3 Rudich" in out and "R3 Mojibake" in out, out)
    expect("R4: a cited key with no entry and an entry never cited", "R4 Missing" in out and "R4 Unused" in out, out)
    rc, out = run(RA, "record", "Blaser2003", "--title", "On the complexity of the multiplication of matrices of small formats",
                  "--first-author", "Bläser", "--year", "2003", "--id", "doi:10.1016/S0885-064X(02)00007-9",
                  "--by", "crossref", "--tex", t / "p.tex")
    expect("record: a matching lookup is verified (accents in LaTeX and Unicode agree)", rc == 0 and "verified" in out, out)
    rc, out = run(RA, "record", "Mojibake", "--title", "Something else entirely about graphs", "--first-author", "Li",
                  "--year", "2018", "--id", "doi:10.1/abc", "--by", "crossref", "--tex", t / "p.tex")
    expect("record: an invented title and author are reported as a mismatch",
           rc == 1 and "title differs" in out and "first author differs" in out and "year differs" in out, out)

    # with a research-os project: cited as proved but only announced
    proj = t / "proj"
    subprocess.run([sys.executable, str(PKG / "scripts" / "rinit.py"), "new", str(proj)],
                   capture_output=True)
    L = proj / "tools/research-os/ledger.py"
    run(L, "add", "C1", "--type", "literature", "--author", "A", "--source", "Yang 2025 preprint", "--standing", "announced",
        "--ref-id", "arXiv:2501.00001", "--ref-key", "Announced", "--statement", "rank 21 is optimal", cwd=proj)
    rc, out = run(RA, "check", t / "p.tex", "--project", proj)
    expect("R5: a result cited as proved whose ledger standing is announced",
           "R5 Announced" in out and "announced" in out, out)
    expect("R5: a result cited as proved with no literature claim in the ledger", "R5 Blaser2003" in out, out)
    (t / "p2.tex").write_text(tex.replace("Yang showed that", "Yang has announced a proof that"))
    rc, out = run(RA, "check", t / "p2.tex", "--project", proj)
    expect("R5: saying 'announced' is accepted", "R5 Announced" not in out, out)

    # ------------------------------------------------ package_check
    pkg = t / "pkg"
    (pkg / "Formal").mkdir(parents=True)
    (pkg / "lakefile.lean").write_text('import Lake\nopen Lake DSL\npackage paper\nrequire mathlib from git '
                                       '"https://github.com/leanprover-community/mathlib4"\nlean_lib Formal\n')
    (pkg / "Formal/Cert.lean").write_text("import Mathlib\nimport CertKernel\n\ntheorem t : 1 + 1 = 2 := by\n  sorry\n")
    (pkg / "Formal/Main.lean").write_text("import Mathlib\nimport Formal.Cert\n")
    (pkg / "Monograph_v2.34.md").write_text("# Monograph v2.34\n\n## 1. Intro\nWave 3 results by Team 4 (RT5-P0-01), "
                                            "see https://drive.google.com/x.\n\n## 7. Late\n\n## 5. Early\n\n"
                                            "Version v2.141. CafÃ©\n")
    (pkg / "main.tex").write_text("\\documentclass{article}\\begin{document}Hello\\end{document}\n")
    (pkg / "SHA256SUMS").write_text("0" * 64 + "  main.tex\n")
    (pkg / "methodology/prior/notes").mkdir(parents=True)
    (pkg / "methodology/prior/notes/Erdos1961.md").write_text("statement\n")
    with tarfile.open(t / "pkg.tar.gz", "w:gz") as tf:
        tf.add(pkg, arcname="pkg")
    rc, out = run(PK, t / "pkg.tar.gz")
    expect("K1: an import of a module the package does not contain", "K1 Formal/Cert.lean" in out and "CertKernel" in out, out)
    expect("K1: imports inside the package and of Mathlib are fine", "Formal.Cert" not in out and "Mathlib," not in out, out)
    expect("K2: internal code names", "K2 Monograph_v2.34.md" in out and "Wave 3" in out and "RT5-P0-01" in out, out)
    expect("K3: a private Drive link", "K3" in out and "drive.google.com" in out, out)
    expect("K4: mojibake", "K4 Monograph_v2.34.md" in out, out)
    expect("K5: two versions in one document", "K5" in out and "v2.141" in out and "v2.34" in out, out)
    expect("K6: chapters out of order", "K6" in out and "7 is followed by 5" in out, out)
    expect("K7: sorry in the package", "K7 Formal/Cert.lean" in out and "sorry" in out, out)
    expect("K8: a checksum that does not match", "K8" in out and "main.tex" in out, out)
    expect("K10: quoted prior work in the package", "K10 methodology/prior/notes/Erdos1961.md" in out, out)
    expect("K9: a paper with no statement on AI use", "K9 main.tex" in out and "AI tools" in out, out)
    ai = t / "ai"
    ai.mkdir()
    tmpl = (MOD / "paper/templates/latex/amsart-paper.tex").read_text()
    (ai / "main.tex").write_text(tmpl)
    rc, out = run(PK, ai)
    expect("K9: the template's placeholder is not a statement", "K9" in out and "angle brackets" in out, out)
    (ai / "main.tex").write_text(tmpl.replace(tmpl[tmpl.index("<Describe which AI tools"):tmpl.index("results.>") + 9],
                                              "A language model helped search the literature; the authors checked every proof."))
    rc, out = run(PK, ai)
    expect("K9: a written statement passes", "K9" not in out, out)
    (ai / "main.tex").write_text("\\documentclass{article}\\begin{document}Hi\\end{document}\n% use of AI tools: none\n")
    rc, out = run(PK, ai)
    expect("K9: a statement only in a LaTeX comment does not count", "K9" in out, out)
    rc, out = run(PK, EKR, "--no-ai-statement", "venue style specimens, not a submission")
    expect("the EKR specimen folder is a clean package", rc == 0 and "0 finding" in out, out)
    rc, out = run(PK, EKR, "--build", "--no-ai-statement", "venue style specimens")
    expect("--build compiles the specimens in a clean folder", rc == 0, out)
    (t / "broken").mkdir()
    (t / "broken/main.tex").write_text("\\documentclass{article}\\begin{document}\\input{missing}\\end{document}\n")
    rc, out = run(PK, t / "broken", "--build")
    expect("--build reports LaTeX that does not compile in a clean folder", rc == 1 and "does not compile" in out, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
