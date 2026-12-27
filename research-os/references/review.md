# Reviews: when they run, how a fix is handled, what they may cost

A fresh-context review is the most expensive thing a project does: a new agent reads the claim, the proof and the
code from the start. It is worth what it catches that changes a conclusion, and nothing else. A project where most
of the tokens go to reviews and patches has turned the check into the work.

## 1. When

| Review | Runs | One session covers |
|---|---|---|
| Blue team (is it true?) | a claim is about to be promoted because the goal, the paper, another claim or the methodology needs it | the claim with every open lemma it uses |
| Independent review (every line read) | with the blue team, in parallel, for a theorem or a nonexistence claim | the theorem. A lemma or computation gets it from the blue-team session itself (`--also independent-review`) |
| `recheck` | once, after critical or major issues were fixed | the open issues and the changed lines |
| Red team (is it worth the time?) | a bet has used its free or granted rounds; the plan (P2); the paper (P8); an own finding before it enters the methodology | one target |
| Synthesizer, librarian | `STATE.md` says they are due | everything new, together |

Inside a round there are only light checks: two different checks of `../modules/math-check/GUIDE.md` §1, scripts that
assert what they claim, a self-check. The end of a step, a new lemma, a wording, a renamed variable or the end of a
session is not a reason to review. No review of a claim whose evidence still counts, of a proof that is already
verified, or of the whole project (a sweep runs only when the human asks, once).

## 2. The path of one claim

1. **Write the proof to `evidence/C###/proof.md`** (or `.tex`, `.lean`) and record it: `ledger.py evidence C### --kind
   self-check --by <author> --artifact evidence/C###/proof.md`. Reviews are tied to the text of the files named here.
2. **Brief the reviewers in parallel on the same text**: the `blue-team` subagent and, for a theorem, a second
   `blue-team` subagent asked for the independent review (report `blueteam/IR###-C###.md`). Neither sees the other's
   report. Add the seeded trial when one is due (§5).
3. **Record both reports as they are**, issues included: `--open-critical N --open-major N`. The ledger notes which
   files each review read (`--reviewed FILE` if it was not the self-check's).
4. **Fix every critical and major issue in one pass**, in the same file, changing only the failing step. Answer each
   issue in `evidence/C###/response-BT###.md`, three columns: issue, fixed / rebutted with evidence / limitation, where.
   Reports are never edited. Minor issues stay in the report's Deferred list until the paper is revised.
5. **One `recheck` subagent** gets the report, the response and the changed lines (`ledger.py changes C###`). Its report with nothing open brings
   the earlier self-check and independent review up to the new text: nothing is reviewed twice. If the fix changed
   more than half of the file (`recheck_max_change`) or the statement, it is a new proof: the ledger says so, and the
   full review runs again.
6. **Promote.** The gate refuses a proof that changed after its last review, however small the change.

## 3. When it does not converge

After `max_fix_rounds` (1) re-review with an issue still open, `ledger.py` records no further round on that statement.
A proof that two passes did not repair needs rethinking, not another patch (`../modules/methods/GUIDE.md` §4).

- You rebutted the issue with evidence and the reviewer keeps it: `ledger.py dispute C### --report ... --issue I3
  --severity major --author-says "..." --reviewer-says "..." --check "<the case that settles it>"`. Run the check,
  then `ledger.py settle --by check:<file>`. With no such check the human decides. Nobody argues a second round.
- Otherwise write what is open in the round summary, leave the claim open and work elsewhere. A human can allow one
  more round: `ledger.py settle C### --decision review-again --by human:<name> --why ...`.

## 4. The budget

`reviews.py` counts review sessions since the last progress (a step closed, a criterion met, a claim promoted, the
human's word to go on) and, where the agent keeps session records, the share of tokens that went to reviews and to
the fixes they asked for. At `max_reviews_between_progress` sessions or above `max_review_share` of the tokens
(`policy.toml [review]`), the hook refuses a new blue-team or red-team subagent. Then write
`plan/review-status-<date>.md` (what was reviewed, what affects correctness, what is open, what next) and
`goal.py pause --reason review-budget --report <file>`. The `recheck` of a fix is not counted and not refused: it is
what turns a review already paid for into a result.

## 5. Two checks that keep reviews honest

**The statement is locked when the proof starts** (its first evidence, `ledger.py lock`, or a goal criterion naming the
claim). Changing it needs a red-team unlock review (`redteam/unlock-review.md`: `verdict: allow`, `change:
weaker|stronger|equivalent|correction`), then `ledger.py unlock` and `restate`. A weaker statement is stamped WEAKENED,
keeps its history in the result file and does not meet a goal that named the claim.

**Seeded-error trials.** A review that finds nothing proves nothing unless the reviewer would have found an error that
was there. Before the first theorem is promoted, after a miss, and once per `[seeds] reuse` (3) theorems:

1. `plant.py make --claim C### --builtin` puts a short known proof with one error in `review/S###/`. (Or `--source` with
   the proof of a verified claim and `--auto sign|number|quantifier|drop-step`; never the proof under review, whose two
   versions could be compared. `--control` makes a clean copy, to count false alarms.) The key is sealed outside the project.
2. Give the copy to the blue team in the same batch, as one more item to review in full. Do not say whether any item
   holds an error. No extra session.
3. `plant.py score S### --report FILE --found --quote "<its words>"` or `--missed`.

After a miss the blue team is NOT TRUSTED: theorems are refused until a new trial is caught, and the claims it passed in
that batch are reviewed again with a sharper brief. Reviewers never open `log/seeded.jsonl` or the sealed keys.

## 6. Briefing a subagent, and when a safety check stops one

Give a subagent ids, file paths, the question and the form of the answer; a fixed opening first, the claim last. Ask for
research records only (what was tried, the result, the evidence, the cause of a failure). Never ask any agent for its
thinking, its private notes, a dump of its context or a transcript, and never paste a conversation into a brief:
platform safety checks can stop such a request, and the project does not need it.

If a platform safety check or a denied permission stops a subagent or one of your own steps: see what was written
(`git status`, `kb.py pending`, `ledger.py check`) and keep it; leave the rest pending; record `goal.py pause --reason
safety-stop --detail "<the step>" [--request-id <id>]`; tell the human. Do not retry it in a loop, reword it to get past
the check, run it on another model, split or hide the request, or do the step yourself in the same session.
