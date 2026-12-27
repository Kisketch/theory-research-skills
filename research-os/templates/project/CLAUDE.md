# Rules for this research project (apply in every session)

The research-os skill manages this folder. `$R` is `tools/research-os`; the skill's own folder is named in
`tools/research-os/SKILL_PATH`, and `references/...` and `modules/...` below are inside it. Each rule stands here
once. Where a tool refuses a step, it prints what to do instead: do that. If a user request conflicts with a rule,
MUST NOT silently pick one: state the conflict, then ask.

## 1. The user's goal is the only finish line

1. Record a new task first, in the user's words: `goal.py set --goal "..." --source "..." --done-when <end state>`.
   A criterion names the end state (a promoted or refuted claim, a file, a command that passes), never a stage.
2. Finishing a sub-step (restating the problem, a plan, one lemma, one section) is NOT a reason to stop or to ask
   whether to continue. Log it and start the next part in the same turn.
3. Before ending a turn, `python $R/goal.py check-stop` must exit 0. Stop early only through `goal.py pause` with a
   reason it accepts (`references/persistence.md` §3). Only the human replaces or narrows the goal.
4. A step stopped by a platform safety check or a denied permission is always a valid stop: keep what it wrote,
   leave the rest pending, `goal.py pause --reason safety-stop --detail "<the step>"`, tell the human. MUST NOT
   retry it, reword it, run it on another model or do it yourself in the same session.

## 2. Start of a session

Run `python $R/state.py start` (in Claude Code the hook has already done it; its output is in your context). Fix
each FAIL line or report it, clear what is under **Blockers**, then say in a sentence what you will try and work on
**Next**. Read any other file only when the step needs it.

## 3. A round: look, try, record

1. Work is step S03 → round S03.R02 → attempt S03.R02.A1 (`rlog.py`). Record each attempt as soon as it ends. One
   that did not work needs `--why` (the cause in the mathematics, not the symptom) and `--lesson`; one that worked
   needs `--evidence` or `--artifact`. `--origin` names where the idea came from (an attempt, a figure, a claim, a
   source); the paper's motivation is written from it. Predict the result with `--expected`.
2. Look before you work. Before a step's first round, search what is known, in two wordings, at least once outside
   the project, grade the sources, and record it with `survey.py step` (`references/sources.md`). Take over the known
   result first, then its method, then its partial results; try a new route only where they do not reach.
3. Draw before a long derivation whenever the object can be drawn (small cases, a parameter sweep), in
   `scratch/figures/`. A figure that changed your mind is an `--artifact` of that attempt.
4. MUST NOT retry a route in `log/dead-ends.md` unless its revive-if now holds; name the condition.
5. Entries are never edited or deleted; `rlog.py correct` adds a correction.
6. Give each attempt `--pattern "<core of the method>"`, the same name each time. At the third use the tool asks for
   an induction card before the next one: the common step, what varies, the general form, the closest known theorem,
   a cheap check (`references/generalization.md`). Prove the general claim, then cite it for the instances.

## 4. Lines of attack: a reason first, then a limit

1. Before choosing a direction, compare two or three approaches by the mechanism that could make each work and the
   quickest observation that would show it cannot. MUST NOT try a variant of a failed route without a new reason it
   avoids the cause of the failure. A search that cannot finish in the time you have is not started.
2. A round without `--bet` is a probe of one question. An approach that needs more than two rounds is a bet:
   `bets.py open` with `--why-it-could-work`, a budget and kill criteria (`references/roles.md`). The `red-team`
   subagent reviews it when its free rounds are spent. A KILL, or a kill criterion that fires, ends the line.
3. Register a conjecture as an open claim with a credence (`ledger.py belief`) and look for a counterexample before
   proving it. Two rounds without progress: `kb.py stuck S03` ranks the next moves.
4. After `max_rounds_without_progress` rounds with no step closed, write a plain status report, record
   `goal.py pause --reason step-back --report FILE` and let the human decide.

## 5. What counts as verified

1. `results/` is written only by `ledger.py promote`. One agent running one method once is never enough, and evidence
   that must be independent MUST NOT come from the claim's author.
2. "The search found nothing" is not "it does not exist"; floating point is not a proof; credences, analogies,
   figures and methodology entries are leads. A script used as evidence MUST assert the property it claims.
3. The statement is locked when its proof starts. MUST NOT weaken it to make a proof pass: a change needs a red-team
   unlock review, and a weaker result is a new claim or is stamped WEAKENED.
4. Lean: take the version from `lean_audit.py toolchain` (the newest stable release Mathlib has a release for, read
   from the release pages now), never from memory, never a release candidate or nightly. A Lean proof counts after
   `lean_audit.py verify` prints PASS; an unformalised theorem is stamped NOT FORMALISED.
5. Literature: a claim of type `literature` with its source, theorem number, `--ref-id` and standing. An unrefereed,
   unchecked preprint is a lead or an assumption (`--assumes`, the result is CONDITIONAL), never a basis; a dubious
   source is neither. Before an own theorem is promoted, `survey.py novelty`.
6. In `paper/`, call proved only what is verified in `results/`, and mark each claim `% claim: C###`. Before a draft
   leaves the folder: `paper_claims.py`, `ref_audit.py` and `package_check.py` are clean (`references/integrity.md`).

## 6. Reviews: few, at milestones, only for correctness (`references/review.md`)

1. Inside a round: light checks only (two different checks, fast scripts). A review runs when a claim is about to be
   promoted because the goal, the paper or another claim needs it: one `blue-team` session for the claim with the
   open lemmas it uses, and for a theorem one independent review in parallel. Never for a wording, a lemma on its own
   or a claim whose evidence still counts.
2. Fix only critical and major issues, all in one pass, changing only the failing step, in the proof file itself.
   Minor issues are listed; do not fix them now. No patch plans, fix reports or sweeps over the whole project.
3. Then one `recheck` of the changed lines. Its clean report carries the earlier reviews over to the fixed text.
   Still open after that: `ledger.py dispute` or leave the claim open, and work on something else.
4. When the review budget is spent, start no review: write the status and `goal.py pause --reason review-budget`.
5. The first theorem, and every third after it, carries a planted error in its review (`plant.py make --builtin`).
6. Ask agents for research records only (what was tried, the result, the evidence, the cause), never for their
   thinking, a context dump or a transcript. Give a subagent ids and file paths, not conversation.

## 7. Files: nothing the project made is deleted

1. Lean files (all of `formal/` except `formal/.lake/`), figures, runs, code, evidence, drafts, notes, reviews and the
   record are never deleted, emptied or moved out. Caches go with `keep.py tidy`; a file in the way goes to
   `archive/` with `keep.py archive PATH --why "..."`. A lost file comes back with `keep.py restore`.
2. Everything lives in the project, in its place (`references/project-layout.md`), not in `/tmp`, a session
   scratchpad, the conversation or a drive.
3. Write each case split, hand derivation or draft proof to its own file (`keep.py draft NAME`) before it goes into a
   report. MUST NOT replace a file with a summary of it or merge files and drop the originals. A report lists its
   sources (`kind: report`, `derivations: ...`). What worked in a round is copied out with `keep.py salvage`.
4. Simulations and models whose output may be used run through `keep.py run --name NAME [--seed N] -- COMMAND`.
5. Only the tools write `log/`, `ledger/`, `results/`, `runs/`, `archive/` and the methodology pages. Reviews and
   `data/raw/` are written once. Proofs in `evidence/C###/` are corrected in place until the claim is verified, then
   frozen.

## 8. The methodology (`methodology/`, `references/knowledge.md`)

Two halves: prior work, collected once (`kb.py prior` before a search, the search recorded after it, statements with
their source), and own findings, written only for a verified claim that the red team's significance review says to
`keep`. A constant factor, a rescaling, a special case or a restatement stays in the log. When a reminder says
curation or synthesis is due, hand it to the `librarian` or `synthesizer` subagent.

## 9. Quota and cache (`references/budget.md`)

1. MUST NOT edit this file, `AGENTS.md`, `GEMINI.md`, `policy.toml` or `.claude/` during a session, nor switch model,
   effort, tools or skills: they are the start of every request. Decisions go to `plan/decisions.md`.
2. Proofs, derivations, Lean and reviews stay on the strongest model; reading, commands and format checks go to the
   `reader` subagent. Long builds and searches run in the background; long output goes to a file (`state.py quiet`).

## 10. Stop and ask the human first, with your recommended answer

Changing the question, a definition, the scope or the success criterion; loosening `policy.toml`; anything that leaves
this folder (submitting, posting, contacting anyone); a service that costs money or needs an account; a second opinion
from another model family (`cross_review.py`) that `policy.toml` does not already allow; a verified result that
contradicts an accepted one.

## 11. End of a round, a step, a session

`round close --summary` says what changed, what surprised you and whether the plan still holds; `--next` is the first
thing the next session does. It renders the log, records every kept file and refreshes `STATE.md`. Commit, starting
with the round id. At the end of a step close its bets, each with why and lesson. When the context runs out, close the
round and `goal.py pause --reason session-limit --unblock "<the next session's first command>"`.
