---
name: research-os
description: >-
  An integrated, automated workflow for theoretical research (mathematics, theoretical physics,
  theoretical computer science): P0 framing → P1 literature → P2 plan → P3 exploration and computation
  → P4 conjecture → P5 proof and Lean → P6 independent verification and blue team → P7 promotion →
  P8 paper. It keeps a research log (what each step, round and attempt did, whether it worked, why,
  what it taught, and where each idea came from), a claims ledger with a promotion gate, long-term
  memory (case library, methods, theorem catalog, research handbook), and thinking aids (conjectures
  with credences, ranking next moves when stuck, cross-project analogies, scope changes, exploratory
  figures), and two roles with opposite temperaments: an optimistic explorer that proposes and tries, and
  a pessimistic red team that reviews every committed line of work (a bet with a budget and kill
  criteria) and sends it back with GO / REVISE / KILL, and a synthesizer that lifts families of small
  results into general lemmas. Integrity checks keep citations real and proved, claims the size the red
  team rated, and counts tied to one source of truth. A goal contract (goal.py and a Stop hook) keeps the
  agent working until the user's goal is met instead of stopping after each sub-step. Use when the user wants to start, continue, organise or audit a research project, record
  failed attempts, set verification rules, run a blue-team review, remember and reuse past methods and
  theorems, or let an AI work on an open problem over many sessions.
license: Apache-2.0 (see LICENSE)
---

# Research OS

A research project runs for hundreds of sessions. Context is lost when a session ends, the same mistake
gets made twice, and unchecked material leaks into the paper. This skill keeps the research process in
four append-only, hash-chained files, maintained only by scripts:

| File | Tool | What it holds |
|---|---|---|
| `log/events.jsonl` | `rlog.py` | Step S03 → round S03.R02 → attempt S03.R02.A1: what was done, whether it worked, why, the lesson, and where the idea came from (`--origin`) |
| `ledger/claims.jsonl` | `ledger.py` | Each claim's type, evidence and credence. `promote` is the only way into `results/`; it refuses anything that fails the gate in `policy.toml` |
| `log/events.jsonl` (bets) | `bets.py` | Bets: committed lines of work with a probability, a budget in rounds, kill criteria, a milestone, red-team verdicts and the explorer's responses. `rlog.py round open --bet` refuses rounds the bet has not been granted |
| `log/events.jsonl` (goal) | `goal.py` | The user's goal in their words, the conditions that show it is done, pauses with their reasons. The Stop hook `stop_gate.py` refuses to end a turn while the goal is unmet |
| `ledger/claims.jsonl` (generalizations) | `generalize.py` | Families of similar claims and repeated methods; the synthesizer's reviews; general claims (`--generalizes`) and the instances derived from them (`--instance-of`) |
| `paper/` | `paper_claims.py` | Every claim sentence points at a verified ledger claim and fits the size the red team gave it; every count comes from a command |
| `methodology/entries.jsonl` | `kb.py` | The methodology in two halves: prior work (results and methods copied from sources, every literature search) and own findings (written only after the review chain: verified claim + red-team significance review). `render` writes `methodology/HANDBOOK.md`, `prior/PRIOR.md`, `prior/SEARCHES.md`, `own/OWN.md` and `METHODOLOGY.md`, the map of the whole folder |
| `KEEP.lock`, `runs/`, `archive/` | `keep.py` | Every kept file and its hash; simulation runs with command, seed, versions and outputs; files moved out of the way. Nothing the project made is deleted: `tidy` removes caches only |
| `results/` | `ledger.py promote` | Only claims that passed the gate |

The hook `guard_writes.py` blocks direct edits to these files, and the `check` commands detect
edits made by hand afterwards. `rlog.py render` also writes `log/provenance.md`, the table of where every
idea came from; the paper's exposition is built from it (P8).

## Starting

```bash
python <this skill>/scripts/rinit.py new ~/research/problem-name --title "..." --git   # new project
python <this skill>/scripts/rinit.py adopt ~/research/existing-folder --git          # take over a folder: adds, never overwrites
```

At the start of every session, in the project root, with `R=tools/research-os`:

```bash
python $R/rlog.py check && python $R/ledger.py check && python $R/kb.py check && python $R/bets.py check && python $R/goal.py check
python $R/kb.py brief "<goal of the current step>"
python $R/bets.py status
python $R/goal.py next          # the user's goal and the first unmet criterion: work on that
python $R/generalize.py due     # is a synthesis review due? if so, hand it to the synthesizer
```

Then read `RESEARCH.md`, `METHODOLOGY.md`, `plan/plan.md`, the quick-reference part of
`methodology/HANDBOOK.md`, and the end of `log/LOG.md`. `python $R/keep.py check` must be clean. If any `check` prints ERROR, fix that before anything else.

**Which kind of paper is this?** The phases below are written for results that are proved. If the result is
a model's output on data (a modelling-contest problem, a multi-criteria evaluation, a forecast, an
optimisation on public data), load `../model-paper/SKILL.md` as well: its data sheet replaces the
literature claims for numbers, its decision audit is part of P6, and every proposition about the model
still goes through the ledger with a script that checks it on the paper's data. Do not dress a modelling
result as a theorem, and do not skip the model-paper checks because the paper "only" compares options.

## The user's goal is the only finish line

Read `references/persistence.md` once. In short:

1. When the user gives a task, record it before working: `goal.py set --goal "<their words>" --source
   "<where>" --done-when <end-state criterion> ...`. Criteria describe the end state the user asked for
   (`claim:C004 OR claim:C004=refuted`, `file:paper/main.pdf`, `cmd:...`), never a stage of the work.
2. Splitting the task into parts is for planning. When a part is done, log it, run `goal.py next` and
   start the next part in the same turn. Restating or formalizing the problem, a plan, one lemma or one
   section is never the end.
3. Stop early only with `goal.py pause` and a reason it accepts: needs-human (with the question and your
   recommended answer), blocked (after logged failed attempts), budget, external-wait, session-limit.
4. Before ending a turn, `goal.py check-stop` must exit 0. In Claude Code the Stop hook enforces this.

## Phases

| Phase | What it MUST produce before moving on |
|---|---|
| P0 framing | Quantifiers, definitions, success criterion and scope agreed with the human and written in `RESEARCH.md`, and the goal recorded with `goal.py set` |
| P1 literature | For every result you will use: its exact hypotheses, read in the original (level L) |
| P2 plan | `plan/plan.md`, with the step most likely to overturn the plan scheduled first, a bet (budget, p, kill criteria, milestone) for every approach longer than one round, and a red-team plan review answered in `plan/decisions.md` |
| P3 exploration and computation | Data, exploratory figures (below) and candidate patterns, each attempt logged with `--origin` |
| P4 conjecture | Precise, falsifiable statements in the ledger with credences, after a cheap counterexample search |
| P5 proof and Lean | Proofs in `evidence/C###/`; Lean via `lean-formal` where feasible |
| P6 independent verification and blue team | Independent review and a `research-blueteam` report with no open critical or major item |
| P7 promotion | `ledger.py promote` succeeds |
| P8 paper | A paper written with `paper-craft` (structure checked against the target venue with `paper-venue-style`) from `results/` only, with its exposition built from `log/provenance.md`, and a red-team review of its framing (significance, novelty, generality) answered before it is shared; a line of thought a reader can follow and a method they can reuse (`paper-craft/references/writing/line-of-thought.md`, `intro_audit.py`, a read-through); results that start from a figure or computation, a symbol map when symbols pile up, a roadmap for a long paper, figures in one style (`paper-craft/references/figures/symbol-maps.md`, `symbol_map.py check`); the PDF that is shared passes `paper-craft/scripts/pdf_audit.py` |

The phases are not a line: when P6 finds a problem, go back to P3–P5. The upstream skills each phase can
call are listed in `references/integrations.md`.

## One round

```bash
python $R/rlog.py round open S03 --goal "..." --hypothesis "mode (exploration/proof) + why this route"   # prints a brief
python $R/rlog.py attempt S03.R02 --method "..." --expected worked --tag move:specialize \
       --origin "special case n=3 of C012, suggested by the sweep in scratch/figures/ratio-n1-10.png" \
       --artifact scratch/figures/ratio-n1-10.png \
       --result failed --why "root cause" --lesson "what this teaches" --revive-if "when a retry is worth it"
python $R/rlog.py attempt S03.R02 --method "..." --origin "..." --result worked --artifact code/x.py --evidence "..."
python $R/rlog.py round close S03.R02 --summary "credence changes, surprises, is the plan still right" --next "..."
```

Rules for every entry:

1. A failed attempt MUST have `--why` (the mechanism that failed, not the symptom) and `--lesson`
   (something true about the problem, not "try harder"). A worked attempt MUST have `--evidence`.
2. Every attempt SHOULD have `--origin`: the concrete source of the idea, naming the thing itself
   (`analogy with KM004`, `special case of C012`, `pattern in scratch/figures/f3.png`,
   `failure of S02.R01.A2`, `[Smith 2019, Lemma 3]`). "Intuition" or "standard approach" is not an origin.
   If you genuinely do not know, leave the flag out and `provenance.md` will say "(not recorded)".
3. A figure that gave or changed an idea MUST be passed as `--artifact` on the attempt it influenced.
4. Entries are never edited. A wrong entry gets `rlog.py correct --target <id> --text "..."`.
5. Every 3 closed rounds (`policy.toml [knowledge]`) you are reminded to curate: `kb.py pending` → turn
   items into cases, methods, theorems or pitfalls → `kb.py render`. This can be given to a `librarian`
   subagent.
6. When a step exceeds its round budget: narrow the scope, or close it as abandoned with a revive-if.

## Three roles: the optimistic explorer, the pessimistic red team, the synthesizer

Models differ in temperament: some overrate every approach and sink time into dead ends, others reject
most plans before trying them and explore almost nothing. The suite does not rely on the model's own
temperament. It fixes one per role. Full rules: `references/roles.md` (explorer) and the
`research-redteam` skill (red team).

- **The explorer (you, the main agent) is optimistic.** Before ranking options, write at least three
  candidate approaches, one of them a long shot (p below 0.2, large payoff). Never drop an idea only
  because it is risky or hard: drop it after a failed probe, a fired kill criterion or an unrebutted
  red-team KILL. Prefer a quick probe to an argument about whether something might work.
- **Probes are free.** A round opened without `--bet` is a probe. Nobody can veto it.
- **Anything longer than one round is a bet**, opened with `bets.py open`: what it delivers, why that
  matters, your honest probability `--p`, a budget in rounds, kill criteria fixed in advance, and a
  milestone for half the budget. Its rounds are opened with `rlog.py round open <step> --bet B##`.
- **The red team is pessimistic.** A fresh-context `red-team` subagent reviews the bet when its free
  round is spent and again when its granted rounds are spent. It gives at least three testable
  objections and a verdict: GO (with the evidence it relied on), REVISE, or KILL.
- **A KILL sends the work back; it does not end it.** Answer it with one rebuttal probe aimed at the red
  team's strongest objection, a revision, or a drop. Two KILLs in a row park the bet with a revive-if.
- **Time is capped.** `rlog.py` refuses rounds the bet has not been granted. A kill criterion that fires
  ends the bet the same round (`bets.py kill`). No bet passes `max_rounds_per_bet` (12) without the human.
- **The synthesizer generalizes.** A third role, the methodology and command team (`synthesizer` subagent,
  `references/generalization.md`), does no small proofs. Every `review_every` rounds it reads all results,
  finds families of similar claims and repeated methods (`generalize.py candidates`), states the general
  claim with the varying part as a parameter, checks it against each member, searches for a counterexample
  just outside the family, and registers it with `--generalizes`. Once proved, the instances become
  corollaries, and the provers cite the general lemma instead of re-proving cases.
- **Both sides are scored.** `bets.py calibration` says whether the explorer's probabilities are too
  optimistic and whether the red team is too harsh or too soft.

## Thinking on your own

The agent decides its own next move; the rules only govern what counts as established. Details are in
`references/thinking.md`.

- **Draw before you derive.** In P3, make at least one exploratory figure for each new object or
  inequality: plot the quantity, sweep a parameter, draw the smallest configurations. Save it in
  `scratch/figures/` next to the script that made it. Figures are how human researchers get ideas; they
  are never evidence. Kinds of figure and the GeoGebra/Desmos route are in
  `../paper-craft/references/figures/explanatory-figures.md` (paths are relative to this skill folder).
- **Conjectures** come from data, from transformations of the problem (specialize, generalize, converse,
  drop a hypothesis, …), from analogies and from failures. Register each with a credence:
  `ledger.py belief C021 --p 0.6 --why "..."`. Look for a counterexample before trying to prove it.
- **Analogies**: `kb.py analogies <keywords>` searches this project's handbook and the cross-project library.
- **Stuck**: `kb.py stuck S03` puts the failures side by side and ranks the next moves: the most uncertain
  claims, the thinking moves not yet tried (including `move:draw`), and related methods.
- **Calibration**: write `--expected` before an attempt; `rlog.py calibration` and `ledger.py calibration`
  show whether your judgement is reliable.
- **Scope**: generalize when a special case was easy and its proof did not use the special structure;
  narrow when repeated failures hit the same obstacle. Record the decision in `plan/decisions.md`.
  Changing `RESEARCH.md` requires the human.

## Hard rules

1. `results/` is written only by `ledger.py promote`. The gate refuses when: the evidence kind or level is
   insufficient; evidence that must be independent comes from the author; the latest blue-team report has
   an unresolved critical or major item; the statement or an evidence file changed after it was recorded;
   a dependency is not verified; the claim was reopened after a retraction (all earlier evidence is void).
2. "The search found nothing" is not "it does not exist". A floating-point result is not a proof.
   A theorem that is not formalised is labelled NOT FORMALISED.
3. Credences, analogies, conjectures, figures and knowledge-base entries are leads, never evidence.
4. Verification levels: V1 self-check · V2 independent review · V3 survived attack (blue team,
   counterexample search) · V4 machine-checkable (certificate, Lean) · V5 external confirmation ·
   L read in the original. The requirements per claim type are in `policy.toml`. They may be tightened;
   loosening them requires the human.
5. Red team (`research-redteam`) decides how much time a line of work gets; it never counts as evidence.
   Blue team: `research-blueteam`, run by an independent agent with fresh context. Lean: `lean-formal`.
   A Lean file counts only after `lean_audit.py verify` ends with PASS. Never report a Lean proof as
   working without that line from a run you did; if Lean is not installed, say NOT COMPILED. Lean proofs
   use only Lean core, Mathlib and what Mathlib pins, unless the user approves another library.
   Exact computation and certificates: `references/computation.md`.
6. Literature is cited for what it proves. A literature claim has `--source` (with the theorem number),
   `--ref-id` (DOI, arXiv id, ISBN or URL), `--standing`, and `--spot` checks for any formula; its gate needs
   source-read and reference-check evidence. A result that is only announced or in a preprint is used with
   `--assumes`, never `--depends`, and what depends on it is CONDITIONAL. Details: `references/integrity.md`.
7. The paper claims no more than the ledger holds: `paper_claims.py` (claim markers, sizes rated by the
   red team, counts from commands), `paper-craft/scripts/ref_audit.py` and `package_check.py` must be clean
   before the paper is shared. Scripts used as evidence assert what they claim.
8. The user's goal decides when the work is finished, not the agent's sense of having done a part.
   `goal.py done` is refused while a criterion fails; only the human can replace or narrow the goal.
9. Nothing the project made is deleted: Lean files (all of `formal/` except `formal/.lake/`), figures,
   simulation runs, code, evidence, the paper, drafts, notes and the record. Caches go through
   `keep.py tidy`; a file in the way goes to `archive/` through `keep.py archive --why`. Simulations and
   models run through `keep.py run`. The hook blocks `rm`, `git clean`, `git reset --hard` and the like on
   kept paths, and `keep.py check` (also in the Stop hook) flags anything missing.
10. The methodology holds what is worth reusing, in two halves. Prior work is collected once: run
   `kb.py prior <words>` before any literature search and record each search (`kb.py add search`); copy a
   result that matters with its source and say whether the original was read (`--lit --read-source`). An own
   theorem or method is written only through the write chain: its claim verified (blue team) and a red-team
   significance review with verdict `keep`, written without reading the blue team's report. A constant
   factor, a rescaling, a change of variables, a special case or a restatement is `log-only`: it stays in the
   log and the ledger. Details: `references/write-rules.md` §7.

## When to stop and ask the human (everything else is automatic)

- Changing the research question, a definition, the scope or the success criterion.
- Loosening `policy.toml`.
- Any action that leaves the project folder: submitting, posting, publishing, contacting anyone.
- Services that cost money or need account keys.
- A result that passed the gate contradicts an accepted result.

When you ask, give your recommended answer and the reason.

## Ending a session

Run `goal.py check-stop`: if it exits 2, do not end the session; continue with what it prints, or record a
pause it accepts (`session-limit` needs the exact command the next session starts with). Then close the open round → close every bet of a finished step (`bets.py close`) → `rlog.py render` → (at a curation point, curate and `kb.py render`) → the six
`check` commands (with `keep.py check`) → commit, with a commit message that starts with the round id. Anything not written to
a file is unknown to the next session.

## Read when needed

| File | When to read it |
|---|---|
| `references/persistence.md` | Recording the goal, what counts as done, valid reasons to pause, the Stop hook |
| `references/integrity.md` | Citations (real, proved, formulas spot-checked), the size of claims, counts from one source of truth, script assertions, submission packages |
| `references/generalization.md` | The synthesizer's job: families, lifts, checks against members, counterexamples outside the family |
| `references/thinking.md` | Choosing a direction, drawing exploratory figures, proposing conjectures, being stuck, widening or narrowing scope, recording origins |
| `references/roles.md` | The explorer's rules, bets, budgets, kill criteria, how a red-team verdict is resolved, a full cycle |
| `../research-redteam/SKILL.md` | Red-team rules: temperament, objections, verdicts, plan and paper reviews, report format |
| `references/research-log.md` | How to write log entries, ids, examples |
| `references/verification.md` | What counts as enough checking for each claim type; when to re-verify |
| `references/write-rules.md` | Full write rules for every folder; the write chain into the methodology (§7); nothing is deleted (§8) |
| `references/computation.md` | Exact computation, certificates, independent implementations, counterexample search, numerical grades |
| `references/knowledge.md` | The methodology store: entries, prior and own, searches, relations, curation, cross-project use, optional external memory tools |
| `references/project-layout.md` | Folder structure (including where figures go), what is kept and what may be deleted, large projects, adopting or migrating an old project |
| `references/methodology.md` | Methods distilled from upstream projects |
| `references/integrations.md` | Upstream skills and tools: licences, versions, installation (`scripts/install_upstream.py`) |
| `../paper-craft/references/figures/explanatory-figures.md` | Exploratory figures in P3; derivation storyboards for P8 |
| `../paper-craft/references/writing/exposition.md` | Turning `log/provenance.md` into motivation and "how we found this" remarks in P8 |
| `examples/strassen-demo/` | A small project run from start to finish |
| `examples/methodology-demo/` | The folder rules at work: a deletion caught, caches tidied, a run kept, a search reused, a result refused as routine |
