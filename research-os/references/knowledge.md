# Long-term memory: case library, methods handbook, theorem catalog

A research project runs for months. After a few months the log holds hundreds of attempts, and no person and
no AI session can remember all of them: which routes were tried, why they failed, which technique worked
where, what the exact hypotheses of a lemma were. The log (`rlog.py`) **records things as they happen**; the
methodology (`kb.py`, source of truth `methodology/entries.jsonl`, append-only and hash-chained) makes them
**findable and reusable later**.

The methodology has two halves (`methodology/README.md`): **prior work** (`methodology/prior/`: theorems and
methods from the literature, copied with their source and whether the original was read, and every search,
type `search`, id `KS###`, so nothing is searched twice; `kb.py prior <words>` before a search) and **own
findings** (`methodology/own/`: an own theorem or method only after the write chain of `write-rules.md` §7,
a verified claim and a red-team significance review with verdict `keep`; plus the cases and pitfalls
distilled from the log). `kb.py render` writes both halves' pages and `METHODOLOGY.md`, the map of the
project folder.

## 1. Entry types

| Type | Id | Required (`kb.py add <type>` refuses an entry without them) | Purpose |
|---|---|---|---|
| `case` | KC001… | `--title`, `--situation`, `--tried`, `--outcome`, `--why`, `--lesson`, `--source` | A concrete success or failure. Add `--revive-if` for "under what conditions this is worth retrying". |
| `method` | KM001… | `--name`, `--when`, `--steps`, and `--source` (own: plus `--claim` verified and `--review` RT###) or `--lit` with `--read-source` (prior) | A reusable technique. Write prerequisites (`--prereq`) and traps (`--pitfalls`); record where it succeeded and failed with `worked-in` / `failed-in` links. |
| `theorem` | KT001… | `--name`, `--statement`, **every hypothesis** (`--hyp`, repeatable), `--conclusion`, `--applies-when`, and `--claim` with `--review` (own: the write chain) or `--lit` with `--read-source original\|cited` (prior) | A result that can be carried over to other problems. |
| `pitfall` | KP001… | `--name`, `--signals`, `--why`, `--instead` | A recurring type of mistake. Link concrete cases to it with `instance-of`. |
| `search` | KS001… | `--query`, `--where`, `--found` (and `--read` for what was read in full) | A literature search, recorded so it is not made twice; `kb.py prior <words>` finds it. |

`--outcome` takes the same five values as an attempt's `--result`: `worked`, `failed`, `partial`,
`inconclusive`, `abandoned`. A theorem with no hypotheses still needs `--hyp none`.

**Sources MUST exist.** `--source` accepts only ids that exist: log ids (`S02.R01.A3`, `M002`, `L004`),
ledger claim ids, or existing knowledge-base ids. This way every entry can be traced back to the original
record from the time, rather than being a summary written from memory.

**A theorem's credence is read live from the ledger.** For a theorem registered with `--claim C012`, the
handbook shows C012's current status (verified / suspended / refuted). If C012 is later refuted,
`kb.py check` reports that the entry must be revised or retired. A literature theorem registered with
`--lit` is shown as "literature, not checked against the source here". To rely on it in a proof you still
need a ledger claim of type `literature` (the theorem and its conditions read in the original source).

## 2. Relations (`kb.py link A <relation> B [--note "..."]`)

| Relation | Use |
|---|---|
| `worked-in` / `failed-in` | method → attempt: where the method succeeded and where it failed. The handbook shows a record such as "worked 3 / failed 1". |
| `used-in` | theorem or method → attempt or claim: where it was used |
| `unlocked` | theorem → step or claim: which step it made possible |
| `instance-of` | case → pitfall: this case is one instance of that kind of mistake |
| `generalizes` / `refines` / `see-also` | relations between entries |

## 3. Retrieval: search before every attempt

```bash
python tools/research-os/kb.py brief "use local search to show that 3×3 has no rank-22 decomposition"
```

`brief` searches the knowledge base, the log (dead ends, methods, lessons), the ledger and the cross-project
library together, and prints the matches grouped in this order: matching pitfalls → dead ends already hit in
this project → methods to consider (with their worked/failed record) → theorems that may apply (with
credence and the conditions under which they apply) → similar cases. Log entries already distilled into a
knowledge-base entry are not listed again; the entry is shown instead. `--local` leaves the cross-project
library out; `--limit N` changes the number of results (default 8).

`rlog.py round open` runs `brief` automatically on the round's goal and hypothesis. Before starting a
specific attempt, run `brief` again with a description of the attempt's method. If `brief` lists a dead end
of the same kind, the attempt record MUST state either how this attempt differs from that dead end, or why
that dead end's revive-if condition now holds.

How matching works: the search uses the FTS5 full-text index of Python's built-in SQLite with the trigram
tokenizer; the index is rebuilt from the jsonl files on every query, so nothing needs to be installed. Query
words of 3 or more letters (common stop words removed) are matched as substrings and combined with OR, so
`symmetr` finds both "symmetry" and "symmetric". Runs of CJK characters are cut into overlapping 3- and
2-character pieces. Matching is literal, not semantic: "slow" does not find "timed out". When writing an
entry, MUST put synonyms and alternative phrasings into `--tag`; retrieval depends on it.

Related commands: `kb.py search <words> [--global]` (plain search; `--global` includes the library),
`kb.py analogies <words>` (entries elsewhere that look alike), `kb.py stuck S03` (a step that is not moving:
its failures side by side and ranked next moves; see `exploration.md`).

## 4. Curating into a handbook

The log is the full record of attempts and results; the handbook is the curated reference built from it. `policy.toml` sets how often to curate:

```toml
[knowledge]
consolidate_every = 6      # remind after every 6 closed rounds, if items are pending
# library = "~/research-library"
```

Procedure:

1. Run `kb.py pending`. It lists everything not yet cited by any entry and not skipped: successful and
   failed attempts, methods and lessons in the log, verified lemmas/theorems/computations/counterexamples/
   nonexistence/literature claims, and refuted claims.
2. Handle each item by this table:

   | Item | Action |
   |---|---|
   | A failed or partial attempt | Add a `case`. When the same kind of failure appears a second time, add a `pitfall` and link both cases to it with `instance-of`. |
   | A successful, reusable attempt | Add a `method`, or link it to an existing one: `kb.py link KMxxx worked-in <attempt>`. |
   | A verified claim | Add a `theorem` entry with every hypothesis as its own `--hyp`; `--applies-when` says "what kind of problem should make you think of it". |
   | A refuted claim | Add a `case` stating the counterexample and which hypothesis was wrong. |
   | Not worth keeping | `kb.py skip <id> --why "..."` |

3. Run `kb.py render` to generate `methodology/HANDBOOK.md` (and the prior, own and project-map pages): quick reference (pitfalls, methods used,
   theorems) → methods → theorem and lemma catalog → pitfalls → case library → tag index. When nothing is
   pending, `render` records a consolidation and the reminder counter resets.
4. An entry that is outdated or wrong: `kb.py revise ID --set field=new-value --why "..."` or
   `kb.py retire ID --why "..."`. Nothing is deleted; the history stays readable.

The project template includes a `librarian` subagent for this job. It curates only what is in the log and
the ledger and MUST NOT add its own speculation.

## 5. Seed entries

A new project automatically loads 29 general entries (`scripts/seeds/heuristics.jsonl`):

- 13 proof and research heuristics (methods): specialize to the smallest cases, strengthen the statement
  then induct, invariants and monovariants, the extremal principle, double counting, the probabilistic
  method, symmetry reduction, the linear-algebra (dimension) method, compactness and passing to a limit,
  minimal counterexample, change of representation, computational exploration → conjecture → proof, and
  calibrating a search before trusting it.
- 6 common pitfalls: treating an uncalibrated search failure as nonexistence, floating-point numerics taken
  as proof, proving something other than the stated claim (statement drift), circular dependency, citing a
  theorem without checking its hypotheses, and self-review counted as independent verification.
- 10 frequently used theorems, including several relevant to your problems: tensor rank and flattenings,
  the rank of 2×2 matrix multiplication is 7, the upper bound 23 for 3×3 (Laderman 1976) and the lower bound
  19 (Bläser 2003), Stromquist's inscribed square theorem (1989), and error bounds for harmonic numbers and
  the Euler–Mascheroni constant.

The bibliographic data of the seeds was checked against Crossref, but the theorem statements are
paraphrases, not copied from the original papers. **They are marked "seed: not checked in this project".**
Before relying on one in a proof, read the original and register it as a ledger claim of type `literature`.

Until a seed has worked once in this project (a `worked-in` link), the handbook lists only its name at the
end of the quick reference.

## 6. Cross-project library

```bash
export RESEARCH_LIBRARY=~/research-library     # or set library under [knowledge] in policy.toml
python tools/research-os/kb.py publish KM014   # a method: must have worked at least once
python tools/research-os/kb.py publish KT011   # a theorem: must be verified in the ledger
python tools/research-os/kb.py library         # list the library
python tools/research-os/kb.py search symmetry --global
```

Publishing records the source project, the original entry id, the credence at the time and the worked/failed
record. `brief` searches the library by default (`--local` turns that off). The library is also append-only
and hash-chained. This way the search calibration and symmetry reduction learned on 3×3 matrix
multiplication can be found again while working on the square peg problem or Euler's constant.

## 7. Optional: external memory tools

`kb.py` depends on no external tool. The tools below can complement it. Existence and licences were checked
through the GitHub API on 2026-12-16; none of them is bundled in this repository.

| Tool | Stars | Licence | Good for | Relation to `kb.py` |
|---|---|---|---|---|
| The memory server in [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers) | 93k | MIT, moving to Apache-2.0 | Knowledge-graph memory of entities and relations, connected to Claude Code over MCP | Suited to relations between people and projects; research claims still live in kb |
| [thedotmack/claude-mem](https://github.com/thedotmack/claude-mem) | 123k | Apache-2.0 | Captures Claude Code session content automatically and injects it into the next session | Session-level automatic memory; it records "what happened" without distinguishing verified from unverified, so it MUST NOT be used as evidence |
| [doobidoo/mcp-memory-service](https://github.com/doobidoo/mcp-memory-service) | 2.2k | Apache-2.0 | Memory service with semantic (vector) search | When you need "similar meaning" rather than literal matches, import `knowledge/entries.jsonl` into it |
| [basicmachines-co/basic-memory](https://github.com/basicmachines-co/basic-memory) | 5k | AGPL-3.0 | Knowledge base built on Markdown files, connected over MCP | AGPL: run it only as a separate program; do not merge its code into this repository |
| mem0, graphiti, letta, cognee | 26k–70k | Apache-2.0 | Memory frameworks for application development | Need a service or database; not needed for personal research; listed for reference |

Rule: memory from external tools is a **clue**, never evidence. Anything that goes into `results/` MUST
still go through the ledger and the gate. Most of these tools require installing Node or Python packages or
running a service; ask the human before installing (see "Stop and ask the human" in `SKILL.md`).

## 8. Prior work side by side, and new papers

**Comparison table.** Every source note starts with six one-line fields: Problem, Method, Result, Assumptions,
Limits, Open (`methodology/prior/notes/README.md`). `kb.py table [<words>]` puts the notes side by side in
`methodology/prior/TABLE.md`, lists the open questions the sources name, and lists the notes that still lack a
field. Run it at the end of P1, before the questions back to the human (`modules/methods/GUIDE.md` §1b), and
again when new notes come in. The table is generated: correct a note, never the table. A cell is a summary for
orientation; a result enters a proof only through a `literature` claim read in the original. An open question
from the table is a lead for the plan, and before it becomes the project's question a recorded search checks
that no later paper settled it.

**New-paper watch.** Put the topic words, arXiv categories and author names in `policy.toml [watch]` (the
human's choice). `watch.py run` asks the public arXiv and OpenAlex APIs for papers since the last run and writes
`methodology/prior/watch/<date>.md`: title, authors, date, link, the start of the abstract, the query that found
it, and the number of words it shares with `RESEARCH.md` and the plan. Papers already in a digest or in
`methodology/prior` are left out. Only the query words leave the computer.

- The digest is a list of leads. For the papers worth reading, the reader subagent writes a note with the
  comparison fields and records the search with `kb.py add search`; only then can a result be used.
- A new paper that may settle, overlap or contradict the project's question goes to the human at once, with the
  link, before more work is spent on the affected step.
- To run it every morning or every week, schedule `python tools/research-os/watch.py run` (in the project root)
  with a Claude Code routine, a Codex automation or cron, and have the next session read the newest digest. The
  schedule lives outside the skill; `watch.py` itself never runs on its own.
