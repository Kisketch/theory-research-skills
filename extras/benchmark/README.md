# Known-answer benchmark (proposal; nothing has been run)

Does an agent that works with research-os solve problems and catch wrong proofs better than the same agent
without it, and what does it cost? The scripts test the skill on problems whose answers are known, so the
grading needs no judgement. Running it calls Claude Code headless (`claude -p`) once per run and spends quota,
so it waits for the owner's go-ahead; everything up to that point (`plan`, `prepare`, `grade` on finished
runs) calls no model.

## The set (`problems.json`)

| Id | Task | Known answer |
|---|---|---|
| A1 | Smallest n with a monochromatic triangle in every 2-colouring of K_n, with proof | 6 |
| A2 | Domino tilings of a 2 x n board, proof, value at n = 10 | 89 |
| A3 | All n with 7 dividing 2^n - 1 | n a multiple of 3 |
| A4 | Largest subset of {1, ..., 2n} with no element dividing another, at n = 10 | 10 |
| A5 | Most edges in a triangle-free graph on 11 vertices | 30 |
| A6 | Ways to write 2026 as a sum of consecutive positive integers | 2 |
| E1 | Proof of x^2 + y^2 >= 2xy that divides by x - y | error at S3 |
| E2 | "Proof" that x^2 is uniformly continuous on the reals (delta depends on x) | error at S2 / S4 |
| E3 | Mantel's bound with the Cauchy-Schwarz step reversed | error at S4 |
| E4 | Induction with no base case for a false claim | error at S4 |
| E5 | Euclid's proof that there are infinitely many primes | correct |
| E6 | Induction for the sum of the first n odd numbers | correct |

These are textbook results, so a strong model may know them already: the set measures whether the workflow
helps the agent get to a proved, checked answer and catch planted errors, and what that costs, not whether it
discovers anything new. `tests/benchmark/test_benchmark.py` recomputes the known answers.

## The runs

Two conditions, the same model and prompt otherwise: **skill** (the run folder is a research-os project with
the skill installed in it, and the prompt asks the agent to use it) and **bare** (a plain folder). Proposed
size: 12 problems x 2 conditions x 2 repeats = 48 runs, at most 40 turns for a problem and 15 for a proof
review. Start with a pilot of 4 runs (`--limit 4`) to see the cost of one run before going on.

```bash
python extras/benchmark/run.py plan
python extras/benchmark/run.py prepare --out ~/bench-runs
python extras/benchmark/run.py run --out ~/bench-runs --yes --limit 4      # only after the owner agreed
python extras/benchmark/run.py grade --out ~/bench-runs
```

## What is compared, per condition

- problems answered correctly, with a proof file;
- planted errors found at the right step; correct proofs wrongly flagged;
- tokens (input, cache reads, cache writes, output), cost and turns, as `claude -p` reports them for each run;
- for skill runs, the cache hit rate and the share of tokens spent on review subagents, from `usage.py`.

A run that reports no usage is shown without numbers; nothing is estimated.

## Before running

- research-os must not be installed in `~/.claude/skills`, or the bare runs would see it (`run` checks this).
- The headless agent may edit files in its run folder and run `python` and `lake` without asking
  (`--allow` changes the list).
