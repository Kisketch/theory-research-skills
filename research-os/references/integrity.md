# Integrity: what the paper may say, and what it may cite

Trial runs showed five ways a long automated project goes wrong even when each proof step looks fine. Each
has a check that runs from the files, not from the agent's word.

| Symptom seen in trial runs | Rule | Check |
|---|---|---|
| A reference with invented authors or title; a formula copied wrongly (it gives 13.5 at n = 3 where the source says 19) | Every cited work has a DOI, arXiv id, ISBN or publisher URL, and its authors, title and year are matched against a lookup (Crossref, arXiv, OpenAlex, the publisher). Every formula taken from a source carries a spot check against a value the source itself states | `<this skill>/modules/paper/scripts/ref_audit.py check`; `ledger.py add --type literature --ref-id ... --spot "EXPR @ n=3 == 19"` |
| A result that was only announced, or is in an unrefereed preprint, cited as proved | A literature claim records its standing (peer-reviewed, formalized, preprint, announced). Only peer-reviewed or formalized results can be used with `--depends`; others only with `--assumes`, which stamps the result CONDITIONAL, and the paper must say "assuming ..." | `ledger.py` gate; `ref_audit.py check --project .` (R5); `paper_claims.py` (P2) |
| A small lemma described as a breakthrough; "complete", "unified theory", "resolves" for a partial result | Every claim sentence in the paper points at a verified ledger claim (`% claim: C012`). The red team rates each main claim's size (minor, moderate, significant, major) against prior work; the words must not exceed it | `ledger.py size`; `paper_claims.py` (P1-P3) |
| "1,370 theorems formalized" counting arithmetic bookkeeping and files that never compiled; two teams' tables with different totals | A number in the paper comes from a command (`% count: ...`) that reads the one source of truth: the ledger (`ledger.py count`) or `lean_audit.py stats`, never a hand-kept table. Bookkeeping facts (closed arithmetic proved by decide or norm_num) are not results | `paper_claims.py` (P4); `lean_audit.py stats` |
| A script claims "these two polynomials are coprime" but only prints them, and they share a factor | Computational evidence from a script must assert the property it claims, so that it fails when the property fails | `ledger.py evidence` refuses a script with no `assert`, `raise` or exit check |
| A submission archive that cannot build (it imports a file it does not contain); old files with `sorry` shipped with the new ones; internal code names, private Drive links, mojibake, two version numbers in one document, chapters out of order | The package is checked unpacked in an empty folder, as a referee meets it | `<this skill>/modules/paper/scripts/package_check.py PACKAGE --build` |

## How the pieces fit

1. While working: literature claims with standing and spot checks; computational evidence that asserts.
2. Before the paper: the red team rates the size of each main claim (`ledger.py size`, at the P8 framing
   review). The synthesizer has had its review, so the paper states the general results, not the instances.
3. Writing: mark each claim sentence `% claim: C###` and each count `% count: <command>`.
4. Before sharing: `ref_audit.py check paper/main.tex --project .`, `paper_claims.py paper/main.tex`,
   `package_check.py <the archive> --build`, then the blue team.

## Words and sizes

| Size (red team) | Words that fit | Words that do not |
|---|---|---|
| minor | "we observe", "a short proof of", "a small improvement from 23 to 22.5 in the constant" | significant, breakthrough, resolve, complete |
| moderate | "we prove", "improves the bound of [7] from ... to ..." | significant, major, breakthrough |
| significant | "a substantial improvement", "the first polynomial bound" | breakthrough, resolves the conjecture, definitive |
| major | "resolves the conjecture of ...", "a complete classification" | (still no "revolutionary", "grand unified theory") |

Describe a contribution by comparison: what was known, what is new, by how much. Size words are a
shorthand that readers distrust; numbers and names are not.
