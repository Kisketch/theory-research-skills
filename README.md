# Theory-research skill suite: from a question to a paper

One [Agent Skill](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview) (for
Claude Code, Claude.ai and other tools that read the Agent Skills format) that takes an independent
theoretical research project (mathematics, theoretical physics, theoretical computer science) from the
question to submission:

**framing → literature → plan → exploration and computation → conjecture → proof and Lean formalisation →
independent verification and blue team → promotion of results → paper**

Install one folder, `research-os`: it is the whole suite, as one skill. The other parts (Lean, the red and
blue teams, checking methods, ways of working, the paper, LaTeX, data, 3D figures, venue styles, model papers)
are modules inside it, read only when their phase comes up. It provides research rules and tools:

- a detailed research log: what each step, round and attempt did, which routes worked and which did not,
  why, the lesson, the method, and **where each idea came from**;
- a claims ledger with a promotion gate: when a result may be written to `results/`, when it may not, and
  what counts as enough checking;
- two reviewers with opposite jobs: a pessimistic **red team** that argues a plan or line of work has no
  reason to work or is not worth the time, and a **blue team** that tries to refute a finished result;
- a stated reason, a budget and kill criteria for every line of work, a limit on runs of failed probes, and a
  step back to the human after many rounds that close nothing, so the agent cannot fall into trial and error;
- a folder structure for large projects;
- a goal contract: the user's goal, with conditions that a file, a ledger claim or a command can show, is the
  only finish line. A Stop hook sends the agent back to work when it tries to stop after a sub-step (for
  example after only restating the problem), unless it records a reason the script accepts;
- a synthesizer (the methodology and command team) that does no small proofs: it reads every result,
  finds families of similar claims and repeated methods, and lifts them into general lemmas that later work
  cites instead of re-proving cases;
- integrity checks: references that exist and are cited for what they prove (an announced result can only
  be assumed, and formulas are spot-checked against the source), claim sizes rated by the red team and
  enforced in the paper's wording, counts taken from one source of truth, scripts that assert what they
  claim, and submission archives checked unpacked in a clean folder;
- reviews at milestones, not after every step: one blue-team session reviews a theorem with the lemmas it
  uses, only issues that affect correctness are fixed, one re-review reads only what is still open, a
  disagreement is settled by a named check or by the human instead of another round, a review budget stops
  the reviews and reports when they take over the work, and the synthesizer and librarian run only when there
  is something new (`research-os/references/review.md`);
- nothing the project made is lost: every file is backed up by content outside the project when it is
  written, before it is overwritten and when a round closes; `keep.py restore` brings any version back, and
  `keep.py check` flags a file that is gone, emptied or cited (W13, "see notes/W13.md") but missing. Case
  splits and derivations are written to `derivations/` before they go into a report, a report lists them,
  and what worked in a failed round is copied out with `keep.py salvage` while the round stays whole;
- long-term memory: successful and failed cases, methods and theorems (with their hypotheses, where they
  were used and what they unlocked) are curated into a research handbook, searched automatically before
  each attempt, and reusable across projects.

The paper-writing part is the paper, venue, latex, data, blender and model-paper modules. They are built to avoid what makes AI-written papers
hard to read: no figures that explain anything, no sign of how the ideas were found, walls of formulas and
paragraphs that never end.

## A second, separate skill: the referee panel

[`referee-panel`](referee-panel/README.md) is installed on its own and is used once the work is finished: a
panel of independent AI referees (proof, statement, computation, formal files, patent) reviews a paper, patent
or report as the strictest referees of a top venue would, only on whether it holds; every fatal or major
objection is cross-examined by another seat and by an author's advocate; a confirmed fatal error scores 0 and
sends the work back with the failing step and a repair; novelty and presentation are judged only after that.
Worked examples with answer keys and the panel's trial reports: `extras/referee-panel/examples/`.

## One skill, twelve modules

| Part | What it does |
|---|---|
| [`research-os`](research-os/SKILL.md) | **The skill itself** (`SKILL.md` is a short router): the nine-phase research workflow, goal contract `goal.py` with a Stop hook (keeps working until the user's goal is met), research log `rlog.py` (with idea provenance `--origin` → `log/provenance.md`), claims ledger and promotion gate `ledger.py`, the methodology `kb.py` (prior work collected once with every search recorded, sources side by side with `kb.py table`, questions back to the human before the plan, a new-paper watch `watch.py`; own findings written only after a blue-team and a red-team review, and only if significant), nothing deleted `keep.py` (Lean files, figures, simulation runs kept; caches tidied; runs recorded with command, seed and hashes), a one-command session start `state.py start` (checks quietly, then a short state card `STATE.md`; run by a SessionStart hook) with rules that save quota and keep the prompt cache warm, write-guard hook, project setup `rinit.py` (Claude Code and Codex files), a second opinion from another model family `cross_review.py`, batched reviews (`references/review.md`), rules, a demo project |
| [module `redteam`](research-os/modules/redteam/GUIDE.md) | Red team: a deliberately pessimistic reviewer of plans, bets and a paper's framing; premortem and outside view, at least three testable objections, GO / REVISE / KILL verdicts (a KILL ends a line unless a new reason answers it), a demand for the mechanism behind every bet, budget extensions only when a milestone is met, and a calibration score for the red team itself |
| [module `blueteam`](research-os/modules/blueteam/GUIDE.md) | Blue team: independence protocol, attack checklists by claim type (including the written paper), severities, report template, author response and re-review |
| [module `lean`](research-os/modules/lean/GUIDE.md) | What makes a Lean 4 formalisation count: it is really compiled (`lean_audit.py verify`); nothing is faked (sorry, custom axioms, native_decide, statements that are `True` or have impossible hypotheses, tactic-redefining macros, local instances); the statement is reviewed, frozen and has a non-vacuity witness; only Lean core, Mathlib and the packages Mathlib pins are used |
| [module `math-check`](research-os/modules/math-check/GUIDE.md) | Two different checks for every result (substitute back, domain, boundary, reverse derivation, sampling, units, limits, an independent method, counterexample hunt, logic, recomputation), exact and symbolic computation with sympy and networkx, counterexample hunts and numerical grades, turning a pattern into a falsifiable conjecture, rival explanations, reading a claimed result critically |
| [module `methods`](research-os/modules/methods/GUIDE.md) | Ways of working: clarifying with the human in rounds of questions with recommended answers, plans with the riskiest step first, root-cause debugging, "done" only with fresh evidence, splitting work across subagents, the smallest complete code change |
| [module `paper`](research-os/modules/paper/GUIDE.md) | Paper modelling, journal conventions, writing (every rule with a Before → After example), exposition (motivation, "why it holds", idea provenance), the line of thought (results motivated before they are stated, the failed attempt and the clue, the method handed over with when it applies and where it fails; `intro_audit.py` and a read-through), top-journal page layout, data figures and explanatory figures (derivation storyboards, exploratory sweeps, GeoGebra/Desmos command lists; results read off a figure before they are proved, symbol maps and roadmaps with `symbol_map.py`; operation figures that draw a proof step on a small graph, probability space or matrix with `concrete.py`; mind maps and one soft style for every schematic with `diagram.py` and `soft-figures.tex`; `figure_plan.py` finds where a figure is missing), aesthetic rules, pre-submission checks |
| [module `venue`](research-os/modules/venue/GUIDE.md) | House styles of top venues (Annals and JAMS, STOC and FOCS, NeurIPS) learned from 13 widely cited papers: abstract, where the main theorem goes, what the introduction holds, overview and roadmap, section titles, numbering, figures; `style_match.py` checks a LaTeX draft against a family; first-page wireframes and one theorem written three ways |
| [module `model-paper`](research-os/modules/model-paper/GUIDE.md) | Applied modelling and evaluation papers (modelling contests, multi-criteria rankings such as AHP / entropy / CRITIC / TOPSIS / GRA, forecasts and optimisation on public data): a cell-by-cell data sheet that separates measurements from the authors' rubric scores (`datasheet.py`), a decision audit that asks whether the method changes the answer and how robust it really is (`decision_audit.py`: dominance, baselines, share of all weightings, flip distance, redundant criteria, rubric weight, recommendation vs own scores), the pitfalls referees check, and writing rules with Before → After examples |
| [module `latex`](research-os/modules/latex/GUIDE.md) | LaTeX typesetting: preamble template, siunitx / booktabs / cleveref, theorem styles, long derivations, TikZ / pgfplots / tikz-cd, chemfig / mhchem, journal classes, common errors; `texlint.py` checks typography and, with `--layout`, page layout |
| [module `data`](research-os/modules/data/GUIDE.md) | Fetching data and statistics in Python: arXiv, Crossref, OpenAlex, PubChem, UniProt, RCSB PDB, NCBI, OEIS (caching, retries, provenance); bootstrap confidence intervals, fits and confidence bands |
| [module `talk`](research-os/modules/talk/GUIDE.md) | Talks: Beamer slides with the spoken script in the notes, from the paper (main theorem early, example first, proofs as sketches, every theorem tied to a label in the paper) or a group-meeting progress talk from the log; `talk_audit.py` checks T1-T8 (length, crowded frames, notes, labels, macros, citations) |
| [module `blender`](research-os/modules/blender/GUIDE.md) | 3D scientific illustrations rendered with Blender (bpy): molecules, lattices, knots, tensors, with consistent lights, cameras, materials and colors |

Each module was a separate skill before 2026-12-22; its text moved unchanged (`tests/install/test_rules_kept.py` checks every rule line). One install now replaces ten own skills and the 23 upstream skills that used to be installed by default: what those were installed for is written, in our own words, into `methods`, `math-check` and the Lean module.

## research-os at a glance

```bash
# New project, or take over an existing folder (adds only, never overwrites; writes an inventory of old files)
python research-os/scripts/rinit.py new   ~/research/my-problem --title "..." --git
python research-os/scripts/rinit.py adopt ~/research/existing-folder --title "..." --git
# A project made with an earlier version: new tools and rules; your edits, settings, Lean files and figures stay
python research-os/scripts/rinit.py upgrade ~/research/my-problem --dry-run   # then without --dry-run

# Inside the project: one round = plan → act → check → review
R=tools/research-os
python $R/rlog.py round open S03 --goal "..." --hypothesis "..."
python $R/rlog.py attempt S03.R01 --method "..." --result failed --why "root cause" --lesson "what it teaches" --revive-if "..." \
       --origin "special case n=3 of C012, seen in scratch/figures/ratio-n1-10.png" --artifact scratch/figures/ratio-n1-10.png
python $R/rlog.py method --from S03.R01.A2 --name "..." --when "..." --steps "..."
python $R/rlog.py render                # LOG.md, dead-ends.md, methods.md, lessons.md, provenance.md
python $R/ledger.py add C007 --type lemma --statement "..." --author agent-A
python $R/ledger.py evidence C007 --kind independent-review --by agent-B --artifact evidence/C007/review.md
python $R/ledger.py evidence C010,C007,C008 --kind blue-team --by bt-1 --artifact blueteam/BT003-C010.md \
       --open-critical 0 --open-major 0 --also independent-review   # one session for a bundle (lemmas count twice)
python $R/ledger.py promote C007      # refused, with the reason recorded, if the gate is not passed
python $R/goal.py set --goal "<the user's words>" --source "..." --done-when "claim:C007 OR claim:C007=refuted" --done-when "file:paper/main.pdf"
python $R/goal.py check-stop          # exit 2 while the goal is unmet: the Stop hook runs this at every attempt to stop
python $R/ledger.py add C009 --type literature --source "Bläser 2003, Thm 1" --standing peer-reviewed \
       --ref-id doi:10.1016/S0885-064X(02)00007-9 --spot "5/2*n**2 - 3*n @ n=4 == 28" --statement "..." --author agent-A
python $R/generalize.py candidates    # families of similar results and repeated methods, for the synthesizer
python $R/paper_claims.py paper/main.tex   # claim sentences backed by verified claims, at the size the red team rated

# Long-term memory: a brief is printed when a round opens; curation is prompted every 6 rounds, if anything is pending
python $R/kb.py brief "method to try"   # related pitfalls, dead ends, methods, theorems, cases
python $R/kb.py pending                 # attempts, lessons and verified claims not yet curated
python $R/kb.py add theorem --claim C007 --review RT004 --name "..." --statement "..." --hyp "hypothesis 1" \
       --hyp "hypothesis 2" --conclusion "..." --applies-when "the kind of problem where it should come to mind"
       # own finding: C007 verified (blue team) and redteam/RT004-C007.md says keep (red team); routine -> log-only
python $R/kb.py link KM003 worked-in S03.R01.A2
python $R/kb.py prior "words"           # before a literature search: what was already found or searched
python $R/kb.py add search --query "..." --where "arXiv" --found "..."   # record the search
python $R/survey.py step S03 --searched KS004,KS005 --verdict partly-known --known-in "Ref, Thm 2" \
       --reuse "their method first; adopt C012"   # before a step's first round: rounds are refused without it
python $R/survey.py novelty C007 --searched KS006,KS007 --verdict new   # before an own theorem is promoted
python $R/kb.py render                  # methodology/HANDBOOK.md, prior/ and own/ pages, METHODOLOGY.md (the map)

# Every session: one command (a SessionStart hook runs it in Claude Code)
python $R/state.py start               # six checks, failures and counts only, then STATE.md: goal, next step, blockers
python $R/state.py stable              # the files every request starts with stay byte-stable (prompt cache)
python $R/state.py quiet -- python $R/ledger.py status   # long output to log/out/, failing lines only
python $R/env_check.py                 # Lean, Mathlib, Python libraries, LaTeX: what is missing, and whether it is needed now
python $R/usage.py rounds              # measured tokens per round from the session records: cache hit rate, review share

# Keep what the project makes
python $R/keep.py run --name sweep --seed 3 -- python code/sim.py   # a kept run: command, seed, versions, outputs
python $R/keep.py tidy                  # caches only (Lean build output, __pycache__, LaTeX aux)
python $R/keep.py archive scratch/old.py --why "superseded"        # move away instead of deleting
python $R/keep.py check                 # flags any kept file that went missing
python $R/kb.py publish KT004           # publish a verified entry to the cross-project library

# Exploring on your own: predict first, record credences, ask the tool for next moves when stuck
python $R/rlog.py attempt S03.R02 --method "..." --result failed --why "..." --lesson "..." \
       --expected worked --tag move:draw   # prediction beforehand + which approach it was
python $R/ledger.py belief C021 --p 0.6 --why "holds in all small cases"   # credence guides the next move, never counts as evidence
python $R/kb.py stuck S03               # common cause of failures, most uncertain conjectures, moves not yet tried, related methods
python $R/kb.py analogies "lower bound rank"   # structurally similar methods and theorems here and across projects
python $R/rlog.py calibration           # were the predictions right: optimistic or pessimistic?

# Every line of work longer than one round is a "bet" (a planned line of attack) with a reason it could work
python $R/bets.py open B03 --title "..." --plan "..." --deliver "..." --why-it-could-work "the mechanism" --p 0.25 \
       --budget 4 --kill-if "observable condition that ends it" --milestone "what must hold at half the budget"
python $R/rlog.py round open S04 --bet B03 --goal "..."   # refused once the granted rounds are spent
python $R/bets.py review B03 --by red-team-s12 --verdict kill --p-fail 0.8 --objection "..." --objection "..." \
       --objection "..." --test "cheap test of the strongest objection" --report redteam/RT004-B03.md
python $R/bets.py respond B03 --action drop --text "objection 1 holds"   # or revise with a new --why-it-could-work
python $R/goal.py pause --reason step-back --detail "..." --report plan/status.md   # many rounds, nothing closed
python $R/bets.py status                # rounds used and granted, last verdict, what is needed next
python $R/bets.py calibration           # is the explorer too optimistic? is the red team too harsh or too soft?
python $R/ledger.py calibration         # Brier score of the credences
```

- The log and the ledger are append-only and hash-chained: changing or deleting a line is detected by `check`.
- Evidence that must be independent cannot come from the author; a changed evidence file is void; a changed
  statement voids all earlier evidence; when a dependency is retracted, the claims that use it are suspended.
- "The search found nothing" is never written as "it does not exist"; numerical evidence is always labelled
  "not a proof"; theorems that are not formalised are labelled NOT FORMALISED.
- Look before you work: a step gets no round until a survey records what is already known (two searches in
  different words, one outside the project) and what it takes over first: the known result, then its method.
  An own theorem is promoted only after a novelty check. Sources are graded A-E: formal proof files public
  (A), refereed (B), re-checked independently (C) are a basis; an unchecked preprint (D) is only an
  assumption; a dubious one (E) is nothing (`references/sources.md`).
- The project folder is the methodology. `methodology/prior/` holds prior work, collected once: results
  and methods copied with their source and whether the original was read, notes with statements copied word
  for word, and every literature search (`kb.py prior` before searching again). `methodology/own/` holds own
  findings, written only through the review chain: the claim verified by the blue team, and a red-team
  significance review, made without seeing the blue team's report, that says what is new, what it unlocks
  and why it is not routine. A constant factor, a rescaling or a special case is `log-only`.
  `METHODOLOGY.md` is the generated map of the whole folder.
- Nothing the project made is deleted: Lean files, figures, simulation runs, code, evidence, the paper and
  drafts are kept (`keep.py`). The hook blocks `rm`, `git clean`, `git reset --hard` and `find -delete` on
  them; `keep.py check` and the Stop hook catch anything that went missing anyway; caches go through
  `keep.py tidy` and files in the way through `keep.py archive`. Example:
  `python extras/research-os/examples/methodology-demo/run_demo.py /tmp/methodology-demo`.
- Methodology entries must cite real log or ledger ids; a theorem's credibility is read live from the
  ledger, with a warning if it is refuted; a new project starts with 29 seed entries (proof heuristics,
  common failure modes, frequently used theorems). Search uses Python's built-in SQLite full-text index
  (any script, no installation). Optional external memory tools (claude-mem, MCP memory, …) are described
  in `research-os/references/knowledge.md`.
- Idea provenance: every attempt can carry `--origin` (an analogy, a special case, a figure, a failed
  attempt, a reference); `rlog.py render` collects them with the figures into `log/provenance.md`, which the
  paper's motivation and "how we found this" remarks are written from. Nothing is invented: a missing
  origin is shown as "(not recorded)".
- Full example: `python extras/research-os/examples/strassen-demo/run_demo.py /tmp/strassen-demo` (2×2 matrix
  multiplication: successes, failures, three refused promotions, curation into a handbook).
- Two roles (`research-os/references/roles.md`): the main agent proposes lines of attack, each with the
  mechanism by which it could work, and says why a failed attempt failed before trying the next; the red
  team is pessimistic by role. A red-team KILL ends the line unless the explorer brings a new reason that
  answers the strongest objection; two KILLs in a row park it. `rlog.py` refuses rounds past a bet's granted
  budget, after 4 failed probes in a row on a step, and after 8 rounds that closed no step (then a plain
  status report goes to the human); kill criteria are binding, and no bet passes 12 rounds without the human.
- How to think on your own (exploration and proof modes, drawing before deriving, where conjectures come
  from, how to choose when stuck, when to widen or narrow scope): `research-os/references/exploration.md`.
  These tools do not make the model cleverer. They lay out the steps of exploring, keep what was learned,
  and make self-assessment checkable.
- Reviews (`research-os/references/review.md`): inside a round only light checks. When a claim is to be promoted, one
  blue-team session covers it with the lemmas it uses, and a theorem gets an independent review in parallel. Only
  issues that affect correctness are fixed, in one pass, in the proof itself; one narrow `recheck` reads the changed
  lines and brings the earlier reviews up to the new text, so nothing is reviewed twice, and a proof that changed
  without being read again is refused. After that a disagreement goes to `ledger.py dispute`. `reviews.py` stops new
  reviews at 4 sessions, or 30% of the tokens, since the last progress. `python tests/research-os/test_fix_flow.py`
  walks the whole path.
- The rules every session reads are in the project's `CLAUDE.md` (under 11 kB), each stated once;
  `tests/research-os/test_protections.py` lists what they protect and which tool enforces each.
- The Lean version comes from the release pages (`lean_audit.py toolchain`): the newest stable release that Mathlib has
  a release for, never a release candidate.
- Self-test: `python tests/research-os/test_tools.py` (104 checks), `python tests/research-os/test_keep.py`
  (33 checks: kept files, tidy, archive, runs, the hook, migration) and `python tests/research-os/test_bets.py`
  (budgets, the reason a line could work, verdicts, parking, the probe limit, the hard cap)
  and `python tests/research-os/test_lock_seed.py` (locked statements, reviewed unlocks, weakened claims and the
  goal, seeded-error trials: planting, sealed keys, scoring, misses that stop theorem promotion) and
  `python tests/research-os/test_lean_review.py` (one re-review, disputes and how they are settled, the review
  budget, its hook and pause) and `python tests/research-os/test_backup.py` (the backup store, restore, the
  copy before an overwrite, cited files that are gone, salvage, derivations and reports) and
  `python tests/research-os/test_lean_version.py` (the Lean version: newest stable release with a Mathlib
  release, read from the release pages, never a release candidate, nothing written from memory offline).
- Locked statements and seeded-error trials (`research-os/references/review.md` §5): a claim's statement is
  locked when its proof starts, and changing it needs a red-team unlock review that says whether the change is
  weaker; a weakened claim is stamped and does not meet the goal. Before the first theorem is promoted, and once every three after it, a short proof
  with one known error (`plant.py`) rides along in the milestone review and the report is scored against a
  sealed key; a reviewer that missed it is not trusted until a new trial is caught.

### Upstream skills (optional)

The 23 repositories the owner listed were each checked (existence, licence, version); see
[`extras/upstream/integrations.md`](extras/upstream/integrations.md). This repository does
**not** contain their files, and research-os no longer needs them: what the 23 default ones were installed
for is written, in our own words, into the `methods`, `math-check` and `lean` modules (the table is in
`integrations.md`). `extras/upstream/install_upstream.py` still installs the originals at pinned commits
for anyone who wants them, except repositories that carry no licence, which it no longer installs; each
installed skill adds its description to every request.

## Example figures (all generated by scripts in this repository)

Every figure and layout rule comes with an example figure and its code, as a template for an AI to imitate.
Full index: [`research-os/modules/paper/references/figures/gallery.md`](research-os/modules/paper/references/figures/gallery.md);
aesthetic rules: [`aesthetic-principles.md`](research-os/modules/paper/references/figures/aesthetic-principles.md);
explanatory figures: [`explanatory-figures.md`](research-os/modules/paper/references/figures/explanatory-figures.md).

| | | |
|---|---|---|
| ![](extras/paper/gallery/images/g15_derivation_storyboard.png) Derivation storyboard: why H_n − ln n converges | ![](extras/paper/gallery/images/g16_exploration_sweep.png) Exploration: finding the 1/(2n) and −1/(12n²) terms | ![](extras/paper/gallery/images/g01_before_after_lines.png) Before / after |
| ![](extras/paper/gallery/images/g02_hero_multipanel.png) Nature main figure | ![](extras/paper/gallery/images/g03_show_the_data.png) Show the distribution | ![](extras/paper/gallery/images/g08_math_tensor.png) Mathematics: the 3×3 matrix multiplication tensor |
| ![](extras/latex/gallery/ex06_math_layout.png) LaTeX theorem layout | ![](extras/data/gallery/ex02_fit_bootstrap.png) Fit + bootstrap | ![](extras/blender/gallery/tensor_cube.png) Blender tensor cube |

**One theorem in three layouts** ([`extras/venue/examples/ekr/`](extras/venue/examples/ekr/)): a
weak first draft (9 structure checks flagged), the pure-mathematics journal house style and the STOC/FOCS
house style, each checked by `style_match.py` against patterns recorded from 13 top-venue papers.

![three layouts](extras/venue/gallery/specimen-first-pages.png)
![first-page blueprints](extras/venue/gallery/page-one-blueprints.png)

**A whole paper, before and after** ([`extras/paper/examples/before-after/`](extras/paper/examples/before-after/)):
the same two-page paper on Mantel's theorem as an unguided first draft (63 language hits, 12 design
findings) and after the language, layout and design rules (none).

![before](extras/paper/gallery/images/before-after-before.png)
![after](extras/paper/gallery/images/before-after-after.png)

**A line of thought a reader can follow** ([`extras/paper/examples/line-of-thought/`](extras/paper/examples/line-of-thought/)):
the same theorem as an unguided model writes it (lemmas stacked with no motivation, no failed attempt, no
idea in words, nothing reusable; 17 findings of `intro_audit.py`) and as a line of thought (why per-vertex
bounds fail on the star, why the bound lives on edges, the proof step by step, and the method handed over:
a bound for graphs with few triangles per edge, a triangle finder, and where it stops working; none).

![jumpy](extras/paper/gallery/images/line-of-thought-jumpy.png)
![flowing](extras/paper/gallery/images/line-of-thought-flowing.png)

**See first, derive second** ([`extras/paper/examples/symbol-map/`](extras/paper/examples/symbol-map/)): the
SIR epidemic peak and vaccination threshold, first as formulas with eleven symbols scattered and no figure
(23 findings of `intro_audit.py`, 8 of `symbol_map.py check`), then read off a simulation plotted against
the susceptible share, with a roadmap whose arrows carry the symbols, a symbol map (what each quantity is,
where it comes from, what it feeds) that the derivation builds box by box, and one figure style (none).

![before](extras/paper/gallery/images/symbol-map-before.png)
![after](extras/paper/gallery/images/symbol-map-after.png)

## Contents

```
research-os/                       # the one skill: install this folder
├── SKILL.md                       # a short router: start, phases and what to read at each, modules, rules, reviews, quota
├── references/                    # review (when reviews run, how a fix is handled) / budget (quota and cache) / project-layout /
│                                  # research-log / roles / write-rules / verification / computation / exploration / knowledge /
│                                  # generalization / persistence / integrity / sources / agents / codex
├── scripts/                       # rinit.py, state.py, rlog.py, bets.py, goal.py, stop_gate.py, generalize.py, paper_claims.py,
│                                  # ledger.py, kb.py, keep.py, guard_writes.py, lean_audit.py, survey.py, plant.py, reviews.py, _store.py, seeds/,
│                                  # cross_review.py (second opinion from another model family), watch.py (new-paper watch),
│                                  # hook.py (one hook entry point for every agent tool), adapters.py (`rinit.py adapt`, `tools`)
├── agents/openai.yaml             # Codex metadata for the skill
├── templates/adapters/            # per-tool config: gemini/, cursor/, opencode/, cline/ (hooks, subagents, rules)
├── templates/project/             # every file of a new project: CLAUDE.md, AGENTS.md, GEMINI.md, policy.toml, RESEARCH.md,
│                                  # hooks, red-team, blue-team, synthesizer, librarian and reader subagents, the same for
│                                  # Codex in .codex/ (hooks.json, agents/*.toml), plan/questions.md, …
└── modules/                       # each module: GUIDE.md (read on entering its phase) + its references, scripts, templates
    ├── methods/                   # clarify, plan, run, debug, finish, subagents, smallest change
    ├── math-check/                # checking methods A-K, exact and symbolic computation, counterexamples, conjectures
    ├── lean/                      # GUIDE.md (rules, freeze, audit), references/proving.md (technique)
    ├── blueteam/  redteam/        # review rules and report templates
    ├── paper/                     # references/ (journals, writing, design, figures), templates/, styles/, scripts/
    │                              # (paper_check runs every check; figstyle, design_audit, ref_audit, package_check, storyboard, check_figure, cvd_check,
    │                              # intro_audit, symbol_map, pdf_audit, figure_text_check, figure_plan, diagram, concrete, make_mplstyles)
    ├── venue/                     # house styles, corpus, data/corpus.json, scripts/style_match.py
    ├── model-paper/               # references/, scripts/datasheet.py + decision_audit.py, examples/suppliers/
    ├── latex/                     # references/, templates/preamble.tex, examples/ex01–ex07, scripts/texlint.py + proselint.py
    ├── data/                      # references/, scripts/fetch.py + analysis.py, examples/ex01–ex03
    ├── talk/                      # Beamer talks: templates/talk.tex, scripts/talk_audit.py
    └── blender/                   # references/aesthetics-3d.md, scripts/scistudio.py, examples/

extras/                            # not installed: pictures, sample papers and demos
├── paper/gallery/                 # 16 example figures (images/) and their scripts (scripts/)
├── paper/examples/                # before-after, line-of-thought, symbol-map (sources, PDFs, build scripts)
├── venue/                         # gallery/, examples/ekr/ (one theorem three ways), make_gallery.py
├── latex/gallery/  data/gallery/  blender/gallery/
└── research-os/                   # figures/, examples/: strassen-demo, methodology-demo, session-start, review-load

extras/upstream/                   # where the ideas came from: upstream skills, licences, an optional installer
extras/benchmark/                  # known-answer problems and planted-error proofs, a runner for `claude -p` and a grader
extras/maintainer/                 # template_history.py: hashes of every released template, for `rinit.py upgrade`;
                                   # gen_agents.py: Codex, Gemini CLI and OpenCode subagents generated from .claude/agents/*.md

tests/                             # not installed: research-os/, paper/, venue/, model-paper/, talk/, install/ (clean install, rules kept)
```

## Installation

- **Claude Code**: copy the one folder `research-os/` to `~/.claude/skills/` (personal) or to a project's
  `.claude/skills/`. Nothing else is needed; `extras/` and `tests/` stay in the repository.
  `python tests/install/test_install.py` copies it alone into an empty skills folder and checks that every
  module, script and reference works from there.
- **Codex** (CLI, IDE extension, app): copy `research-os/` to `~/.agents/skills/` (personal) or to a project's
  `.agents/skills/`, call it with `$research-os`, start Codex in the project root and approve the project's
  hooks once with `/hooks`. Projects carry `AGENTS.md`, `.codex/hooks.json` and `.codex/agents/*.toml` next to
  the Claude files. `research-os/references/codex.md` covers the setup, the differences, a paper step by step,
  and a second opinion from the other model family (`cross_review.py`: Claude's work reviewed by Codex, or the
  other way round).
- **Other agent tools** (Gemini CLI, Cursor, GitHub Copilot CLI, OpenCode, Cline, or any tool that reads
  `AGENTS.md`): one copy of `research-os/` in `~/.agents/skills/` serves Codex, Gemini CLI, Cursor, OpenCode and
  Copilot CLI. The project's tools and rules are the same for every tool; `rinit.py adapt <project> --tool gemini`
  (or `cursor`, `opencode`, `cline`) adds that tool's hooks, subagents and rules, all calling one entry point,
  `tools/research-os/hook.py`. `rinit.py tools` shows what each tool gets and what falls back to the written
  rules; `research-os/references/agents.md` explains it.
- A project made with an earlier version: `python research-os/scripts/rinit.py upgrade <project>` between
  sessions (`--dry-run` shows the plan). Changed files are copied to `archive/upgrade-<time>/` first.
- Upstream skills (optional, not needed): `python extras/upstream/install_upstream.py --list`.
- Lean (optional): elan + Mathlib (`lake new formal math`); `claude mcp add lean-lsp uvx lean-lsp-mcp`;
  on Linux also bubblewrap, for the sandboxed kernel replay (`apt-get install bubblewrap`).
  Without Lean installed, formal evidence cannot be recorded: `lean_audit.py verify` reports NOT COMPILED.
  `python tests/research-os/lean_e2e.py` checks the Lean audit against your installed Lean.
- **Claude.ai**: zip the `research-os` folder and upload it under Settings → Capabilities → Skills.
- Python dependencies: `pip install -r requirements.txt`
- LaTeX (latex module): TeX Live, with newtx, microtype, siunitx, booktabs, cleveref, pgfplots, tikz-cd,
  chemfig, mhchem, tcolorbox.
- Blender (blender module): `pip install bpy` (the Python version is tied to the Blender version), or run
  `blender -b -P script.py` inside Blender.

## Quick start with the figure tools

```python
import sys; sys.path.insert(0, "research-os/modules/paper/scripts")
from figstyle import use_journal, new_figure, label_panels, save

use_journal("nature")                       # nature | science | cell | aps | acs | pnas | springer | math
fig, axes = new_figure("double", ncols=3, height_mm=55)
# ... draw ...
label_panels(fig, axes)                     # Nature: a b c; Science/Cell/PNAS: A B C; APS: (a) (b)
save(fig, "fig1")                           # fig1.pdf + fig1.png (600 dpi)
```

```bash
python research-os/modules/paper/scripts/check_figure.py fig1.pdf --journal nature
python research-os/modules/paper/scripts/cvd_check.py fig1.png
python research-os/modules/paper/scripts/cvd_check.py --palette "#0072B2,#D55E00,#009E73"
python research-os/modules/latex/scripts/texlint.py --layout paper.tex     # typography + page layout
python research-os/modules/latex/scripts/proselint.py paper.tex            # language rules (stock phrases, hidden steps, ...)
python research-os/modules/paper/scripts/design_audit.py --brief design.toml --paper paper.pdf --tex paper.tex --figures figs/*.pdf
```

Or use the style alone: `plt.style.use("research-os/modules/paper/styles/nature.mplstyle")`.

## How reliable the numbers are

Every number in `references/journals/quick-specs.md` is marked with its source: **official** (read directly
in the journal's author guidelines at the time of writing) or **unverified** (the website refused
automated access; taken from a secondary summary). Journals change their requirements; check the website
before submitting.

The data in the examples (dose–response, kinetics, fluorescence images, …) are synthetic or illustrative
and only demonstrate layout; the benzene molecule uses ideal geometry; the writing examples are fictional.

## Licence and credits

The skill suite is open source under the [Apache License 2.0](LICENSE) (see also `NOTICE`). You may use,
change and redistribute it, also commercially, provided you keep the licence and notices and say what you
changed; the licence also grants a patent licence from each contributor. The `research-os` folder carries
its own copy of `LICENSE`, so the installed skill stays correctly licensed.

Journal conventions are summaries of each journal's public author guidelines, with links to the originals;
the top-venue study (the venue module) describes the structure of published papers in our own words and
reproduces none of their text or figures. No code from the upstream repositories is included: they are
installed from their original locations, under their own licences, by `install_upstream.py`. References
and credits are in `CREDITS.md`.

## Using it responsibly

- **Your own account, your own use.** The suite runs inside your own agent (Claude Code, Codex, ...) on your
  own account and follows that service's terms and usage policy. A subscription plan is meant for one
  person's ordinary use; if you build a product or service for other people on top of this suite, use an API
  key under the provider's commercial terms. Do not share accounts or sign-ins.
- **Unattended runs have a limit.** The Stop hook sends the agent back to work while the goal is unmet, but
  at most `max_blocks_per_session` times in one session (20 by default, `policy.toml` [goal]; 0 turns it
  off). After that the session ends and you start the next one.
- **Safety stops are final.** If a platform safety check or a denied permission stops a step, the suite
  records `goal.py pause --reason safety-stop`, keeps what was written, leaves the rest pending and tells you.
  It never retries, rewords, reroutes or hides the request to get past the check. Agents are asked only for
  research records (what was tried, the result, the evidence, the cause of failure), never for their
  thinking or a session transcript. `usage.py` reads token counts from session records and nothing else.
- **Declare AI help.** Before work starts (P0), the suite asks whether the venue, course or contest allows AI
  help and how it must be declared. Every paper template has a "Use of AI tools" section;
  `package_check.py` (K9) and `pdf_audit.py` (A17) fail until it is written. The stock-phrase check (L1) is
  about clear writing, not about hiding AI use.
- **Quote little.** `methodology/prior/` keeps the statements of other people's theorems that the project
  uses, with their source, and summarizes the rest in your own words: no proofs, whole papers or long
  passages. Look through it before you publish or share a project folder; `package_check.py` (K10) keeps it
  out of a submission package.

## Contributing

Issues and pull requests are welcome. Before you open a pull request:

1. Run the tests of the parts you changed: `python tests/install/test_install.py` and
   `tests/install/test_rules_kept.py`; `python tests/research-os/test_tools.py`,
   `test_bets.py`, `test_goal.py`, `test_lock_seed.py`, `test_integrity.py`, `test_keep.py`, `test_state.py`, `test_review.py`,
   `test_upgrade.py`, `test_usage.py`, `test_codex.py`, `test_literature.py`, `test_adapters.py`, `test_lean_review.py`, `test_backup.py`, `test_lean_version.py`, `test_survey.py`; `python tests/talk/test_talk_audit.py`; `python tests/benchmark/test_benchmark.py`; `python tests/paper/test_design_tools.py`,
   `test_integrity_tools.py`, `test_pdf_audit.py`, `test_intro_audit.py`, `test_symbol_map.py`, `test_figure_text.py`, `test_operation_figures.py`, `test_emphasis.py`; `python tests/venue/test_style_match.py`;
   `python tests/model-paper/test_model_tools.py`; and, if you touched the
   Lean audit and have Lean installed, `python tests/research-os/lean_e2e.py`.
2. Write instructions in plain English, one rule per sentence, with an example where a rule is easy to
   misread. Every rule that can be checked by a script should be.
3. Do not add text, figures or code copied from papers, books or other repositories. Summarise in your own
   words and cite the source in `CREDITS.md`.

By contributing you agree that your contribution is licensed under the Apache License 2.0.

## Disclaimer

These skills make AI agents more careful; they do not make their output correct. A result that passed every
gate here still needs a human expert to read it before it is published or relied on.
