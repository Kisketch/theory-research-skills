---
name: research-os
description: >-
  The one skill for theoretical research (mathematics, theoretical physics, theoretical computer science)
  run by an AI over many sessions; it contains everything the work needs: framing, literature, plan,
  exploration, conjectures and counterexample search, checking methods and exact computation, Lean 4
  formalization, red-team and blue-team review, a methodology of prior and own results, and the paper
  (writing, figures, LaTeX, data, 3D figures, venue styles, model papers). It keeps a research log with
  failures and where ideas came from, a claims ledger with a promotion gate, a goal contract that keeps the
  agent working until the user's goal is met, a one-command session start, and batched reviews that run at
  milestones, not after every step. Use when the user wants to start, continue, organise or audit a research
  project, prove or check something (also in Lean), record failed attempts, or write the paper.
license: Apache-2.0 (see LICENSE)
---

# Research OS

This file is the router: what to run, and which file to read at each step. Read nothing else until a step
needs it. Paths starting with `extras/` or `tests/` are in the repository only.

## Start

New project, or an existing folder taken over (adds files, never overwrites):

```bash
python <this skill>/scripts/rinit.py new ~/research/problem-name --title "..." --git
python <this skill>/scripts/rinit.py adopt ~/research/existing-folder --git
```

Every session, in the project root (`R=tools/research-os`): `python $R/state.py start`. It runs every
check, prints only failures and counts, and ends with `STATE.md` (goal, where the work is, next step,
blockers, last round summaries). Fix any FAIL line, then work on **Next**. The project's rules are in its
`CLAUDE.md` (other agent tools: `AGENTS.md`, adapters in `references/agents.md`; Codex and a
second opinion from another model family: `references/codex.md`). No goal recorded: record the user's words first with `goal.py set`. A project made with an earlier version: between sessions run
`python <this skill>/scripts/rinit.py upgrade <project>` (new tools and rules; your edits, settings, Lean files
and figures stay; `--dry-run` first). `env_check.py` lists what to install for each phase.

## Each phase: what it must produce, and what to read when you enter it

| Phase | Must produce before moving on | Read on entering |
|---|---|---|
| P0 framing | Definitions, quantifiers, success criterion, scope in `RESEARCH.md`, agreed with the human; whether the venue allows AI help, and how to declare it; the goal recorded | `modules/methods/GUIDE.md` §1, `references/persistence.md` |
| P1 literature | Every result to be used, hypotheses read in the original; sources graded A-E and side by side (`kb.py table`); questions back to the human answered; `survey.py step` before each step | `references/sources.md`, `references/knowledge.md` §1, §8, `modules/methods/GUIDE.md` §1b |
| P2 plan | `plan/plan.md`, riskiest step first; a bet for each approach longer than two rounds; red-team plan review answered | `modules/methods/GUIDE.md` §2, `references/roles.md`, `modules/redteam/GUIDE.md` |
| P3 exploration | Data, exploratory figures, candidate patterns; every attempt logged with `--origin`; runs through `keep.py run` | `references/exploration.md`, `references/computation.md`, `modules/math-check/GUIDE.md` |
| P4 conjecture | Falsifiable statements in the ledger with credences, after a counterexample search | `modules/math-check/GUIDE.md` §3-5 |
| P5 proof and Lean | Proofs in `evidence/C###/`; Lean where feasible, built in the background | `references/verification.md`, `modules/lean/GUIDE.md` |
| P6 verification | At a milestone: one blue-team session per bundle of claims, no open critical or major item | `references/review.md`, `modules/blueteam/GUIDE.md` |
| P7 promotion | `ledger.py promote` succeeds; an own finding enters the methodology only with a red-team significance review | `references/write-rules.md` §2, §7 |
| P8 paper | A paper from `results/` only, checked by its audits and a red-team framing review | `modules/paper/GUIDE.md`, `references/integrity.md` |

Phases are not a line: when P6 finds a problem, go back to P3-P5. New papers: `watch.py run` (`references/knowledge.md` §8).

## Modules (load a module's `GUIDE.md` only when its phase or task comes up)

| Module | For |
|---|---|
| `methods` | Clarifying with the human, plans, debugging (root cause first), "done" only with fresh evidence, subagents, smallest code change |
| `math-check` | Two independent checks per result (methods A-K), exact and symbolic computation, counterexample hunts, numerical grades, sharpening conjectures |
| `lean` | Lean 4 + Mathlib: anti-cheating rules, statement freeze, `lean_audit.py`, proving technique (`modules/lean/references/proving.md`) |
| `blueteam` / `redteam` | Refuting a finished claim / arguing a plan, bet or paper framing has no reason to work or is not worth the time |
| `paper` | Paper structure, line of thought, figures and symbol maps, language, layout, journals, audits |
| `latex` / `data` / `blender` | LaTeX and TikZ; public data and statistics; 3D figures |
| `venue` / `model-paper` | House styles of top venues; papers whose result is a model's output on data |
| `talk` | Beamer talk with spoken notes from the paper, or a group-meeting progress talk from the log |

## One round

```bash
python $R/rlog.py round open S03 --goal "..." --hypothesis "mode + why this route"   # prints a brief
python $R/rlog.py attempt S03.R02 --method "..." --expected worked --origin "..." \
       --result failed --why "root cause" --lesson "what this teaches" --pattern "core"
python $R/rlog.py round close S03.R02 --summary "what changed, what surprised, is the plan right" --next "..."
```

`--summary` and `--next` are what the next session sees first: write them so it can continue from them alone.

## Rules that hold everywhere (full text: `references/workflow.md`, "Hard rules")

1. `results/` is written only by `ledger.py promote`, which refuses anything that fails the gate.
2. "The search found nothing" is not "it does not exist"; floating point is not a proof; an unformalised
   theorem is NOT FORMALISED; a Lean proof counts only after `lean_audit.py verify` prints PASS.
3. Credences, analogies, figures and methodology entries are leads, never evidence.
4. Look before you work (`survey.py`): known results and methods first; only sources graded A-C are a basis.
5. The paper claims no more than the ledger holds (`paper_claims.py`, `ref_audit.py`, `package_check.py`).
6. The user's goal is the only finish line: `goal.py check-stop` must pass before a turn ends.
7. Nothing the project made is deleted: caches through `keep.py tidy`, files in the way through `keep.py archive`.
8. An own finding is written into the methodology only after a verified claim and a red-team significance
   review that says `keep`; routine results stay in the log.

## Reviews: at milestones, in bundles (`references/review.md`)

Inside a round use light checks only: two different checks (`modules/math-check/GUIDE.md` §1), the fast
scripts, self-check. When a step's check passes, one blue-team session reviews the main claim with the open
lemmas it uses (`ledger.py evidence C1,C2,C3 ...`); theorems also get their separate independent review. A
re-review reads only what changed; after two that leave an issue open, stop and report it. Never re-review a
claim whose evidence is still valid. Synthesizer and librarian run together, only when there is something new.

## Quota and cache (`references/budget.md`)

Keep the prefix stable: no edits to `CLAUDE.md`, `policy.toml`, agents or settings mid-session, no switch of
model, effort, tools or skills. Logs and the ledger are append-only. Run slow jobs in the background. Give
reading and format checks to the `reader` subagent; proofs and reviews stay on the strongest model.

## When to stop and ask the human

Changing the question, a definition, the scope or the success criterion; loosening `policy.toml`; anything
that leaves the project folder (submitting, posting, contacting anyone); services that cost money or need
keys; a verified result that contradicts an accepted one. Give your recommended answer with the question.
A step stopped by a platform safety check or a denied permission: keep what it wrote, leave the rest pending,
`goal.py pause --reason safety-stop`, tell the human; never retry, reword, reroute or redo it yourself
(`references/review.md` §7). Ask agents for research records, never for their thinking or a transcript.

## Ending a session

Close the open round with `--summary` and `--next`; close the bets of a finished step; `rlog.py render`; run
the milestone reviews and curation `STATE.md` lists; `state.py render`; commit with the round id first. If the
context is running out, `goal.py pause --reason session-limit --unblock "<the next session's first command>"`.
