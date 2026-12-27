# The review, step by step (the chair's job)

You, the agent running the skill, are the **chair** (the handling editor). You do not review. You set up the
review, brief the seats, run the cross-examination and write the report from what the seats found. Each seat
is a **fresh subagent** (or another model, `external.py`) that sees only its brief: that is what makes the
reviews independent.

```
R0 intake -> R1 claim map -> R2 soundness panel (parallel, blind) -> R3 cross-examination -> R4 gate
   gate fails: score 0, report, stop       gate passes: R5 design panel (novelty, presentation) -> R6 report
```

## R0 Intake

```bash
python <skill>/scripts/rp.py init <submission folder> --venue "<venue>" [--kind patent] [--lang en]
```

It records the sha256 of every file (the report is tied to this version), picks the venue profile from
`--venue` (`references/venues.md`; override with `--profile`), lists any text addressed to reviewers or AI,
or hidden, in `integrity.md`, and picks the seats: proof and
statement always; computation if there is code or data; formal if there are Lean/Coq/Isabelle files; artifact (materials and
reproduction) with either; patent
for `--kind patent`; novelty and presentation after the gate. Ask the author for the venue if it is not
given: the bar depends on it. Edit `panel.toml` if a seat is not needed.

## R1 Claim map

Read the submission once, front to back, keeping a running list (this is what lets a seat see an
inconsistency between page 3 and page 30). Write:

- `claims.json`: every load-bearing claim, each `{"id", "kind", "label", "statement", "location",
  "depends_on", "headline", "formal", "formally_verified_claimed"}`. `statement` is copied verbatim.
  `headline` marks what the abstract and introduction promise. `kind`: theorem, lemma, proposition,
  corollary, numerical, empirical, physical, algorithm, patent-claim. `formal` is the name of the formal
  theorem if there is one. Leave out remarks and background results that nothing uses.
- `notation.md`: every symbol and defined term, where it is defined, and conventions.

```bash
python <skill>/scripts/rp.py claims check
```

You write the map, not the verdict: copy, do not judge. The statement seat checks the map against the paper;
if its report has `aside: MAP: ...`, fix claims.json and run `claims check` before the cross-examination
(`rp.py xexam plan` prints such lines).

## R2 Soundness panel

For each soundness seat in `panel.toml`, `rp.py brief SEAT` prints the brief; give it to a fresh subagent
(Claude Code: one Agent call per seat, all in the same message so they run in parallel; other tools: research-os's
agent notes, or `external.py` for another model family). Give the strongest model
to proof, statement and formal. Each seat writes `reports/SEAT.md` and runs `rp.py check SEAT` itself.

Optional second opinions: `external.py run proof --with codex --yes` (only when the author agreed to send the
text to that provider). Their points enter the same cross-examination.

## R3 Cross-examination

```bash
python <skill>/scripts/rp.py xexam plan        # lists every fatal and major point, its verifier, and likely duplicates
python <skill>/scripts/rp.py merge proof-F2 statement-F1    # if two seats found the same problem
python <skill>/scripts/rp.py xexam brief proof-F1 verifier  # one subagent each,
python <skill>/scripts/rp.py xexam brief proof-F1 defender  # all in parallel
python <skill>/scripts/rp.py xexam close       # settles each point; says if a verifier must reply once
```

The rules are in `crossexam.md`: one verifier, one defender, at most one reply, then settled. Do not start
another round. Do not overrule a seat yourself: you have no evidence of your own.

## R4 Gate

```bash
python <skill>/scripts/rp.py verdict
```

- A confirmed fatal point: **score 0, sent back** (`reject-resubmit`). Skip R5: layout and figures are not
  worth reviewing before the theory holds. Go to R6.
- A disputed fatal point: **on hold**. Go to R6; the report puts the dispute first, with the check that would
  decide it.
- No fatal point: the gate passes; confirmed major points cap the score at 59 and force a major revision.

## R5 Design panel (only if the gate passed)

`rp.py brief novelty` and `rp.py brief presentation`, two subagents in parallel. Then `rp.py xexam plan`
again (a "this is known" point from the novelty seat is major and is cross-examined), `xexam close`,
`verdict`.

## R6 Report

```bash
python <skill>/scripts/rp.py report            # REPORT.md
```

The report opens with any integrity flag, the decision, the score and whether the work meets the venue's
bar, and the venue's own form (NeurIPS axes and overall score, ICML 1-5, ICLR values, a journal's
recommendation, PRL's transfer); then every fatal
point (which claim fails, which step, the evidence, the repair), major, disputed, formal files, minor,
design, refuted points, what each seat checked and did not, and a revision roadmap. Give the author the
report as it is; your summary to them is its first lines. Do not add points of your own.

## Re-review after the author revises

```bash
python <skill>/scripts/rp.py init <submission> --out <new review folder> --previous <old review folder>
```

The claim map is carried over (update it if statements changed); each seat's brief lists only the changed
files and asks it to mark every previous fatal and major point `resolved` or `open`. After
`rereview_rounds` (2) re-reviews that leave a point open, stop and give it to the author as it stands.

## Cost

A full review is: one chair pass, 2-5 soundness seats, two short answers per fatal or major point, and two
design seats if the gate passes. Minor points are never cross-examined, the design panel never runs on a
paper that fails the gate, and nothing is re-reviewed unless the author changed it.

## When to stop and ask the author

The venue is unknown; the submission folder is missing what the paper relies on (the code, the formal files,
an appendix); a seat was stopped by a platform safety check or a denied permission (keep what it wrote, tell
the author, never retry or reroute it); anything that would leave the machine (`external.py` without the
author's yes).
