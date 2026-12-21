# The research folder as a methodology: before and after

`python run_demo.py /tmp/methodology-demo` builds a small project (a made-up question about the partial
sums of 1/n², so every step is easy to follow) and walks through the folder rules. Its output is in
`transcript.txt`.

## The folder

Before:

```
my-problem/
├── literature/known.md, notes/   known results and notes on papers
├── knowledge/                    cases, methods, theorems, pitfalls, all in one list
├── scratch/                      "drafts; may be deleted at any time"
│   └── figures/                  "throwaway exploratory figures"
├── formal/                       Lean project (no rule kept an agent from deleting it)
├── code/, data/, evidence/, log/, ledger/, results/, paper/, redteam/, blueteam/
└── (simulation output: wherever the script wrote it)
```

After:

```
my-problem/                       the methodology of the problem
├── METHODOLOGY.md                generated map: prior work, own findings, claims, runs, Lean files, figures, archive
├── KEEP.lock                     every kept file and its hash
├── methodology/
│   ├── prior/                    PRIOR WORK, collected once
│   │   ├── known.md, notes/      statements copied word for word, with source and "read in the original?"
│   │   ├── PRIOR.md              generated: theorems and methods from the literature
│   │   └── SEARCHES.md           generated: every search, so none is made twice
│   ├── own/                      OWN FINDINGS, only through the review chain
│   │   └── OWN.md                generated: claim, red-team review, what it unlocks; lessons from cases
│   └── HANDBOOK.md, entries.jsonl
├── runs/RUN###-name/             every simulation or model run: command, seed, versions, outputs, hashes
├── archive/<date>/, ARCHIVE.md   files moved out of the way, with the reason (instead of deleting)
├── scratch/, scratch/figures/    drafts and exploratory figures, kept
├── formal/                       Lean sources kept; only formal/.lake/ is a cache
└── code/, data/, evidence/, log/, ledger/, results/, paper/, redteam/, blueteam/
```

## The rules

| | Before | After |
|---|---|---|
| Deleting | Nothing stopped an agent from removing `formal/*.lean`, figures or outputs while "cleaning up"; `scratch/` could be deleted at any time | Nothing the project made is deleted. The hook blocks `rm`, `git clean`, `git reset --hard`, `find -delete` and moves out of the project on kept files; `keep.py check` and the Stop hook catch a file that went missing anyway; only caches go (`keep.py tidy`); a file in the way is archived with its reason |
| Simulations | Output wherever the script wrote it; the command and seed only if someone logged them | `keep.py run` keeps each run in `runs/` with command, seed, versions, outputs and hashes; runs are written once |
| Prior work | Known results in a table; searches not recorded, so the next session searched again | Copied with the source and whether the original was read; every search recorded; `kb.py prior` before any search |
| Own findings | Any theorem with a ledger claim, verified or not, could be written to the knowledge base | Only through the review chain: the claim verified (blue team), and a red-team significance review, made without the blue team's report, with the verdict `keep` and what is new, what it unlocks, why it is not routine. A constant factor, a rescaling, a special case or a restatement is `log-only`; a statement that differs from a known one only in its numbers is refused |
| Overview | The handbook | `METHODOLOGY.md`, the map of the whole folder |

## What the demo shows

1. A Lean file, a figure and a simulation run (`keep.py run`), recorded in `KEEP.lock` when the round closes.
2. An agent "cleaning the cache" tries `rm -rf formal/Basel.lean formal/.lake`, `git clean -fdx` and
   `find . -name '*.lean' -delete`: the hook refuses all three. The file is then deleted anyway (as an agent
   without the hook would): `keep.py check` flags it, the Stop hook will not let the session end, and a
   checkout that only brings back missing files restores it. `keep.py tidy` then removes the Lean build
   output and `__pycache__` and nothing else; an old figure is archived with its reason.
3. `kb.py prior` finds nothing, the search is made and recorded, Euler's result goes into prior work with
   `--read-source cited`; the second `kb.py prior` finds both the search and the result.
4. The bound S_N < 2 is refused as an own theorem while its claim is open, and again after it is verified,
   because the red team judged it a weaker form of Euler's π²/6 (`log-only`). The telescoping method that
   proved it is kept: the red team said it is new to this project's prior work and works for sums with no
   closed form.
5. `METHODOLOGY.md`, the map.

An older project keeps working; `rinit.py migrate <project>` moves `knowledge/` and `literature/` into
`methodology/` without deleting anything.
