# The submission package: where each file goes, so a referee can check it in an afternoon

A referee who cannot find the Lean file for Theorem 3, or needs a day to rebuild an environment, will
doubt the paper. Programming-language and verification venues run formal artifact evaluations (POPL/PLDI:
a README that lists the paper's claims and where each is checked, a half-hour setup and sanity run, then
the full evaluation); ACM badges ask for an archived copy; the Lean community maps each paper result to a
declaration (leanblueprint). Lay the package out like this:

```
submission/
  README.md            the entry point (sections below)
  paper/               main.tex, figures/, the PDF
  formal/              one Lean project: lean-toolchain, lakefile.toml, lake-manifest.json (committed), Project/*.lean
  code/                scripts that compute what the paper reports; requirements.lock or environment.yml
  data/                raw/ (with SHA256SUMS or a download script), derived/
  results/             the outputs the paper quotes, pre-generated, to compare a rerun against
  reproduce.sh         one command: `./reproduce.sh quick` (minutes) and `./reproduce.sh full`
  LICENSE  CITATION.cff
```

## README.md, in this order

1. **Claims.** One table, every result the paper states that the materials check:

   | Paper | Statement (short) | Checked by | Where | Status |
   |---|---|---|---|---|
   | Thm 3.2 | triangle-free graphs have at most n^2/4 edges | `Mantel.edges_le` | `formal/Mantel/Main.lean:212` | proved, no sorry |
   | Table 2 | counts of orbits | `code/orbits.py` | `results/table2.csv` | reproduced in 4 min |

   In the paper, an appendix or footnote "Formalization and code" gives the same map; with a blueprint,
   tag each environment `\lean{Mantel.edges_le}` and `\leanok`, and run `leanblueprint checkdecls`.
2. **Quick start.** Versions (Lean from `lean-toolchain`, a stable release, never a release candidate;
   Python and packages from the lock file), then `./reproduce.sh quick` and what it should print, with the
   time it takes.
3. **Full reproduction.** Each step that takes more than a few minutes, with its time and hardware.
4. **Soundness of the formal proofs.** The command that shows no `sorry` and no extra axiom
   (`lake env lean scripts/axioms.lean` running `#print axioms` on every mapped theorem) and its output.
5. **Layout.** One line per folder.
6. **Archive.** Tag a release and archive it (Zenodo's GitHub integration gives a DOI; Software Heritage
   keeps a permanent copy); cite the DOI in the paper, not only a repository link that can change.

## Rules

- Paths relative to the package root; no `/home/...` or `C:\Users\...`.
- Every number in the paper comes from a file in `results/` that a script in `code/` writes.
- Random runs record their seeds; long runs record time and hardware.
- Formal files stay in one project; nothing the paper cites lives only in a chat or a scratch folder.
- Before sending: `python scripts/package_check.py <archive> --build` (above), and, if the referee-panel
  skill is installed, `python <referee-panel>/scripts/artifact_check.py --path submission/`, which checks
  this layout and the claim table.
