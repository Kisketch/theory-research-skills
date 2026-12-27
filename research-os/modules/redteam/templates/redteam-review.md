# RT###: red-team review of B## (or: plan / paper)

- Reviewer: (red-team-<session or name>; MUST NOT be the bet's author)
- Date:
- Target: bet B## at round N of M / `plan/plan.md` / paper draft (file and commit)
- Re-review: no / yes (previous review: RT###)
- Last `bets.py calibration` result for the red team: (too harsh / too soft / no pattern / no data)

## 1. Premortem (written before reading the explorer's case)

- Assume the bet has failed. The most likely reasons, in order:
  1.
  2.
  3.
- My probability that it fails:

## 2. Outside view

- Similar attempts (dead ends, knowledge-base cases, literature) and how they ended:
- Base rate in words:

## 3. Objections (strongest first)

| # | Kind (feasibility / cost / value / evidence / drift) | Mechanism: what fails and why | Cheap test that would show it is wrong |
|---|---|---|---|
| 1 | | | |
| 2 | | | |
| 3 | | | |

## 4. Kill criteria and milestone

| Kill criterion or milestone | Status (not fired / fired / met / missed) | Evidence (attempt id, file) |
|---|---|---|

## 5. Verdict

- Verdict: GO / REVISE / KILL
- p-fail:
- For GO: evidence relied on, and rounds granted (`--extend N` if this is an extension):
- For REVISE: exactly what must change:
- For KILL: the test that would show the objection wrong (the explorer may revise only with a new reason it could work):

This report is not edited afterwards. The explorer answers with `bets.py respond` (a bet) or in `plan/decisions.md` (a plan, a
paper), one line per objection: revised with a new reason, dropped or accepted, and what it showed.
