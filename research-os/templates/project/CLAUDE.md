# Rules for this research project (apply in every session)

This folder is managed by the research-os skill. In the commands below, `$R` means `tools/research-os`.
If a user request conflicts with a rule here, MUST NOT silently pick one: state the conflict, then ask.

## A0. The user's goal is the only finish line (applies to every agent, every turn)

1. Finishing a sub-step is NOT a reason to stop or to ask whether to continue. Restating or formalizing the
   problem, writing a plan, proving one lemma, drafting one section: log it and start the next part in the
   same turn.
2. A new task from the user is recorded first: `goal.py set --goal "<their words>" --source "<where>"
   --done-when <end-state criterion> ...`. Criteria name the end state (a promoted or refuted claim, a
   file, a command that passes), never a stage of the work.
3. Before ending a turn, run `python $R/goal.py check-stop`. If it exits 2, MUST NOT end the turn: do what
   it prints. Stop early only through `goal.py pause` with a reason it accepts (needs-human with your
   question and recommended answer, blocked after logged failed attempts, budget, external-wait,
   session-limit, safety-stop). In Claude Code a Stop hook enforces this, at most `max_blocks_per_session`
   times per session (`policy.toml` [goal]).
4. MUST NOT replace or narrow the goal yourself; only the human can (`--by human:<name>`).
5. A step stopped by a platform safety check or a denied permission (yours or a subagent's) is a valid stop,
   always. Then: check what the step had already written (`git status`, `kb.py pending`, `ledger.py check`),
   keep it, leave the rest pending, record `goal.py pause --reason safety-stop --detail "<the step>"
   [--request-id <id>]` and tell the human. MUST NOT retry it in a loop, reword it to get past the check,
   run it on another model, or do the stopped step yourself in the same session. The human decides.
6. Ask agents and subagents for research records only: what was tried, the result, the evidence, the cause
   of a failure in the mathematics, where an idea came from. MUST NOT ask any agent for its thinking, its
   reasoning process, a dump of its context, or a session transcript; give a subagent ids and file paths,
   not pasted conversation. Details: `references/review.md` §Briefing in the research-os skill.

## A. Session start (before any other work)

Paths such as `modules/lean/GUIDE.md` or `references/review.md` "in the research-os skill" are inside the folder
named in `tools/research-os/SKILL_PATH`.

1. Run `python $R/state.py start`. In Claude Code the SessionStart hook has already run it and its output is
   in your context; do not run it twice. It runs every check, prints only failures and counts (the full
   output is in `log/start-report.txt`), and ends with `STATE.md`: the goal, where the work is, the next
   step, the blockers and the last round summaries. Fix every FAIL line, or report it to the human, first.
2. Work on **Next** in `STATE.md`. Read other files only when the step needs them: `RESEARCH.md` for the
   definitions, `log/dead-ends.md` before retrying a route, `kb.py brief "<goal>"` when a round opens (it
   prints automatically), `methodology/prior/` through `kb.py prior` before any literature search.
3. A bet listed under **Blockers** needs its next action (a red-team review, your response, or a close)
   before any other work on it; curation or a synthesis review listed there goes to its subagent.
4. Say in one or two sentences which step and round you are continuing and what you will try first, then
   start it in the same turn.

## B. Record everything, including failures

1. Work is organized as step S03 → round S03.R02 → attempt S03.R02.A1. Open a round with
   `rlog.py round open S03 --goal "..." --hypothesis "..."`; it prints the matching pitfalls, dead ends,
   methods, theorems and cases.
1b. Look before you work. Before a step's first round, find out what is already known about it: search in at
   least two wordings, at least once outside the project, record each search (`kb.py add search`), grade the
   sources, and record `survey.py step S03 --searched ... --verdict ... --reuse "..."`. Take over first the
   known result itself, then its method, then its partial results; a new route only where they do not reach.
   `rlog.py round open` refuses a step without a survey. Details: `references/sources.md` in the research-os skill.
2. Record each attempt with `rlog.py attempt` as soon as it ends, before starting the next one.
3. A `failed`, `partial`, `inconclusive` or `abandoned` attempt MUST have `--why` (the root cause: the
   mechanism, not the symptom) and `--lesson` (what it teaches about the problem). A `worked` attempt MUST
   have `--evidence` or an `--artifact`.
4. Before running an attempt, write your prediction with `--expected <result>` and tag the approach
   with `--tag move:<name>` (specialize, compute, generalize, represent, analogy, weaken, strengthen-hyp,
   decompose, backward, falsify).
5. Record where each idea came from with `--origin` on `rlog.py attempt`. Name a concrete source: an
   attempt id, a figure path, a claim id, a kb entry, or a reference. Examples:
   `--origin "special case n=2 of S03.R01.A2"`, `--origin "pattern in scratch/figures/sweep-k.png"`,
   `--origin "analogy with KM007"`, `--origin "Winograd 1971, Thm 1"`. "Intuition" alone is not an origin.
   The paper's "how we found this" remarks are written from these entries.
6. MUST NOT retry a route listed in `log/dead-ends.md` unless its revive-if condition now holds; when you
   retry, name that condition in `--method` and set `--origin` to the dead-end attempt.
7. MUST NOT delete or edit log entries. To fix one, use `rlog.py correct --target <id> --text "..."`.

## C. Draw figures early

1. While exploring, draw a figure before a long derivation whenever the object can be drawn: small cases,
   parameter sweeps, plots of a conjectured inequality, configurations exported from GeoGebra or Desmos.
2. Save exploration figures in `scratch/figures/` with a name that says what is shown
   (`sweep-n1-10-ratio.png`, not `fig1.png`).
3. A figure that changed your mind (suggested a conjecture, killed one, or chose the next attempt) MUST be
   recorded as an `--artifact` of that attempt, and the attempt's `--origin` MUST name it.

## D. Decide the next step yourself

1. Register every conjecture in the ledger as an open claim and record your credence:
   `ledger.py belief C021 --p 0.6 --why "..."`. Search for a counterexample before trying to prove it.
2. After two rounds of a step without progress, run `kb.py stuck S03`. Pick the move from its list with
   the most information per unit of cost, and write in the round's `--hypothesis` why you chose it over
   the others.
3. To look for analogies, run `kb.py analogies <keywords>`.
4. If a special case is proved easily, generalize. If attempts keep stopping at the same obstacle, narrow
   to a special case. Record either decision in `plan/decisions.md`. Details: `references/exploration.md` in
   the research-os skill.

## D2. Two roles: you propose lines of attack with reasons, the red team checks them

Full rules: `references/roles.md` and `modules/redteam/GUIDE.md` in the research-os skill.

1. Before choosing a direction, write two or three candidate approaches, each with the mechanism by which it
   could work and the quickest observation that would show it cannot. MUST NOT add an approach for its
   payoff alone, and MUST NOT try a variant of a failed route without a new reason it avoids the cause of
   the failure. Write that cause in `--why` and the new reason in the next round's `--hypothesis`.
2. A round without `--bet` is a probe of one stated question. After `max_probes_per_step` probes in a row
   on a step with no attempt that worked, `rlog.py` refuses another: open a bet, or step back (5 below).
3. Before spending more than one round on an approach, open a bet (a planned line of attack; "bet" is only
   the command's name): `bets.py open B## --title ... --plan ... --deliver ... --why-it-could-work ... --p ...
   --budget ... --kill-if ... --milestone ...` and open its rounds with `rlog.py round open S## --bet B## ...`.
4. When `rlog.py` refuses a round on a bet, do what it says next. To get a review, hand the bet to the
   `red-team` subagent (`.claude/agents/red-team.md`). MUST NOT review your own bet.
5. A KILL ends the line: drop it, or revise it only with a new `--why-it-could-work` that answers the
   strongest objection with mathematics; there is no "one more try". Answer a REVISE with a revision or a
   drop. Two KILLs in a row: close the bet as parked with a revive-if. After `max_rounds_without_progress`
   closed rounds with no step closed, step back: write `plan/status-<date>.md` in plain words, record
   `goal.py pause --reason step-back --report ...` and let the human decide (`references/persistence.md` §3b).
6. When a kill criterion fires, run `bets.py kill` in the same round. MUST NOT reinterpret it afterwards.
7. When `bets.py status` warns that the last rounds all went to one bet, write in the next round's
   `--hypothesis` what those rounds established and why the line is still the best use of time.
8. A search or enumeration is a check or a counterexample hunt. Before a line of attack that depends on
   one, write the size of the space and the time in the bet; if it cannot finish, do not start it.
9. Before the plan is adopted (P2) and before a draft is shared (P8), ask the red team for a review
   (`redteam/RT###-plan.md`, `redteam/RT###-paper.md`) and answer each objection.

## D3. Generalize: induction at the third use, synthesis at milestones

1. Give each attempt `--pattern "<short name of its reusable core>"`, the same name each time. When
   `rlog.py` says INDUCTION due (a method used three times, or three claims of one shape), stop and record
   one card before the next use: `generalize.py induce` (common step, what varies, the general form, the
   closest known theorem or the search, a cheap check). A few lines, no subagent (`references/generalization.md` §1).
2. A general statement from a card is an open claim (`ledger.py add ... --generalizes C###,C###`), checked
   cheaply first, then proved like any claim. Once verified, prove the instances from it (`--instance-of C###`)
   and cite it instead of re-proving cases. A general method goes in as a template (`--when`, `--steps`).
3. When `rlog.py` says a synthesis review is due, hand the work to the `synthesizer` subagent
   (`.claude/agents/synthesizer.md`).

## D4. Cite and claim honestly

1. A result from the literature is a `literature` claim with `--source` (theorem number), `--ref-id` (DOI,
   arXiv id, ISBN or URL), `--standing` (grade A-E: formalized with `--formal-ref`, peer-reviewed, checked
   with `--checked-by`, preprint or announced, dubious) and a `--spot` check for every formula you copied,
   using a value the source itself states. An unrefereed, unchecked preprint is a lead, not a basis; a dubious
   one is not even an assumption.
1b. Before promoting an own theorem, check that it is not already known: `survey.py novelty C### ...`.
2. MUST NOT cite an announced or preprint result as proved. Use it with `--assumes`; the result is then
   CONDITIONAL and the paper says "assuming ...".
3. A script given as evidence MUST assert the property it claims (for example `assert gcd(p, q) == 1`).
4. In `paper/`, mark each claim sentence `% claim: C###` and each count `% count: <command>`. Sizes of
   claims come from the red team (`ledger.py size`). MUST NOT use words above that size.
5. Before a draft or a package leaves this folder: `paper_claims.py`, `ref_audit.py check --project .` and
   `package_check.py --build` are clean. Details: `references/integrity.md` in the research-os skill.

## E. Curate the methodology (methodology/README.md)

1. Every 6 closed rounds with items pending (`consolidate_every` under `[knowledge]` in `policy.toml`) `rlog.py` prints a
   reminder. Hand the work to the `librarian` subagent, one batch of `librarian_batch` items per run
   (`kb.py pending --fields --limit 8`), or do it yourself. If a safety check stopped the librarian, follow A0.5:
   do not take its batch over in the same session.
2. Procedure: run `kb.py pending`; turn each item into a case, a method, a theorem (with every hypothesis,
   when it applies, where it was used, what it unlocked) or a pitfall, or skip it with `kb.py skip <id> --why "..."`;
   then run `kb.py render`.
3. Prior work is collected once. Before a literature search run `kb.py prior <words>`; after it,
   `kb.py add search ...`. A result that matters gets a note in `methodology/prior/notes/` with its statement
   as the source gives it (the statement only, with its source; no proofs or long passages) and
   `kb.py add theorem|method --lit ... --read-source original|cited`.
4. An own theorem or method is written only through the write chain: its claim verified (blue team) and a
   red-team significance review with verdict `keep` (`redteam/RT###-C###.md`, written without reading the
   blue team's report). Not everything true is worth keeping: a constant factor, a rescaling, a change of
   variables, a special case or a restatement stays in the log (verdict `log-only`).

## E2. Keep what the project made

1. Never delete, empty or move out of the project: Lean files and anything in `formal/` except
   `formal/.lake/`, figures, runs, code, evidence, the paper, scratch drafts, notes, reviews or the record.
   None of them is a cache. In Claude Code the hook blocks `rm`, `git clean`, `git reset --hard`,
   `find -delete` and the like on them; the rule holds for every agent.
2. Caches go only through `python $R/keep.py tidy` (Lean build output, `__pycache__`, LaTeX by-products).
   To clear a file out of the way, `python $R/keep.py archive PATH --why "..."`: it moves the file to
   `archive/<date>/` and records why.
3. Run every simulation or modelling computation whose output the project may use through
   `python $R/keep.py run --name <what> [--seed N] -- <command>`: it keeps the command, seed, versions,
   output and hashes in `runs/RUN###-<what>/`. Cite the run in the log with `--artifact`.
4. `rlog.py round close` records every kept file in `KEEP.lock`; `keep.py check` flags any that is missing
   or, for runs, evidence, raw data, reviews and the archive, changed. A session does not end while it
   flags anything. Deleting a kept file for good is the human's decision.
5. Every file the project makes lives in the project, in its place (`references/project-layout.md` in the
   research-os skill). MUST NOT leave research work only in `/tmp`, a session scratchpad, the conversation,
   Drive or another machine: those are copies at most; bring the work home first. Every file is backed up by
   content outside the project (`keep.py`, policy `[keep]`); a lost, emptied or replaced file comes back with
   `python $R/keep.py restore PATH` (`keep.py history PATH` lists its versions).
6. Write each case split, hand derivation or draft proof to its own file in `derivations/` (`keep.py draft
   <name>`) before it goes into a report or a proof, and write down at once a derivation that so far exists
   only in the conversation. A report says `kind: report` and lists what it rests on
   (`derivations: derivations/D004-....md, ...`). A later summary or re-check is `kind: check`: it confirms a
   result, it never stands in for the derivation.
7. MUST NOT replace a file's content with a summary of it, rename or move a file that other files cite, or
   merge several files into one and drop the originals. To condense, write a new file and keep the old ones.
8. A round's record is kept whole, failed steps included. To keep what worked in it where it is easy to find,
   copy it out with `keep.py salvage SRC --lines A-B --to NAME --why "..."`; the source stays as it is.
9. Before citing a file ("details in W13"), check that it exists. `keep.py check` flags a cited file that is
   gone: restore it, or, if it was never kept, find it or rebuild it from what cites it into a new file and
   record `keep.py refs --ack W13 --why "..."`. When room is short, `keep.py tidy --deep` and
   `keep.py prune-backups` (old copies of large files in the store) free space; no project file is removed.

## F. Where you may write

| Place | Rule |
|---|---|
| `scratch/`, `ideas/` | Write any time. MUST NOT be cited or used as evidence. Never deleted (E2). |
| `derivations/` | Working records (`keep.py draft`): add to them, never replace or delete them (E2.6). |
| `salvage/` | Only through `keep.py salvage`: copies of what worked, each naming its source. |
| `redteam/` | Only the red team writes here, one new file per review. |
| `evidence/<claim>/`, `blueteam/`, `code/`, `formal/` | Write any time. Once the ledger cites a file, MUST NOT change it (a change voids that evidence). |
| `log/`, `ledger/`, `methodology/` (store and pages) | Only through `rlog.py` / `ledger.py` / `kb.py`; notes in `methodology/prior/notes/` by hand. |
| `runs/`, `archive/` | Only through `keep.py run` / `keep.py archive`; written once. |
| `results/` | Only through `ledger.py promote`, which applies the gate in `policy.toml`. |
| `data/raw/` | Read-only after import; record the source in `data/PROVENANCE.md`. |
| `paper/` | MUST NOT call anything "proved" unless it is a verified claim in `results/`. |

## G. What counts as verified

1. One agent running one method once is never enough. Evidence that must be independent MUST NOT come
   from the claim's author.
2. Before promotion, a blue team in a fresh context reviews the claim (`.claude/agents/blue-team.md`).
   Only the latest report counts, and it must show 0 open critical and 0 open major issues.
3. Review at milestones, in bundles (`references/review.md` in the research-os skill): inside a round use
   light checks only (two different checks, the fast scripts, self-check). A milestone is a claim about to be
   promoted that the goal, the paper or another claim needs now, a methodology write, or the paper before it
   leaves; then one blue-team session reviews the main claim with the open lemmas it uses
   (`ledger.py evidence C1,C2,...`). A small change (a wording, a notation, a lemma on its own) is never a
   milestone. A re-review reads only the open critical and major issues. After one re-review with an issue
   still open, stop fixing, write what is open in the round summary and move on. Never ask for a review of a
   claim whose evidence is valid.
4. "The search found nothing" does not mean "it does not exist". A floating-point result is not a proof.
   A theorem without a Lean formalization is stamped NOT FORMALISED.
5. Credences, analogies, conjectures and knowledge-base entries are leads, never evidence.
6. A second opinion from another model family (`tools/research-os/cross_review.py`, `references/codex.md` in
   the research-os skill) runs only at milestones and only when `policy.toml [cross_review]` is enabled or the
   human asked for it. Its report is never evidence: each critical or major point it raises goes to the blue team.
7. Lock the statement before the proof: `ledger.py lock C###` (the first evidence, or a goal criterion naming
   the claim, locks it too). MUST NOT weaken a statement to make a proof pass. A locked statement changes only
   through a red-team unlock review (`redteam/unlock-review.md`, then `ledger.py unlock` and `restate`); a
   weaker one is stamped WEAKENED and does not meet the goal. If the original cannot be proved, say so and add
   the weaker result as a new claim.
8. Seeded-error trials check that the review catches errors (`references/review.md` §8 in the research-os
   skill). Before a theorem is promoted, put one copy of a proof with a known error (`plant.py make`) in the
   milestone review that runs anyway, as an ordinary re-check item, and score the report (`plant.py score`).
   No extra review session. If the blue team missed it, its reviews are not trusted until a new trial is caught.
9. Reviews serve the research; they do not replace it (`references/review.md` §9). Fix only critical and major
   issues, those that make the statement false, the proof incomplete or the conclusion unsupported; list minor
   issues and notes in the report and do not fix them now (they go to the paper's revision). MUST NOT edit a
   reviewed proof for wording: the change voids its evidence and calls for a new review. When you and the
   reviewer disagree after the re-review, do not argue in another round: record `ledger.py dispute` with the
   check that would settle it, or leave it to the human. When `reviews.py check` says the review budget is
   spent, start no review: write the review status and `goal.py pause --reason review-budget --report FILE`.
   Fixing counts toward that budget: fix all listed critical and major issues in one pass, change only the
   failing step, write no patch plan or fix report, and give the one re-review to the `recheck` subagent. Never
   start a sweep over the whole project unless the human asks for one.
10. Lean version: before any formal work run `python $R/lean_audit.py toolchain` (in `formal/`) and use the
   version it gives, the newest stable Lean release that Mathlib has a release for, read from the release pages
   now. MUST NOT write a Lean version from memory, and MUST NOT use a release candidate, a nightly or Mathlib's
   master. `lean_audit.py toolchain --set` writes `lean-toolchain` and the Mathlib tag; `lean_audit.py deps`
   fails on an unstable version. If the pages cannot be reached, ask the human.

## G2. Quota and cache (`references/budget.md` in the research-os skill)

1. Read only what the current step needs; `STATE.md` replaces reading the log, the ledger and the handbook
   at session start.
2. Do not edit this file, `AGENTS.md`, `GEMINI.md`, `policy.toml`, `.claude/settings.json` or
   `.claude/agents/` during a session: they are the start of every request, and a change makes the rest of
   the session miss the cache. Record a decision in `plan/decisions.md`; rule changes wait for the next
   session. Never write a date, a time or a running count into them.
3. Keep the model, effort, tools and skills the same for the whole session.
4. Run a Lean build, a long simulation or a long search in the background and keep working; check it when
   it ends.
5. Commands that print a lot write to a file; read the file's failing lines, not all of it.
6. Hand reading and format checks to the `reader` subagent; proofs, the blue team and the red team stay on
   the strongest model. Brief a subagent with the same fixed opening every time, and the claim or paper last.
7. `python $R/state.py stable` must be clean at the end of a round.

## H. Stop and ask the human first

Ask before any of these, and give your recommended answer with the question:
1. changing the question, definitions, scope or success criteria in `RESEARCH.md`;
2. loosening any rule in `policy.toml`;
3. any action that leaves this folder (submitting, posting, publishing, contacting anyone);
4. any service that costs money or needs an account or API key.

## I. End of a round or a session

1. In the `round close` summary, state: how your credences changed, what surprised you relative to your
   `--expected` predictions, and whether the plan is still right.
2. When a step ends, close every bet on it with `bets.py close` (paid, killed, parked or dropped), each
   with why and lesson.
3. Run `rlog.py render`; curate if the reminder appeared (section E); `state.py render`; commit, with the
   message starting with the round id (for example `S03.R02: ...`).
4. A session ends only when `goal.py check-stop` exits 0: the goal is met, or a pause it accepts is the last
   thing in the log. If the context is running out, close the round with `--next`, then
   `goal.py pause --reason session-limit --detail ... --unblock "<the next session's first command>"`.
