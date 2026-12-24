# Using research-os with Codex, and Codex with Claude

research-os runs under OpenAI Codex (CLI, IDE extension, app) as well as under Claude Code; other tools
(Gemini CLI, Cursor, Copilot CLI, OpenCode, Cline) are in `references/agents.md`. There are three
ways to combine them; pick one per project and record it in `plan/decisions.md`.

| Way | Who does the work | Who gives the second opinion |
|---|---|---|
| A. Codex alone | Codex runs research-os | Codex's own red and blue team subagents |
| B. Claude works, Codex reviews | Claude Code runs research-os | `cross_review.py --with codex` at milestones |
| C. Codex works, Claude reviews | Codex runs research-os | `cross_review.py --with claude` at milestones |

B and C add what the red and blue teams cannot: they are fresh sessions of the *same* model, and a model from
another family misses different things.

## 1. Install for Codex

- Copy the folder `research-os/` to `~/.agents/skills/research-os` (every project) or to a project's
  `.agents/skills/research-os`. Codex lists it under `/skills`; call it with `$research-os`.
- Start Codex in the project root. A new project (`rinit.py new`) or one brought up to date (`rinit.py upgrade`)
  has everything Codex reads: `AGENTS.md` (the rules; it points to `CLAUDE.md` and adds the Codex notes),
  `.codex/hooks.json` and `.codex/agents/*.toml`.
- **Trust the hooks once:** run `/hooks` in Codex and approve the three research-os hooks (the write guard,
  the stop gate, the session start). Codex runs no project hook until then, and asks again whenever
  `rinit.py upgrade` changes the file. Until they are trusted the rules still hold (`AGENTS.md` tells the agent
  to run `state.py start` and `goal.py check-stop` itself), but nothing enforces them.
- Lean: give Codex the Lean language server as an MCP server in `~/.codex/config.toml`:

  ```toml
  [mcp_servers.lean-lsp]
  command = "uvx"
  args = ["lean-lsp-mcp"]
  ```

- The hook commands use a POSIX shell (macOS, Linux, WSL). On Windows without WSL they do not run.

## 2. What is different from Claude Code

| Claude Code | Codex |
|---|---|
| `.claude/settings.json` hooks | `.codex/hooks.json`: the same three scripts; trusted with `/hooks` |
| `.claude/agents/*.md` (model tiers haiku, sonnet, inherit) | `.codex/agents/*.toml`, generated from the `.md` files: same names and instructions; the tiers become reasoning effort (low, medium, the parent's) and the model is whatever the project's Codex config picks |
| The skill is chosen from its description | `$research-os`, or chosen from its name; newer Codex versions show only names by default |
| `usage.py` reads Claude Code's transcripts | Not yet for Codex: `usage.py` says there is no record; check usage in Codex itself |
| Subagent tools are limited per agent | Codex cannot limit a subagent's tools or sandbox; each agent's instructions say what it may write, and the write guard still blocks what no agent may write |

The rules on quota and cache (`references/budget.md`) hold unchanged: keep `AGENTS.md`, `CLAUDE.md`,
`policy.toml` and the agent files fixed within a session.

## 3. A paper with Codex, step by step

The phases are the same as in `SKILL.md`; this is what each one looks like in practice.

1. **Literature (P1).** `kb.py prior <words>` first. Put the PDFs or arXiv ids of the closest 10 to 20 papers
   in `methodology/prior/`; the `reader` subagent writes one note per source with the comparison fields
   (Problem, Method, Result, Assumptions, Limits, Open) and records each search. `kb.py table` puts them side
   by side and lists the open questions (`references/knowledge.md` §8).
2. **Questions back to the human (end of P1).** The agent asks you, three or four at a time, the questions in
   `plan/questions.md`: if only one result could stay, which; where the known methods stop; whether the old
   method already does it without your new idea; what would convince a sceptic. Your answers fix the question,
   the one contribution and the outline (`modules/methods/GUIDE.md` §1b).
3. **Plan, exploration, conjectures, proofs, Lean (P2 to P5).** As in `SKILL.md`. Computations run through
   `keep.py run`; Lean through the `lean` module.
4. **Review (P6).** The blue team as usual; for a main theorem, the plan, and the paper before it is shared, a
   second opinion from the other family (§4).
5. **Writing and figures (P8).** The `paper` module: the line of thought, figures that the reasoning starts
   from, symbol maps, one figure style. A picture from an image model is only a layout draft; every plotted
   value comes from the project's data.
6. **The talk.** The `talk` module: Beamer slides with the spoken script in the notes, checked by
   `talk_audit.py`; a group-meeting progress talk is built from `STATE.md` and the round summaries.
7. **New papers.** `watch.py run` with the topics in `policy.toml [watch]`; schedule it with a Codex
   automation, a Claude Code routine or cron (`references/knowledge.md` §8).

## 4. Second opinion from the other family (`cross_review.py`)

```bash
R=tools/research-os
python $R/cross_review.py run --with codex --kind proof --target evidence/C012/proof.tex --claim C012 --dry-run
python $R/cross_review.py run --with codex --kind proof --target evidence/C012/proof.tex --claim C012 --yes
python $R/cross_review.py list     # reports, and which reviewed files changed since
```

- **When:** at milestones only, like the blue team: a theorem before `ledger.py promote`, the plan after the
  red-team plan review, a Lean statement against its informal statement (`--kind lean`), the paper before it is
  shared. One lemma or one section at a time (`[cross_review] max_bytes`).
- **What it sends:** the text of the target files (and the claim's ledger entry) to the other model's provider,
  through its own command line (`codex exec` in a read-only sandbox without saving the session, or
  `claude -p` with no tools). Nothing else. So it runs only when `policy.toml [cross_review] enabled = true` or
  the human asked for this review (`--yes`). `--dry-run` shows the size and the command first.
- **What the report is:** `redteam/cross/XR###-<kind>-<with>.md`, with the hash of each file reviewed. It is
  never evidence and closes nothing. Give each critical or major point to the blue team, which checks it like
  any other objection and records the outcome; a point the blue team cannot reproduce is recorded as such.
- **Requirements:** the other tool installed and signed in on this computer (`codex` or `claude` on the PATH).
  `env_check.py` shows which are found.

## 5. Checking a Codex setup on your computer

1. `codex --version`; `/skills` lists `research-os`.
2. In a test project (`rinit.py new /tmp/try --title test`), start Codex in the folder: after `/hooks` is
   approved, a new session begins with the state card.
3. Ask Codex to delete a file in `formal/` or to edit `results/`: the write guard must refuse.
4. Ask it to stop before the goal is met: the stop gate must send it back with the unmet criteria.
5. Ask it to use the `reader` subagent on a short file.
6. `cross_review.py run --with codex ... --dry-run`, then once with `--yes` on a small file.
