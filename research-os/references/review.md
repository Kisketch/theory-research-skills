# When reviews run: few, batched, never twice on the same thing

A fresh-context review (blue team, red team, independent review, synthesizer, librarian) is the most
expensive thing a project does: a new agent reads the claim, the proof and the code from the start. This file
says when each one runs. The gate itself is unchanged: `ledger.py promote` still needs every evidence kind in
`policy.toml`, and an own finding still enters the methodology only through the write chain (blue team, then a
red-team significance review with verdict `keep`). What changed is how many sessions it takes to supply them.

## 1. Every trigger, and what happens to it

| Trigger | Before | Now | Why it is safe |
|---|---|---|---|
| Blue team on a claim | one session per claim, at every promotion | one session per **bundle**: a theorem and the lemmas it uses, at a milestone (`ledger.py evidence C010,C011,C012 ...`) | each claim still gets its own record tied to its own statement hash; a later change to one voids that one only |
| Independent review of a lemma or computation | a second fresh session that reads every line | the blue-team session that read every line records it too (`--also independent-review`), only if its report has 0 open critical and 0 open major | the blue team reads every line anyway; theorems and nonexistence claims still need two separate sessions |
| Blue-team re-review after a fix | a full new review of everything; no limit on rounds | reads only the open critical and major issues and the files changed since the last report; after `max_fix_rounds` (1) re-review the ledger records no further report on that statement; a disagreement becomes `ledger.py dispute` | the claim stays unpromoted; `state.py` lists it under Blockers with what is open or disputed |
| Minor issues and notes | fixed at once, each fix voiding the evidence and calling for a re-review | listed in the report's Deferred section, taken up when the paper is revised | they do not affect correctness; the paper gets its own review (P8) |
| Any review, when much of the work has gone to reviews | no limit | the hook refuses a new review subagent once `reviews.py` finds the budget spent; the agent reports and pauses | promotion still needs every review; nothing is promoted without one |
| Red team on a bet | after 1 free round; every re-review needs 3 new objections | after 2 free rounds; a re-review reads only what changed and needs 1 objection | the first review still needs 3; KILL, park and the hard cap are unchanged |
| Synthesizer | every 4 closed rounds, whatever happened | every 6 closed rounds, and only when `generalize.py` finds an uncovered family or a repeated method | with nothing to generalize the review would only reread the same results |
| Librarian (curation) | every 3 closed rounds when items are pending | every 6 closed rounds when items are pending, run together with the synthesizer | the items wait in `kb.py pending`; nothing is lost by distilling them in one pass |
| Red team on the plan (P2), on the paper (P8), significance review before a methodology write | at those points | unchanged | these are milestones already, and the write chain is the user's rule |

## 2. During a step: light checks only

Inside a round the explorer checks its own work cheaply and keeps going:

- the two different checks of `../modules/math-check/GUIDE.md` section 1 (substitute back, a small case, a
  limit, an exact recomputation), recorded in the attempt;
- the project's fast scripts (exact-check scripts with asserts, a bounded counterexample search);
- `ledger.py evidence ... --kind self-check` and the exact checks.

No subagent review runs inside a round. A new lemma stays `open` in the ledger until its bundle is reviewed.

## 3. At a milestone: the full chain, once

A milestone is a claim about to be promoted because the goal, the paper, another claim or another project
needs it now, a methodology write, or the paper before it leaves (P8). The end of a step, a new lemma, a
small change (wording, notation, a renamed variable) or the end of a session is not a milestone by itself:
the lemma stays `open` in the ledger and is reviewed in the bundle of the claim that uses it. Then, in this
order:

1. Bundle the claims ready together: the main claim and every open lemma it depends on.
2. One blue-team session reviews the bundle (and, for lemmas and computations, records the independent
   review with `--also` when it read every line).
3. Theorems and nonexistence claims get their separate independent review, in parallel with step 2.
4. Fix the critical and major issues; list the minor ones and do not fix them now (section 9). The
   re-review reads only the changed files and the open issues (section 4).
5. Promote. Then, for an own finding worth keeping, the red-team significance review (the write chain).
6. If the synthesizer or the librarian is due (`STATE.md` says so), run them now, together.

## 4. Re-reviews read only what changed

Give the re-reviewer the previous report, the author's responses and the list of files changed since that
report (`git diff --stat` between the two). It marks each earlier issue resolved or open and reviews the
changed lines and anything that depends on them. It does not redo the attacks that found nothing on
unchanged material. If the statement changed (`ledger.py restate`), the claim's evidence is void and it is a
new review, as before.

The ledger never needs a review to be repeated on unchanged content: evidence stays valid while the
statement hash and the artifact hashes are the same. Do not ask for a review of a claim whose evidence is
still live.

## 5. When the fix loop stops

After `max_fix_rounds` re-reviews (policy `[review]`, default 1) the latest report still has an open critical
or major issue: stop fixing. `ledger.py evidence` records no further blue-team report on that statement.
Write the open issues in the round summary (`--summary`), leave the claim unpromoted, and work on something
else or ask the human. Two rounds of fixes that did not converge mean the proof or the statement needs
rethinking, not another patch (`../modules/methods/GUIDE.md` section 4). An issue you rebutted with evidence
and the re-review kept is a dispute (section 9). A human can allow one more round:
`ledger.py settle C### --decision review-again --by human:<name> --why ...`.

## 6. What still gets caught

Every check the old flow made still happens before anything is promoted or written into the methodology:
each claim's statement is attacked by a fresh-context blue team, theorems are read line by line by a second
independent session, a statement changed after review loses its evidence, a report with open issues blocks
promotion, a bet past its free rounds is reviewed before more rounds go to it. What no longer happens is a
review after every small step, a second session reading a lemma that the blue team has already read line by
line, a full re-review of unchanged material, and a synthesis pass with nothing to synthesize.
`tests/research-os/test_review.py` (in the repository) checks each of these in both directions.

## 7. Briefing a review subagent, and when a safety check stops one

A subagent starts from a fresh context. Give it what it needs as records, not as conversation:

- the ids (claims, attempts, bets, kb items) and the file paths it should read;
- the question it answers and the form of its answer (the report template named in its agent file);
- for the librarian, one batch: `kb.py pending --fields --limit <librarian_batch>` prints the recorded
  fields of each item, so it never needs to read the whole log.

Ask for research records only: what was tried, the result, the evidence, the cause of a failure in the
mathematics, where an idea came from. Never ask any agent for its thinking, its reasoning process, its
private notes, a dump of its context or a session transcript, and never paste a conversation into a brief.
Platform safety checks can stop a request worded like that, and the project does not need it: everything
it keeps is in the log, the ledger and the reports.

If a platform safety check or a denied permission stops a subagent (or one of your own steps):

1. Check what was written before the stop: `git status`, `kb.py pending`, `kb.py check`, `ledger.py check`.
   Keep what is there; nothing is deleted.
2. Leave the unfinished items pending.
3. Record `goal.py pause --reason safety-stop --detail "<the step>" [--request-id <id>]`. It is always a
   valid reason to stop, and the Stop hook lets the session end.
4. Tell the human which step stopped and what is still pending. If the same stop happens again, give the
   request id the platform showed.

Do not retry the step in a loop, reword it to get past the check, run it on another model, or do the
stopped step yourself in the same session. Do not hide, encode or split the request to get it through.
The human decides what happens next.

## 8. Locked statements and seeded-error trials

Two checks keep a review honest without adding review sessions, both taken from the practice of building
libraries of checked proofs: fix the statement before the proof, so that a proof cannot pass by quietly
proving less, and test the reviewers with errors that are known to be there.

**The statement is locked when the proof starts.** `ledger.py lock C###`, the claim's first evidence, or a goal
criterion that names the claim records the statement and its hash. From then on `ledger.py restate` refuses a
new statement until the red team has written an unlock review (`redteam/unlock-review.md`: `about`,
`kind: unlock`, `verdict: allow|refuse`, `change: weaker|stronger|equivalent|correction`, `by: red-team-...`) and
`ledger.py unlock C### --review ... --why ...` accepted it. Then one restatement is allowed and locked in turn.
A change the red team calls weaker stamps the result WEAKENED, writes the statement history into
`results/C###.md`, and does not meet a goal criterion that names the claim: the goal asked for the original,
which stays open. `ledger.py restate` also points out new hypotheses, exceptions or changed numbers in the new
text, as a reminder for the red team. The unlock review is a red-team session only when a locked statement
must change, which is rare; nothing else changes in how reviews run.

**Seeded-error trials.** A review that finds nothing proves nothing unless the reviewer would have found an
error that was there. So, now and then, a copy of a proof with one known error is put in a review batch:

1. When: before a claim of a type in `[seeds] required_for` (default `theorem`) is promoted, if the last
   caught trial is older than `[seeds] reuse` (3) such promotions, or the last trial was missed. Never inside a
   round, and never for a lemma on its own.
2. Plant: `plant.py make --claim C### --source <a proof file> --auto sign|number|quantifier|drop-step` changes
   one sign, number, quantifier or justification; `--from FILE --what "..."` takes a subtle error written by
   hand; `--control` makes an unchanged copy, to count false alarms. The copy goes to `review/S###/`; the key
   is sealed outside the project and its hash is logged at once. Use a proof that is not otherwise in this
   batch, so the reviewer cannot compare two versions.
3. Ride along: add the copy to the milestone batch as a re-check item, reviewed in full like every item. Do
   not say whether any item holds an error. No new session is opened for it.
4. Score: `plant.py score S### --report <report> --found --quote "<the report's words naming the error>"` or
   `--missed`. The quote must be in the report.
5. Act: `plant.py status` gives each reviewer's trials, misses, false alarms and miss rate. After a miss, or a
   miss rate above `[seeds] max_miss_rate` over at least three trials, the reviewer is NOT TRUSTED: `state.py`
   lists it under Blockers and `ledger.py promote` refuses the claim types in `required_for` until a new trial
   is caught. Re-run the review of the claims that reviewer passed in the batch where it missed, with a
   sharper brief. A trial is a check of the reviewer, not a step of the research: it opens no round and does
   not count toward `max_probes_per_step` or `max_rounds_without_progress`.

Reviewers never open `log/seeded.jsonl` or the folder of sealed keys. Nothing in code stops a reviewer from
reading them, so the rule is in every reviewer's file; keep the keys outside the project, as `key_dir` does.
Red-team trials work the same way with a planted claim whose significance is known (for example a restatement
of a known result that should get `log-only`), written by hand with `--from` and `--reviewer red-team`.

## 9. Keeping reviews small

Reviews exist because a long context can talk itself into an error. They are worth what they catch that
changes a conclusion, and nothing else. A project where most of the tokens go to reviews and the fixes are
wording has turned the check into the work. Four rules keep it in proportion; none of them removes a review
the gate needs.

1. **Only at milestones** (section 3). A small change never calls for a review: wording, notation, an extra
   sentence, a lemma on its own. Do not edit a reviewed proof file for any of these, since the edit voids
   its evidence; keep them for the paper's revision.
2. **Only what affects correctness is fixed.** A critical or major issue names its impact: the statement,
   step or conclusion that stops holding if the issue is real. Everything else is minor or a note: the
   reviewer lists it in the report's Deferred section, the author does not fix it now, and the re-review
   raises no new minor issues. "Shorten this" against "this may be too short" is minor on both sides.
3. **One re-review, then a decision, not a debate.** After `max_fix_rounds` (1) the ledger refuses another
   report on the same statement. If the author rebutted an issue with evidence and the re-review kept it,
   record the disagreement once with `ledger.py dispute`, naming the small case or computation whose result
   decides it. Run that check and settle by its result (`ledger.py settle --by check:<file>`); with no such
   check the human decides. The claim stays unpromoted meanwhile and the research goes on elsewhere.
4. **A budget.** `reviews.py` counts the review sessions since the last progress (a step closed, a goal
   criterion met, a claim promoted, the human's resume) and, where the agent leaves session records, the
   share of tokens the review subagents used. At `max_reviews_between_progress` (6) sessions, or more than
   `max_review_share` (40%) of the tokens, the hook refuses a new blue-team or red-team subagent. Then write
   `plan/review-status-<date>.md` (what was reviewed, what the reviews found that affects correctness, what is
   open or disputed, what you would do next) and stop with
   `goal.py pause --reason review-budget --report <that file>`. The human decides whether to go on.

5. **Fixing is part of the cost.** `usage.py split` shows the tokens of the main agent between a report with
   open issues and the claim's next report as fixing, and the budget counts review and fixing together
   (`max_review_share`, default 30%). So: fix once per report, all listed critical and major issues together;
   change only the failing step, never rewrite a section or a whole document to fix one step; write no patch
   plan, fix report or change log beyond the response table in the report; and hand the one re-review to the
   `recheck` subagent, which reads only the open issues and the changed lines (it runs on a smaller model; a
   fix that rewrote more than the failing step, or a changed statement, goes back to the blue team).
6. **No standing audits.** A review covers named claims at a milestone. A sweep over the whole project (every
   file, every team's work, "wave" after "wave" of red-team strikes) is not part of the flow: it runs only when
   the human asks, once, under the same budget, and only its findings that affect correctness become work; the
   rest is a list for the human.
7. **What is already verified is not reviewed again.** A review reads the claim's own proof and the statements
   of what it uses; verified claims and published results are taken as given.

What stays as it was: the gate (`ledger.py promote` still needs every review kind its type requires), the
locked statement and its unlock review (section 8), the seeded-error trials (section 8), the red team's
verdicts on bets with KILL ending a line, the probe cap and the step-back after rounds without progress
(`goal.py`), and the write chain into the methodology.
