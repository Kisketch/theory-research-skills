# Goal discipline: keep going until the user's goal is met

Asked to solve a problem, some models restate it in formal notation, say "I have formalized the problem; shall I
continue?" and stop. The user asked for a solution. **The user's goal is the only finish line**: a finished sub-step is
a point to log and move on from, never a point to stop at.

## 1. Record the goal before you start

```bash
python $R/goal.py set --goal "decide whether every planar graph with property P has ..." \
       --source "user message 2026-12-19 06:08" \
       --done-when "claim:C004 OR claim:C004=refuted" --done-when "file:paper/main.pdf"
```

A criterion describes the end state the user asked for, and the files must be able to show it:

| Weak (a step on the way) | Strong (the end state) |
|---|---|
| `judge:formalize the problem` | `claim:C004 OR claim:C004=refuted` |
| `judge:write a plan for the proof` | `claim:C004` |
| `judge:outline the paper` | `file:paper/main.pdf` and `cmd:python paper/check.py` |

`goal.py set` warns about criteria that read like intermediate steps. Only the human can replace or narrow an open goal
(`--by human:<name>`).

## 2. Work through the sub-steps without stopping

When a part is done: log it, `goal.py next`, start the next part in the same turn. These are not reasons to stop:
"shall I proceed?", "here is my plan, does it look good?", "I proved Lemma 1, next I will prove Lemma 2", "this is a hard
problem; here is a summary of the difficulties", "due to the complexity I'll stop here". Take the step you just named.
If it is hard, pick the route with the best reason to work; if it fails, write the cause and say why the next one avoids it.

## 3. The only valid reasons to stop early

`goal.py pause --reason R --detail "..."` checks each one:

| `R` | When | What it requires |
|---|---|---|
| `needs-human` | a decision only the human can make: the question, a definition, the scope, loosening a rule, anything that leaves the folder, money, accounts. First check that `RESEARCH.md` or `plan/decisions.md` does not already answer it | `--question`, with your recommended answer |
| `blocked` | every route you can think of has failed; `kb.py stuck <step>` tried | 2 logged failed attempts since the goal or the last pause, `--tried`, `--unblock` |
| `budget` | the usage or compute budget is used up | `--detail` naming the budget |
| `external-wait` | a long computation or an outside reply is pending | `--detail` naming it |
| `session-limit` | the context or the session is running out | `--unblock` with the exact command the next session starts with |
| `review-budget` | the review budget is spent (`review.md` §4) | `--report` |
| `step-back` | `max_rounds_without_progress` (8) rounds closed with no step closed and no criterion met | `--report`: at least 80 plain words on what is proved, what is missing, why it is hard, whether this strategy can finish. New rounds open again after the human's `goal.py resume --by human:<name> --decision "..."` |
| `safety-stop` | a platform safety check or a denied permission stopped a step (`review.md` §6) | `--detail` naming the step. Always valid, never worked around |

A pause holds until the next piece of work is logged.

## 4. How it is enforced

- **Claude Code, Codex (after `/hooks`):** `stop_gate.py` runs when the agent tries to end its turn and sends it back with
  the unmet criteria, or with the kept files that are missing (`keep.py check`). After three refusals in a row with no new
  work logged (`max_idle_blocks`), or `max_blocks_per_session` (20) in one session, it lets go and records it. 0 turns
  automatic continuation off.
- **Other agents** run `goal.py check-stop` before ending a turn and do what it prints (`AGENTS.md`).
- Every goal, pause, stall and finish is in the hash-chained log, visible to the next session and the human.
