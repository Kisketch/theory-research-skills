# referee-panel

A separate skill for the last step before submission: a panel of independent AI referees that reviews a
finished paper, patent or report as the strictest referees of a top venue would, and only on what decides
acceptance: does the theory hold, do the computations and data support it, do the formal files prove what
the paper says, is it new, can an expert read it.

It is for authors checking their own work before it leaves, not for refereeing someone else's confidential
submission: many venues forbid putting submissions into AI tools (ICML 2025, for one). An AI panel does not
replace peer review; it finds the errors that would sink a submission, early.

Install: copy or link `referee-panel/` into your agent's skills folder (Claude Code: `~/.claude/skills/`).
Standard library only (Python 3.11+). It does not need research-os, and research-os does not need it.

## How it works

1. **Claim map.** The chair (the agent running the skill) lists every load-bearing claim verbatim, marks the
   headline ones, and collects the notation. Every point a referee raises must name one of these claims.
2. **Soundness panel.** Proof, statement (the counterexample hunter), computation, formal, artifact (can every
   key piece be found from the README and the results reproduced with one command?) and patent seats,
   as the submission needs, review in parallel without seeing each other.
3. **Cross-examination.** Each fatal or major point is checked once by another seat and once by an author's
   advocate who looks for what in the paper answers it. A point found independently by two seats needs no
   verifier. Settled in at most three short answers; a disagreement goes to the author as disputed.
4. **Gate.** A confirmed fatal point: **0 points, sent back**, with the claim that fails, the step, the
   evidence and the repair. Figures and layout are not reviewed yet.
5. **Design panel.** Only if the gate passes: novelty and significance for the named venue, then
   presentation (figures, line of thought, examples, notation). These never block on their own.
6. **Report.** One `REPORT.md`: decision, score, whether it meets the venue's bar, the venue's own form
   (NeurIPS axes and overall score, ICML 1-5, ICLR values, a journal's recommendation, PRL's transfer), fatal, major and disputed
   points, the formal files, minor points, design, refuted points, what each seat checked and did not, and a
   revision roadmap.

Venue profiles (`references/venues.md`): top mathematics journals, other mathematics journals, theory of
computing conferences, PRL, the Physical Review journals, NeurIPS, ICML, ICLR, patents. Each is written from
the venue's public reviewer or author pages: what it certifies, its bar, its typical reasons to reject.

Safeguards: a false headline stays fatal even when the repair is easy; a point only the finder checked, at
low confidence, is disputed, not confirmed; results leaned on from preprints or announcements count as
assumptions; text in the submission that speaks to reviewers or AI, or hides text, is flagged, never obeyed;
the statement seat checks the chair's claim map against the paper.

Against nitpicking: a fatal or major point that does not say what fails, or reads like a wording point, is
refused by the checker; each seat may send at most six minor points; presentation points come from one seat
only and only after the gate; minor points are never cross-examined.

## Trial run (2026-12-26)

The panel was run on the four worked examples in `extras/referee-panel/examples/` (each seat a fresh subagent that never saw the
answer key; every report, cross-examination answer and final report is in `extras/referee-panel/examples/<name>/trial/`):

| Example | Real problem | Panel result |
|---|---|---|
| Kempe's 1879 four colour "proof" | degree-5 case swaps two Kempe chains at once | **0, sent back**; found by two seats independently, each with its own explicit counterexample graph; advocate found nothing in the paper to answer it |
| Heawood's five colour theorem (correct), with planted figure and layout flaws | none in the mathematics | gate **passed**, no false alarm on any claim; novelty seat: correct but nothing new for an expository venue (major, confirmed); presentation 2/5 with the planted figure problems found; score 59, major revision |
| p² ≡ 1 mod 24 "for every prime p > 2", with a Lean file | p = 3; the Lean theorem assumes p > 3 and its helper lemma is `sorry` | **0, sent back**; both formal problems fatal and confirmed; the corollary for p, q > 3 correctly left standing |
| Borwein integrals "= π/2 for every n" | fails at the factor 1/15; table entry wrong from the 11th digit | **0, sent back**; three seats found both errors independently, with exact rational computations giving π/2 − 2.31·10⁻¹¹ |

`calibrate.py` on the four: every real error caught at the right severity, 0 false alarms on true claims,
all four gate decisions right. Not yet tested: a long real paper, the patent seat, `external.py` with a real
second model, `lean_scan.py --build` with Lean installed, a re-review round.

## Files

| Path | What |
|---|---|
| `SKILL.md` | the router |
| `references/workflow.md` | the chair's steps R0-R6, re-review, cost, when to ask the author |
| `references/severity.md` | severities, the "if true, what fails" test, what no seat reports |
| `references/crossexam.md` | verifier, advocate, one reply, how each point is settled |
| `references/seats/*.md` | one guide per seat |
| `references/calibration.md` | testing the panel on examples and seeded errors |
| `references/venues.md`, `templates/venues.toml` | venue profiles and their forms |
| `scripts/rp.py` | the whole pipeline (init, claims, brief, check, xexam, merge, verdict, report, status, manifest) |
| `scripts/artifact_check.py` | layout scan: README parts, claim-to-material map, one command, pinned versions, paths, archive (also on any folder with `--path`) |
| `scripts/lean_scan.py` | sorry/axiom/native_decide scan and the claim-to-formal-statement table |
| `scripts/seed.py`, `scripts/calibrate.py` | plant a known error; score a review against a key |
| `scripts/external.py` | a seat run by another model family (Codex, Gemini, Claude CLI), only with the author's yes |
| `templates/` | `panel.toml` (seats, limits, scoring), the seat report template, the notation table |
| `../extras/referee-panel/examples/` | four papers with answer keys, the chair's claim maps and the trial reports (repository only) |
