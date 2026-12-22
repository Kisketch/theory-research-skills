# Goal discipline: keep going until the user's goal is met

![The continuation loop: after every sub-step, check the goal; stop only for a reason goal.py accepts](figures/continuation-loop.png)

## The failure this prevents

Some models split a task into small parts, finish the first part, report it, and wait to be told to go
on. Asked to solve a problem, such a model restates the problem, writes it in formal notation, says
"I have formalized the problem; shall I continue?", and stops. The user asked for a solution, not a
restatement. Every stop like this costs the user a message, and when the user is away the work sits
idle for hours.

The rule is simple: **the user's goal is the only finish line.** A finished sub-step is a point to log
and move on from, never a point to stop at.

## 1. Record the goal before you start

At the start of a task (in a research-os project, in P0), write the user's request in their own words
and the conditions that will show it is done:

```bash
python $R/goal.py set --goal "decide whether every planar graph with property P has ..." \
       --source "user message 2026-12-19 06:08" \
       --done-when "claim:C004 OR claim:C004=refuted" \
       --done-when "file:paper/main.pdf" \
       --done-when "cmd:python $R/ledger.py check"
```

A criterion describes the **end state the user asked for**, and the files must be able to show it.

| Weak criterion (a step on the way) | Strong criterion (the end state) |
|---|---|
| `judge:formalize the problem` | `claim:C004 OR claim:C004=refuted` (the question is settled) |
| `judge:write a plan for the proof` | `file:results/C004.md` (the proof passed the gate) |
| `judge:outline the paper` | `file:paper/main.pdf` and `cmd:python paper/check.py` |
| `judge:understand the literature` | `judge:the related-work section cites every result we use` plus `file:paper/refs.bib` |

`goal.py set` warns when a criterion reads like an intermediate step, and when every criterion is a
judgement that no file can show. Only the human can replace or narrow an open goal (`--by human:<name>`).

## 2. Work through the sub-steps without stopping

Splitting a task into parts is how you plan, not where you stop. When a part is done:

1. log it (`rlog.py attempt ...`, `round close --next ...`),
2. run `goal.py next`,
3. start the next part **in the same turn**.

These are not reasons to stop, and the Stop hook refuses them:

| What the agent says | What it should do instead |
|---|---|
| "I have formalized the problem. Shall I proceed?" | Proceed. The user asked for the solution. |
| "Here is my plan: 1. … 2. … 3. … Let me know if this looks good." | Do step 1, then 2, then 3. Ask only if a step needs a decision that only the human can make. |
| "I proved Lemma 1. Next I will prove Lemma 2." (then stops) | Prove Lemma 2. |
| "This is a hard problem; here is a summary of the difficulties." | Pick the route with the best reason to work. If it fails, write why in the mathematics and say why the next route avoids that cause before trying it. |
| "I've drafted the introduction. Would you like me to write the rest?" | Write the rest. |
| "Due to the complexity, I'll stop here." | Complexity is not a reason. Use `kb.py stuck` to find what the failures share, or record a `blocked` pause after logged failures. |

Progress reports go in the log, which the human can read at any time. If the human is watching, a
one-line progress note is fine, and then you keep working.

## 3. The only valid reasons to stop early

Record the reason with `goal.py pause`; the script checks each one.

| `--reason` | When | What `goal.py` requires |
|---|---|---|
| `needs-human` | A decision only the human can make: the question, a definition, the scope, loosening a rule, anything that leaves the project folder, money, accounts | `--question`, with your recommended answer |
| `blocked` | Every route you can think of has failed | at least 2 logged failed attempts since the goal or the last pause, `--tried`, `--unblock` |
| `budget` | A bet or a step has used its budget and the red team or the policy says stop | `--detail` naming the budget |
| `external-wait` | A long computation or an outside reply is pending | `--detail` naming what you wait for |
| `session-limit` | The context or the session is running out | `--unblock` with the exact command the next session starts with |
| `step-back` | `max_rounds_without_progress` rounds closed with no step closed (§3b) | `--report`: a plain status report of at least 80 words |
| `safety-stop` | A platform safety check or a denied permission stopped a step (yours or a subagent's) | `--detail` naming the step (three words are enough), `--request-id` if one was shown. Always valid |

A pause holds only until the next piece of work is logged. After that, the agent must either reach the
goal or record a new pause.

Before you use `blocked`, run `kb.py stuck <step>` and try its top suggestion.

## 3b. Step back when nothing closes

Keeping going is not the same as making progress. After `max_rounds_without_progress` closed rounds
(`policy.toml` [goal], default 8) with no step closed and no goal criterion met:

- `rlog.py round open` refuses a new round, and the Stop hook stops sending the agent back for another
  variant;
- write `plan/status-<date>.md` in plain words: what is proved, what is missing, why each remaining part is
  hard, whether the current strategy can finish and roughly what it would cost;
- record `goal.py pause --reason step-back --detail "..." --report plan/status-<date>.md`, give the human the
  report, and stop;
- rounds open again after the human decides: `goal.py resume --by human:<name> --decision "..."`. Only the
  human runs this. Before you use
`needs-human`, check whether `RESEARCH.md`, `plan/decisions.md` or the policy already answers the
question.

A stop by a safety check or a denied permission is never something to work around. Check what the stopped
step had already written and keep it, leave the rest pending, record the `safety-stop` pause and tell the
human. Do not retry it in a loop, reword it, run it on another model or take the step over yourself in the
same session (`review.md` §7). The goal discipline in this file never overrides that.

## 4. Before ending any turn

Ask yourself, in this order:

1. Is the user's goal met? (`goal.py check-stop` says so.) If yes, run `goal.py done` and report.
2. If not: is there a decision only the human can make? Then pause with `needs-human` and ask it.
3. If not: have I tried every route I can think of, with failures logged? Then pause with `blocked`.
4. Otherwise: keep working.

## 5. How the rule is enforced

- **Claude Code:** the project's `.claude/settings.json` registers `stop_gate.py` as a Stop hook. Each time
  the agent tries to end its turn, the hook runs `goal.py check-stop`; when the answer is no, Claude Code
  sends the agent back to work with the unmet criteria and the last recorded next step. If the agent tries
  to stop three times in a row (`max_idle_blocks`) without logging any new work, the hook lets it stop and
  records a `goal_stall` event, which `goal.py status` and the red team report. In one session it sends the
  agent back at most `max_blocks_per_session` times (20 by default, even while work is being logged); then
  it lets the session end and records `goal_session_cap`. The next session is started by the human. Lower
  the number, or set 0 to turn automatic continuation off, if you want shorter unattended runs.
- **Other agents** (Codex, Gemini CLI, Cursor, ...) read `AGENTS.md` or `GEMINI.md`, which repeat the rule:
  run `goal.py check-stop` before ending a turn and do what it prints.
- **The record:** every goal, pause, stall and finish is an event in the hash-chained log, so a lazy stop
  is visible to the next session and to the human.

The hook was tested by feeding it the JSON that Claude Code sends; the tests are in
`tests/research-os/test_goal.py`.
