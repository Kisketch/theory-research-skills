# How to do each step (the chair's job)

The commands are in `SKILL.md`; `rp.py status` prints the next one at any time. Each seat is a **fresh subagent** (or
another model, `external.py`) that sees only its brief: that is what makes the reviews independent. Give proof,
statement and formal the strongest model you have.

## R0 Intake

`init` records the sha256 of every file (the report is tied to this version), picks the venue profile from `--venue`
(`venues.md`; override with `--profile`), lists text addressed to reviewers or AI, or hidden, in `integrity.md`, and
picks the seats by what the folder holds. Ask the author for the venue if it is not given: the bar depends on it. Edit
`panel.toml` if a seat is not needed. The report's language is `--lang zh` (default) or `en`.

## R1 Claim map

Read the submission once, front to back, keeping a running list (this is what lets a seat see an
inconsistency between page 3 and page 30). Write:

- `claims.json`: every load-bearing claim, each `{"id", "kind", "label", "statement", "location",
  "depends_on", "headline", "formal", "formally_verified_claimed"}`. `statement` is copied verbatim.
  `headline` marks what the abstract and introduction promise. `kind`: theorem, lemma, proposition,
  corollary, numerical, empirical, physical, algorithm, patent-claim. `formal` is the name of the formal
  theorem if there is one. Leave out remarks and background results that nothing uses.
- `notation.md`: every symbol and defined term, where it is defined, and conventions.

You write the map, not the verdict: copy, do not judge. The statement seat checks the map against the paper; if its
report has `aside: MAP: ...` (`xexam plan` prints such lines), fix `claims.json` and run `claims check` first.

## R2 Soundness panel

One subagent per soundness seat in `panel.toml`, all started together (Claude Code: one Agent call per seat in the same
message). `rp.py brief SEAT` writes the brief to `briefs/SEAT.txt`: tell the subagent to read that file and do what it
says. Each seat writes `reports/SEAT.md` and runs `rp.py check SEAT` itself.

A second opinion from another model family is optional: `external.py run proof --with codex --yes`, only when the author
agreed to send the text to that provider. Its points enter the same cross-examination.

## R3 Cross-examination (`crossexam.md`)

Merge what is one problem first: the plan lists the points that name the same claim. `xexam brief` then writes one brief
per session. Do not start another round, and do not overrule a seat yourself: you have no evidence of your own.

## R4 Gate

- A confirmed fatal point: **score 0, sent back** (`reject-resubmit`). Skip R5: layout and figures are not worth
  reviewing before the theory holds.
- A disputed fatal point: **on hold**. The report puts the dispute first, with the check that would decide it.
- No fatal point: the gate passes; confirmed major points cap the score at 59 and force a major revision.

## R5 Design panel (only if the gate passed)

Briefs for `novelty` and `presentation`, two subagents in parallel; then `xexam plan` again (a "this is known" point from
the novelty seat is major and is cross-examined), `xexam brief`, `xexam close`, `verdict`.

## R6 Report

`REPORT.md` opens with any integrity flag, the decision, the score, whether the work meets the venue's bar, and the
venue's own form; then every fatal point (which claim fails, which step, the evidence, the repair), major, disputed,
formal files, minor, design, refuted points, what each seat checked and did not, and a revision roadmap. Give the author
the report as it is; your summary to them is its first lines.

## Re-review after the author revises

`rp.py init <submission> --out <new review folder> --previous <old review folder>` carries the claim map over (update it
if statements changed). Each brief lists only the changed files and asks the seat to mark every previous fatal and major
point `resolved` or `open`. After `rereview_rounds` (2) re-reviews that leave a point open, stop and give it to the author
as it stands. Nothing is re-reviewed unless the author changed it.

## When to stop and ask the author

The venue is unknown; the submission folder is missing what the paper relies on (the code, the formal files, an
appendix); a seat was stopped by a platform safety check or a denied permission (keep what it wrote, never retry or
reroute it); anything that would leave the machine.
