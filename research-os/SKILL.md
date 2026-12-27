---
name: research-os
description: >-
  The one skill for theoretical research (mathematics, theoretical physics, theoretical computer science)
  run by an AI over many sessions; it contains everything the work needs: framing, literature, plan,
  exploration, conjectures and counterexample search, checking methods and exact computation, Lean 4
  formalization, red-team and blue-team review, a methodology of prior and own results, and the paper
  (writing, figures, LaTeX, data, 3D figures, venue styles, model papers). It keeps a research log with
  failures and where ideas came from, a claims ledger with a promotion gate, a goal contract that keeps the
  agent working until the user's goal is met, a one-command session start, and reviews that run at
  milestones, not after every step. Use when the user wants to start, continue, organise or audit a research
  project, prove or check something (also in Lean), record failed attempts, or write the paper.
license: Apache-2.0 (see LICENSE)
---

# Research OS

This file is the router: what to run, and which file to read at each phase. The rules themselves are in the project's
`CLAUDE.md`; follow them. Read nothing else until a step needs it. Paths starting with `extras/` or `tests/` are in
the repository only.

## Start

```bash
python <this skill>/scripts/rinit.py new ~/research/problem-name --title "..." --git      # a new project
python <this skill>/scripts/rinit.py adopt ~/research/existing-folder --git               # take a folder over; overwrites nothing
python <this skill>/scripts/rinit.py upgrade <project> [--dry-run]                         # a project from an earlier version
```

Every session, in the project root, with `R=tools/research-os`: `python $R/state.py start`. It runs every check and
ends with `STATE.md` (goal, where the work is, next step, blockers, last rounds). Then work on **Next**. No goal yet:
record the user's words with `goal.py set`. Upgrade between sessions, not during one. Other agent tools:
`references/agents.md`; Codex and a second opinion from another model family: `references/codex.md`.

## Phases: what each must produce, and what to read on entering it

| Phase | Must produce before moving on | Read on entering |
|---|---|---|
| P0 framing | Definitions, quantifiers, success criterion and scope in `RESEARCH.md`, agreed with the human; the venue's rules on AI help; the goal recorded | `modules/methods/GUIDE.md` §1 |
| P1 literature | Every result to be used, its hypotheses read in the original; sources graded A-E, the closest side by side (`kb.py table`); the questions back to the human answered | `references/sources.md`, `references/knowledge.md` §1, §8, `modules/methods/GUIDE.md` §1b |
| P2 plan | `plan/plan.md`, riskiest step first; a red-team plan review answered in `plan/decisions.md` | `modules/methods/GUIDE.md` §2, `references/roles.md` |
| P3 exploration | Data, exploratory figures, candidate patterns, each attempt logged with `--origin` | `references/exploration.md`, `references/computation.md`, `modules/math-check/GUIDE.md` |
| P4 conjecture | Falsifiable statements in the ledger with credences, after a counterexample search | `modules/math-check/GUIDE.md` §3-5 |
| P5 proof and Lean | Proofs in `evidence/C###/`; Lean where feasible | `references/verification.md`, `modules/lean/GUIDE.md` |
| P6 review | One blue-team session per bundle of claims, nothing critical or major open | `references/review.md` |
| P7 promotion | `ledger.py promote` succeeds; an own finding enters the methodology after a significance review | `references/write-rules.md` §7 |
| P8 paper | A paper from `results/` only, its audits clean, a red-team framing review answered | `modules/paper/GUIDE.md`, `references/integrity.md` |

Phases are not a line: when P6 finds a problem, go back to P3-P5. If the result is a model's output on data (a
modelling contest, an evaluation, a forecast), read `modules/model-paper/GUIDE.md` in P1 as well.

## Modules (load a module's `GUIDE.md` only when its phase or task comes up)

| Module | For |
|---|---|
| `methods` | Clarifying with the human, plans, debugging (root cause first), "done" only with fresh evidence, subagents, smallest code change |
| `math-check` | Two independent checks per result (methods A-K), exact and symbolic computation, counterexample hunts, numerical grades, sharpening conjectures |
| `lean` | Lean 4 + Mathlib: anti-cheating rules, statement freeze, `lean_audit.py`, proving technique (`modules/lean/references/proving.md`) |
| `blueteam` / `redteam` | Refuting a finished claim / arguing that a plan, bet or paper framing has no reason to work or is not worth the time |
| `paper` | Paper structure, line of thought, figures and symbol maps, language, layout, journals, audits |
| `latex` / `data` / `blender` | LaTeX and TikZ; public data and statistics; 3D figures |
| `venue` / `model-paper` | House styles of top venues; papers whose result is a model's output on data |
| `talk` | Beamer talk with spoken notes from the paper, or a group-meeting progress talk from the log |

## One round

```bash
python $R/survey.py step S03 --search "query | where | found" --search "other words | where | found" \
       --verdict new --reuse "known methods to try first"                            # once per step, before its first round
python $R/rlog.py round open S03 --goal "..." --hypothesis "mode + why this route"   # prints what the project knows
python $R/rlog.py attempt S03.R02 --method "..." --pattern "core" --expected worked --origin "..." \
       --result failed --why "cause in the mathematics" --lesson "what it teaches"
python $R/rlog.py round close S03.R02 --summary "what changed, what surprised, is the plan right" --next "..."
```

`--summary` and `--next` are what the next session sees first: write them so it can continue from them alone.

## From a proof to a promoted theorem

```bash
python $R/ledger.py add C012 --type theorem --statement "..." --author explorer      # locks when the proof starts
python $R/ledger.py evidence C012 --kind self-check --by explorer --artifact evidence/C012/proof.md
python $R/ledger.py evidence C012 --kind exact-check --by explorer --artifact evidence/C012/check.py
python $R/plant.py make --claim C012 --builtin             # one item with a known error for the same review batch
# in parallel, both on this text: a blue-team subagent and an independent-review subagent
python $R/ledger.py evidence C012 --kind blue-team --by blue-team-7 --artifact blueteam/BT007-C012.md --open-critical 0 --open-major 1
python $R/ledger.py evidence C012 --kind independent-review --by reviewer-3 --artifact blueteam/IR003-C012.md
# fix the failing step in evidence/C012/proof.md, then one `recheck` subagent reads the changed lines
python $R/ledger.py evidence C012 --kind blue-team --by recheck-2 --artifact blueteam/BT008-C012.md --open-critical 0 --open-major 0
python $R/survey.py novelty C012 --search "query | where | found" --search "..." --verdict new
python $R/ledger.py promote C012                            # refuses, with reasons, until everything it needs is there
```

Lemmas and computations need one review session, not two (`--also independent-review`); several claims go in one
report (`ledger.py evidence C010,C011,C012 ...`). Details: `references/review.md`.
