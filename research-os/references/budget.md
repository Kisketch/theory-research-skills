# Quota and cache: reading less, reusing more

A long project runs for hundreds of sessions, and each session pays twice: for what it reads and for what it
writes. Two habits cut most of the cost: read only what the step needs, and keep what every turn sends at the
front identical, so the prompt cache can reuse it.

## 1. How the prompt cache works (what matters here)

- Each request sends the same front part again: the tool definitions, the system prompt (with `CLAUDE.md`),
  the skill that was loaded, then the conversation so far. The cache reuses the longest **identical prefix**
  of an earlier request. Reading from the cache costs a small fraction of reading fresh input.
- One changed byte ends the match there: everything after it is read fresh again. A date written into
  `CLAUDE.md` on Monday makes Tuesday's prefix different from that point on.
- A cache entry lives for a few minutes (five by default) and each use renews it. A session that sits idle
  longer, waiting for a Lean build or a long simulation, pays for the whole prefix again.
- Switching model starts a new cache. Changing the tool set, the loaded skills, or thinking and effort
  settings can also invalidate it. Choose them at the start of a session and keep them.

## 2. Rules

| Rule | Why | Checked by |
|---|---|---|
| Start every session with `state.py start` and read `STATE.md`; open the log, ledger, handbook and references only when the step needs them | `STATE.md` is a few hundred tokens; the old routine read thousands | `state.py cost` |
| Files read by every session first (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `policy.toml`, `.claude/settings.json`, `.claude/agents/*.md`) hold no dates, times or running counts | they are the cache prefix; volatile facts go in `STATE.md` or the log, read last | `state.py stable` S1 |
| Do not edit those files during a session. Record a decision in `plan/decisions.md`; a rule change waits for the next session (and the human, if it loosens anything) | an edit invalidates the cache for the rest of the session | `state.py stable` S2 (hashes taken at `state.py start`) |
| `CLAUDE.md` starts sessions with `state.py start` | otherwise each session reads the whole project | `state.py stable` S3 |
| Logs, the ledger and the methodology are append-only | what a session read stays true; nothing earlier needs rereading | the hash chains (`check`) |
| Audit and check scripts print failures and counts; long output goes to a file | output enters the conversation and is paid for on every later turn | `state.py start` writes `log/start-report.txt` |
| Before a literature search, `kb.py prior <words>`; record each search | a search and its reading are among the most expensive steps | `methodology/prior/SEARCHES.md` |
| Run slow jobs in the background (in Claude Code: a background shell) and keep working; check the result when it ends | an idle session lets the cache expire | — |
| Write each round's `--summary` and `--next` so that a session that reads only `STATE.md` can continue | the state card is built from them; compaction and resumption rely on them | — |
| Same model, effort, tools and skills for the whole session | a switch starts a new cache | — |

## 3. Subagents: the cheap ones and the strong ones

A subagent starts from its own short prompt instead of the whole conversation, so handing it a self-contained
job is cheaper than doing the job in the main context. Match the model to the job:

| Subagent | Job | Model (frontmatter `model:`) |
|---|---|---|
| `reader` | read a paper or a long file and return a note: statement as the source gives it, hypotheses, location; format and link checks | `haiku` |
| `librarian` | distil the log into the methodology (the write chain still guards own findings) | `sonnet` |
| `blue-team` | independent verification of a claim | `inherit` (the main session's model) |
| `red-team` | reviews of bets, plans, papers and significance | `inherit` |
| `synthesizer` | general lemmas from families of results | `inherit` |

Proofs, Lean and both review teams stay on the strongest model: a cheap verdict that is wrong costs more than
it saved. Change a subagent's model in its file between sessions, not during one.

Brief a subagent with the fixed part first and the variable part last: the same opening lines (what it is,
what it reads, what it returns) every time, then the claim id or the paper. Subagents of one type then start
from the same prefix.

## 4. Measuring it

`state.py cost` prints what a session reads before its first piece of work, in bytes and estimated tokens (four bytes
per token). Measured use comes from the agent's own session records: `usage.py rounds` prints input, cache reads and
writes, output, the cache hit rate and the share spent on reviews for each round; `usage.py split` separates research,
reviews and the fixes they asked for. Where the agent keeps no such record they say so and print no number.
