# What a session reads at start, before and after

`python measure.py /tmp/session-start` builds a made-up project with a history (40 rounds, 120 attempts,
20 claims, methodology entries) and runs `state.py cost`.

## Before

Every session ran ten commands and read six files before any work:

```
rlog.py check && ledger.py check && kb.py check && bets.py check && goal.py check
kb.py brief "<goal>";  bets.py status;  goal.py next;  generalize.py due;  keep.py check
read RESEARCH.md, METHODOLOGY.md, plan/plan.md, the handbook's quick reference, the end of log/LOG.md,
results/INDEX.md
```

and the research-os skill was one 22 KB file: phases, roles, thinking, hard rules and the file index,
loaded whole.

## After

```
state.py start        (in Claude Code the SessionStart hook runs it)
```

prints one line per check (failures in full, the rest only their count; everything else goes to
`log/start-report.txt`) and ends with `STATE.md`:

```
# STATE
## Goal        the user's goal and each criterion, ticked or not
## Where       the open step and round
## Next        the first unmet criterion, and the last round's --next
## Blockers    a blocked bet, curation or a synthesis review due, missing kept files
## Last rounds the last three round summaries
## Counts      claims by status, attempts, rounds
```

The skill is a 7 kB router: how to start, a table of phases with what each must produce and which file to read on
entering it, the modules, one round, and the commands from a proof to a promoted theorem. The rules are in the
project's `CLAUDE.md`, each stated once.

## Measured (`measure.py`, 40 rounds)

| Read at session start | First version (2026-12-19) | 2026-12-27, before | Now |
|---|---|---|---|
| research-os `SKILL.md` | 22,020 bytes | 8,997 bytes | 7,326 bytes |
| start routine | 8,495 bytes | 1,957 bytes | 1,822 bytes |
| `CLAUDE.md`, sent with every request | 13,664 bytes | 24,046 bytes, ~6,000 tokens | 10,400 bytes, ~2,600 tokens |

`CLAUDE.md` is the stable prefix of every request, so it is served from the cache after the first turn. Token counts
are estimated at four bytes per token.

## Keeping the cache warm

`state.py start` records a hash of every file each request starts with (`CLAUDE.md`, `AGENTS.md`,
`GEMINI.md`, `policy.toml`, `.claude/settings.json`, the agents); `state.py stable` flags a date or a running
count in them (S1), a change since the session started (S2), and a `CLAUDE.md` that does not start sessions
with `state.py start` (S3). `rlog.py round close` refreshes `STATE.md` and prints any of these. The rules
behind them: `../../references/budget.md`.
