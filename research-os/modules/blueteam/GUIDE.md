<!-- research-os module `blueteam` (was the separate skill `research-blueteam`). Paths below are relative to this module's folder. -->
# Blue-team rules

The blue team's job is to **refute** the claim, not to approve it. It asks whether a finished claim is
true. Whether a plan or a line of work is worth the time is a different question, answered by the red
team (the `redteam` module); a red-team GO is never evidence for a claim, and a blue-team report never
decides how many rounds a line of work gets.

A report that finds no problems is acceptable, but it MUST list which attacks were tried and how.

## 1. Independence protocol

1. **Fresh context.** The blue team is an agent (or person) that did not take part in the claim. In
   Claude Code, use the project's `blue-team` subagent or open a new session. "Switching roles" in the
   same session does not count.
2. **Statement first, argument second.** First read only the claim statement (`ledger.py show C###`) and
   the definitions in `RESEARCH.md`. Before reading the author's proof or code, write down:
   - what you expect to see in small cases (compute 2–3 small examples yourself first);
   - where you plan to attack;
   - if the claim is false, where it is most likely to be wrong.
3. **Independent recomputation.** Rerunning the author's script is not a check. Write your own minimal
   checking code and put it in `evidence/C###/bt/`.
4. **Write only to your own places.** The report goes in `blueteam/BT###-C###.md`, recomputation code in
   `evidence/C###/bt/`. MUST NOT write to `results/`, the research log or the claims ledger (the ledger
   entry in section 6 is made with `ledger.py evidence`, not by editing files).
5. **Review every item in full, re-check items too.** A batch may hold a copy of a proof with a planted error
   (`plant.py`, `../../references/review.md` §8); your report is scored against a sealed key. Name the file and
   line of every issue. Never open `log/seeded.jsonl` or the folder of sealed keys.
6. **The statement in the ledger is the one to prove.** It was locked when the proof started. A proof of a
   weaker statement (an added hypothesis, a narrower range, an exception, a changed constant) is a critical
   issue, whatever the proof's own heading says.

## 2. Attack checklists

Go through every list that applies to the claim's type. For each item, record in the report's
section 2 what you did and what you found; an item you skip MUST be listed with the reason.

All claims:
- [ ] The statement itself: quantifier order, domains, implicit hypotheses, "exists/for all" swapped;
      consistent with the definitions in `RESEARCH.md`
- [ ] Statement drift: the statement in the ledger, the statement proved in the evidence and the statement
      written in the paper are the same
- [ ] Dependencies: every known result used is in the ledger (literature or verified), and its conditions are actually met
- [ ] Circular reasoning: the claim, or an equivalent form of it, is not used in its own proof
- [ ] Boundary and degenerate cases: n = 0, 1, 2; zero, identity, empty set; characteristic 2 and 3;
      the noncommutative case; symmetric cases
- [ ] Priority and novelty: is this already a known result? (If so, its type should be changed to literature.)
- [ ] Cited results: each one exists (`ref_audit.py` record matches authors, title and year), is cited for what
      it actually proves, has standing peer-reviewed or formalized (otherwise it may only be assumed), and
      each formula taken from it reproduces a value the source states (`--spot`)
- [ ] Computations used as evidence assert the property they claim (a coprimality check computes the gcd and
      asserts it is 1 in the stated ring; it does not only print the polynomials); re-run the script yourself
- [ ] A general claim (`--generalizes`): substitute the parameter and check that it really gives each member
- [ ] The paper agrees with itself: every number in the abstract, the text and the captions equals the one in
      the tables and in the code's output; every recommendation follows from the paper's own scores; every
      gate or constraint the model defines is applied in the code in every scenario
- [ ] The reasoning can be followed and the method reused: every result has a lead-in, no results are
      stacked, the introduction shows the failed attempt and the clue, the method is handed over with a
      checked transfer and its limits (`intro_audit.py`), and a read-through
      (`<this skill>/modules/paper/templates/read-through.md`) by a reader who did not write the paper left no unfixed break
      and answered its four questions
- [ ] Figures carry the reasoning: each main result is preceded by the figure or computation that suggests
      it and the text reads it first; with many symbols a symbol map agrees with the paper
      (`symbol_map.py check`, no M1-M3); a long paper has a roadmap whose arrows carry the symbols; all
      figures share one palette, font and minimum size (`<this skill>/modules/paper/references/figures/symbol-maps.md`)
- [ ] Modelling papers: each "proposition" about the model is checked numerically on the paper's data (a
      combination rule that is said to minimise something does minimise it); `datasheet.py check` and
      `decision_audit.py` (`../model-paper/`) have no unanswered FLAG

Proofs (lemma / theorem):
- [ ] Can each step be tested on a concrete small example? Pick the most suspicious step and actually compute it
- [ ] What is hidden behind "obviously", "it is easy to verify", "similarly"
- [ ] The case split is exhaustive
- [ ] Conditions for interchanging limits, sums and integrals
- [ ] The base case of an induction and the range of the induction hypothesis

Computations (computation / counterexample / nonexistence):
- [ ] The assertion the code checks is the one to be proved (not a weaker one that checks only some conditions)
- [ ] Exact arithmetic: no floating point, no integer overflow, no forgotten reduction modulo
- [ ] Symmetry reductions are proved and cannot lose solutions
- [ ] The search actually ran to completion: look at the counts and logs, not at "no error"
- [ ] The input data are the ones claimed (check the hashes)
- [ ] The independent implementation is really independent (shared functions, copied code, or the same
      function of the same library do not count)
- [ ] Nonexistence claims: is the evidence a certificate/proof, or only "the search found nothing"?

Numerical (numerical):
- [ ] The coverage plot does not miss key regions (boundaries, neighbourhoods of singularities)
- [ ] How close the result is to the decision threshold, and whether the precision is sufficient
- [ ] It has not been written up as a theorem

Lean (formal):
- [ ] Re-run `lean_audit.py verify` yourself on a fresh checkout; do not trust the recorded report. It
      must end with `lean_audit verify: PASS`, and its toolchain and Mathlib commit must match the report.
      If you cannot run Lean, the claim stays open: say so as a major issue
- [ ] Nothing faked (the lean module, section 4): no `sorry`, custom axiom, native evaluation, macro or local
      instance outside a reviewed file; no statement that is `True` or has impossible hypotheses; the
      witness really instantiates every hypothesis of the theorem
- [ ] The formal statement is compared item by item with the informal statement (the most common hole:
      a weaker or different statement was proved)
- [ ] Definitions are Mathlib's standard ones; a home-made definition does not quietly simplify the problem
- [ ] Only Lean core, Mathlib and the packages Mathlib pins are used (`lean_audit.py deps`), unless the
      user approved another library in `policy.toml`

Written papers (a claim as it appears in a draft, before submission or release):
- [ ] Unexplained leaps: a step whose motivation or justification is missing. Mark every step where a
      reader cannot tell why it was taken (no stated reason, analogy, special case or earlier failure
      leads to it) or why it holds (no proof, citation or computation is given or referenced). Quote the
      sentence and say which of the two is missing. Severity: major if the missing piece is the
      justification, minor if only the motivation is missing.
- [ ] Figures that misrepresent the general case: a degenerate or special instance drawn as if it were
      generic (for example a symmetric configuration, coincident points, a right angle, n = 2, or a
      lucky parameter value standing in for the general one). Check every figure that illustrates a
      general statement: does the drawn instance have a property the general case lacks, and does the
      text or caption rely on it? Severity: major if the argument relies on the special property, minor
      if only the caption fails to say the instance is special.
- [ ] The theorem as stated in the paper matches the ledger statement word for word in its hypotheses
      and conclusion (this is the statement-drift item above, checked against the paper text).
- [ ] Language and design checks: `<this skill>/modules/latex/scripts/proselint.py`, `<this skill>/modules/latex/scripts/texlint.py
      --layout` and `<this skill>/modules/paper/scripts/design_audit.py` (with the paper's `design.toml`) were run on the
      current draft, and every remaining finding has a written reason. Report the counts. Severity: minor,
      except a hidden step ("clearly", rule L2) at a point the proof needs, which is the unexplained-leap
      item above.

## 3. Severity

| Level | Meaning | Blocks promotion? |
|---|---|---|
| critical | The claim is false, or the proof/computation has a hole that cannot be repaired | Yes |
| major | A genuine gap that needs substantial work to close; or the evidence does not support the statement | Yes |
| minor | A problem of wording, record-keeping or reproducibility that does not affect correctness | No |
| note | A suggestion | No |

**A critical or major issue names its impact**: the statement, step or conclusion that stops holding if the
issue is real ("if I3 holds, Step 4 does not give the bound for n odd, so C012 is unproved for n odd"). An
issue with no such impact is minor at most, however much you would like it changed: wording, length, order,
notation, a step a careful reader fills in, a missing motivation, more detail, less detail, a nicer proof.

When you are unsure whether an issue affects correctness, settle it cheaply instead of raising the level: a
small case, a substitution, a short computation, and say what it showed. If you cannot settle it, it is major
with the check that would settle it written next to it. "I could not verify step N" is major only for a step
the conclusion needs, and it names that step.

## 4. Report

Use `templates/blueteam-report.md`. For each issue write: ID, level, location (file and line, or which
step of the proof), what the problem is, how to reproduce or test it, and a suggested fix. The last
section states the **number of open critical and open major issues**.

## 5. Author's response

The author responds to every issue. Only three responses are acceptable:

- **Fixed**: say what was changed and attach new evidence. If the statement changed, run
  `ledger.py restate` (all earlier evidence becomes void).
- **Rebutted with evidence**: give a computation, citation or derivation showing it is not a problem.
  "I think it is fine" does not count.
- **Accepted as a limitation**: narrow the scope of the statement (restate), or state the limitation in
  the result. Only minor and note issues may be accepted without narrowing the statement.

Respond to critical and major issues now. Minor issues and notes are **listed, not fixed**: copy them to the
report's "Deferred" section (or `paper/revision-notes.md`) with one line each; they are taken up once, when
the paper is revised, or never. Do not edit a reviewed proof file to fix wording: the change voids the
claim's evidence (its hash changes) and calls for a new review of unchanged mathematics.

## 6. Re-review

After the author responds, the blue team (preferably the same blue-team agent, or another fresh-context
agent) re-reviews: mark each critical and major issue "resolved / still open" and write a new report (new
number). **Only the latest report counts.** A re-review reads the previous report, the responses and the
files changed since it, and reviews those changes and what depends on them; it does not redo attacks that
found nothing on unchanged material, and it raises no new minor issues. A new critical or major issue in a
re-review must be in the changed lines or in what depends on them.

One re-review (`max_fix_rounds` in `policy.toml` `[review]`, default 1). If it still leaves a critical or
major issue open, the fix loop stops: the claim stays unpromoted, the open issues go into the round summary
(`../../references/review.md` section 5), and `ledger.py` records no further report on that statement.

**When the author and the reviewer disagree.** The author rebutted an issue with evidence and the
re-review still holds it. Nobody argues a second round. Record the disagreement once:

```bash
python tools/research-os/ledger.py dispute C### --report blueteam/BT###-C###.md --issue I3 --severity major \
  --author-says "..." --reviewer-says "..." [--check "the small case or computation whose result decides it"]
```

If a check can decide it, run the check and settle by its result
(`ledger.py settle C### --issue I3 --decision author|reviewer --by check:<file> --why ...`). Otherwise the
human decides (`--by human:<name>`); until then the claim stays unpromoted and the work goes elsewhere. A
disagreement about how much to write, how to phrase or what to shorten is not a dispute: it is a minor issue
and is not fixed now. Record each report in the ledger:

```bash
python tools/research-os/ledger.py evidence C### --kind blue-team --by blue-team-<session or name> \
  --artifact blueteam/BT###-C###.md --open-critical 0 --open-major 0
```

`--by` cannot be the claim's author; the ledger refuses it.

**One report for a bundle.** Review a theorem together with the open lemmas it uses, in one session, at a
milestone, not one lemma at a time. Give every claim of the bundle its own section in the report (statement,
attacks, issues) and record the report for all of them at once:

```bash
python tools/research-os/ledger.py evidence C010,C011,C012 --kind blue-team --by blue-team-<session> \
  --artifact blueteam/BT###-C010.md --open-critical 0 --open-major 0 [--also independent-review]
```

`--also independent-review` says the session also read every line of each proof; it is accepted for lemmas
and computations (`[review] merge_types`) and only when the report has no open critical or major issue.
Theorems and nonexistence claims still get a separate independent review.

## 7. When a blue-team review is required

- Before every `promote` (for the claim types that policy requires), batched at a milestone
  (`../../references/review.md`): not after each lemma, and not again while the claim's evidence is still
  valid (same statement, same files);
- Before a claim is written into a paper, if it has changed since the last blue-team review;
- When a result contradicts the literature or intuition (the larger the contradiction, the more you must
  attack your own result first).
