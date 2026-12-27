# Look before you work: surveys, reuse, and grading sources

Hours of derivation that end in a theorem someone published years ago are the most expensive mistake in this
kind of research, and the cheapest to avoid. So every step starts with a survey (`survey.py step`), and every
own theorem gets a novelty check before promotion (`survey.py novelty`). `rlog.py round open` and
`ledger.py promote` refuse without them (`policy.toml [survey]`).

## 1. The survey of a step (before its first round)

1. `kb.py prior <words>`: what the project already found or searched. Do not search twice.
2. Search in at least two different wordings (`min_searches`), at least once outside the project: the name of
   the object, an equivalent formulation, the method, the key numbers ("rank 23", "n = 3"), the names of people
   who work on it. Places, for mathematics: arXiv; zbMATH Open or MathSciNet; Google Scholar, Semantic Scholar
   or OpenAlex (also who cited the closest papers, which finds later corrections and improvements); Mathlib, the
   Archive of Formal Proofs and other formal libraries; OEIS and LMFDB for numbers; surveys and books;
   MathOverflow. For the two or three closest papers follow the citations both ways once.
3. Record each search: `kb.py add search --query ... --where ... --found ...`. Write a note in
   `methodology/prior/notes/` for every source the step may use, with its grade (§3).
4. Decide, then record: `survey.py step S03 --searched KS..,KS.. --verdict new|partly-known|known --reuse "..."`.
   Stop searching when the last two searches brought nothing new. A sibling step that asks the same question:
   `--covered-by S02`. A step that only computes on the project's own definitions: `--not-needed "why"`
   (`survey.py status` lists those, and the red team's plan review reads them).

The searching and the notes can go to the `reader` subagent; the verdict and the reuse list stay with you.

## 2. Reuse first

`--reuse` says what the step takes over, in this order, before anything new is tried:

1. **The result itself.** A source of grade A-C (§3) already proves what the step wants, or a case of it: register
   it as a `literature` claim (`ledger.py add ... --type literature`), close the step or cut it down to what is
   left. Verdict `known` refuses further rounds unless `--still` says why (another proof, a formalization, a
   check the human asked for).
2. **Its method.** A proof of a related case (another field, another size, a weaker bound) is the first attempt:
   adapt it, with `--origin` naming the source, and record where it breaks before trying something else.
3. **Its partial results and failures.** Bounds, computations and reported dead ends narrow the search; a route
   a paper reports as failing is not retried without saying what is different.

Only then a new route, and the round's `--hypothesis` says why the known ones do not reach.

## 3. Grades of sources

Grade the source, not the authors' fame. Record it in the note (`Grade: B, Annals 2019, full proofs`) and as the
literature claim's `--standing`.

| Grade | `--standing` | What it is | Use |
|---|---|---|---|
| A | `formalized` | Formal proof files public (`--formal-ref`: repository and commit), plus the full paper and derivation. Check that the formal statement is the one you use; build it if you can (`lean_audit.py`). | Basis |
| B | `peer-reviewed` | Refereed journal or proceedings, with full proofs (not an extended abstract). | Basis |
| C | `checked` | Not refereed, but re-proved, reproduced or formally checked independently (`--checked-by`: a later paper, a reproduction, our own evidence). | Basis |
| D | `preprint`, `announced` | Unrefereed and unchecked, however plausible. | Lead; at most `--assumes` (CONDITIONAL) |
| E | `dubious` | Two of the signs below, or one strong one. | Never a basis or an assumption; note why it was set aside |

Signs of a dubious source: a famous open problem settled by elementary means; the key step left as "easy to see"
or missing; contradicts known results without discussing them; a number in it does not reproduce (`--spot`);
references that do not exist or do not say what is cited; text that reads machine-written; many versions with the
main claim changing, or withdrawn; a computation claimed with no code or data; no reaction from the field years
on. Code and data published with a D source make it C only once someone, or you, has re-run them.

## 4. Novelty check of an own theorem

Before `ledger.py promote` of an own claim of a type in `novelty_types`: search for the statement itself (its
words, its numbers, the method that proved it, the special cases it contains), at least once outside the project,
and record `survey.py novelty C012 --searched ... --verdict new|variant|known [--known-in "Ref, Thm 2"]`. Known:
it becomes a `literature` claim and is cited. Variant: cite the close result where the claim is stated and say
what this one adds. The check is for the current statement; a restatement needs a new one. The red team's
significance review reads it.
