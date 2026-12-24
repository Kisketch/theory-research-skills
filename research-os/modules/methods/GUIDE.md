<!-- research-os module `methods`. Paths below are relative to this module's folder. -->
# Ways of working: clarify, plan, run, debug, finish

Load this module when you frame a problem with the human (P0), write a plan (P2), run code or scripts and
something breaks (P3), split work across subagents, or are about to say that something is done. It is short
on purpose: the research rules themselves are in `../../SKILL.md` and the project's `CLAUDE.md`.

## 1. Clarify before working (P0)

- Look first: read the project, the methodology (`kb.py prior`), the log and the human's earlier words. Ask
  only what these do not answer. Facts are yours to find; decisions are the human's.
- Map the open decisions as a tree: each answer settles some and opens others. Ask, in one message, every
  question whose prerequisites are already settled, numbered, each with your recommended answer, worded so
  that "yes" accepts it. Then recompute the tree and ask the next round.
- Stop when every branch is settled and nothing is silently assumed. Play the result back in a few lines
  (question, definitions, success criterion, scope) and record it in `RESEARCH.md` and with `goal.py set`.
- Size the work: if the question is really several projects, say so and agree which one comes first.

### 1b. Questions back to the human, after the literature (end of P1, before P2)

The human usually knows more about why the project is worth doing than they have said. Once the closest sources
are read and side by side (`kb.py table`), ask them questions instead of proposing a plan. This round settles the
research question, the one contribution and the outline of the paper; `plan/questions.md` holds the questions.

- Ask three or four questions at a time, each tied to what the table shows ("Smith 2021 already gets the bound
  for n = 4: what does your idea give that their method cannot?"). Name the source by its note key.
- Push back on a vague answer once, with the specific case that makes it vague. Do not answer for the human and
  do not argue them into your view; when you disagree, say so once with your reason and record both.
- Record their answers in their own words in `plan/questions.md`, and your own assessment under a separate
  heading. Then play back the question, the one contribution, what would refute it, and the smallest case that
  tests it, and write them into `RESEARCH.md` once the human agrees.
- Skip the round only when the human says so; record that in `plan/decisions.md`.

## 2. Plan (P2)

- Put the riskiest step first: the one most likely to make the whole approach fail.
- Break the plan into steps that each end in something checkable (a claim, a figure, a script that passes).
  A step that cannot be checked is too big or too vague.
- For each step write what it needs, what it produces, how it will be checked, and what would make you stop.
- Read the plan once as a reviewer before starting: missing steps, steps in the wrong order, checks that do
  not check anything. Then the red team reviews it (`../redteam/GUIDE.md`).

## 3. Run the plan

- Take one step at a time: do it, check it as the plan says, record the attempt (`rlog.py attempt`), then move
  on. Do not batch several steps and check them together at the end.
- When reality differs from the plan, stop and update the plan before continuing; do not drift.
- "Done" for a step means its check passed now, in this session, and you saw the output.

## 4. Debugging: root cause before fixes

1. Reproduce the failure reliably, with the smallest input you can find. Read the whole error message.
2. Look at what changed since it last worked (`git diff`, the log, versions).
3. Form one hypothesis about the cause; test it with the smallest change that would confirm or refute it.
   Change one thing at a time.
4. Fix the cause, not the symptom, and add a test or an assert that would have caught it.
5. If three fixes in a row have failed, stop fixing: the approach or your model of the code is wrong. Write
   down what you know, question the design, and record the attempt as failed with the reason.

Never make a check pass by weakening it (loosening a tolerance, skipping a case, catching and ignoring an
exception). That turns a found error into a hidden one.

## 5. Finish: fresh evidence before "done"

Before saying anything is finished, fixed, passing or proved: run the command that shows it, now, and read
the output. A result from an earlier session, a subagent's report or "it should work" is a claim, not
evidence. Say exactly what you ran and what it printed; if something was not checked, say that.

## 6. Splitting work across subagents

- Split only work that is independent: separate claims, separate literature questions, separate failing
  tests. Work that shares files or state stays in one agent.
- Brief each subagent with everything it needs and nothing else: the goal, the files, the constraints, what to
  return and in what form, and the fixed opening from `../../references/budget.md` section 3. It cannot see
  your conversation.
- Read every report, check for conflicts between them, and verify the key claims yourself before relying on
  them. A subagent's summary is a lead until checked.
- Reviews (blue team, red team, independent review) always run in a fresh context, as the rules require.

## 7. Code: the smallest complete change

- Does it need to exist? Do not add options, abstractions or features nobody asked for.
- Reuse what the project already has (a script in `tools/research-os/`, a helper in `code/`) before writing
  new code; then the standard library; a new dependency last, and only with a reason.
- Change only the lines the task needs, in the style around them. A research script is read by a reviewer:
  plain, short and with asserts beats clever.
- Before you change a script that others use, find every caller and every file it writes.
