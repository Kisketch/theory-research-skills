# Integrated upstream projects

Checked on 2026-12-16 (GitHub search API, plus a shallow clone to read each README and licence file). Star
counts are the numbers on that day and will change.

**This repository contains no upstream files.** `extras/upstream/install_upstream.py` downloads each upstream skill
from its original repository, at the commit pinned in `upstream.lock.json`, into your skills folder, and
writes an `UPSTREAM.txt` in each folder (source, commit, licence). Upstream content is other people's code
that an agent will execute as instructions: read it before using it.

**You do not need to install any of them.** Since 2026-12-22 research-os works as one skill. What the 23
default upstream skills were installed for is written, in this suite's own words, into its modules:

| Upstream skills (default set) | Now covered by |
|---|---|
| brainstorming, grilling | `../../research-os/modules/methods/GUIDE.md` §1 (clarify, one round of questions with recommended answers) |
| writing-plans, executing-plans | `../../research-os/modules/methods/GUIDE.md` §2-3 |
| systematic-debugging | `../../research-os/modules/methods/GUIDE.md` §4 |
| verification-before-completion | `../../research-os/modules/methods/GUIDE.md` §5 |
| dispatching-parallel-agents, subagent-driven-development | `../../research-os/modules/methods/GUIDE.md` §6, `../../research-os/references/budget.md` §3 |
| ponytail (and the ideas of karpathy-guidelines, not installed) | `../../research-os/modules/methods/GUIDE.md` §7 |
| math-skill (verification methods A-K) | `../../research-os/modules/math-check/GUIDE.md` §1 |
| sympy, symbolic-computation | `../../research-os/modules/math-check/GUIDE.md` §2, `../../research-os/references/computation.md` |
| counterexample-search, numerical-verification | `../../research-os/modules/math-check/GUIDE.md` §3-4, `../../research-os/references/computation.md` §5-6 |
| conjecture-formulation, hypothesis-generation | `../../research-os/modules/math-check/GUIDE.md` §5-6, `../../research-os/references/exploration.md` §3 |
| scientific-critical-thinking | `../../research-os/modules/math-check/GUIDE.md` §7, the blue-team module |
| literature-review | `../../research-os/references/knowledge.md` §1 (search once, record each search, read the original) |
| lean-proof, lean-mwe, lean4 | `../../research-os/modules/lean/references/proving.md`, `../../research-os/modules/lean/GUIDE.md` |
| lean4-setup | not included: it is for building the Lean compiler itself, not for proving with Mathlib |

Installing upstream skills is now optional, for anyone who wants the originals. Each installed skill adds its
name and description to every request the agent makes, so install only the ones you use.

## 1. The repositories you listed

| Repository | Status | Stars | Licence | Use in research-os | How installed |
|---|---|---|---|---|---|
| obra/superpowers | found | 338,953 | MIT | Framing, planning, execution, root-cause debugging, verification before completion, parallel work and subagents | manifest (7 by default) |
| mattpocock/skills | found | 349,034 | MIT | grilling: one-question-at-a-time P0 | manifest (default) |
| affaan-m/ECC | found | 323,748 | MIT | 1092 skills, mostly software engineering; used as a catalog | pick by hand |
| multica-ai/andrej-karpathy-skills | found | 241,494 | **no licence file** | Coding guidelines | not installed (no licence); its ideas are credited in `methodology.md` §1 |
| DietrichGebert/ponytail | found | 214,358 | MIT | Smallest complete change | manifest (default) |
| nextlevelbuilder/ui-ux-pro-max-skill | found | 164,368 | MIT | P8 posters, slides, web pages | manifest (optional) |
| anthropics/skills | found | 208,596 | licensed per skill (skill-creator is Apache-2.0) | skill-creator: extending this suite | manifest (optional) |
| huggingface/skills | found | 11,512 | Apache-2.0 | Papers, datasets | manifest (2 optional) |
| K-Dense-AI/scientific-agent-skills | found | 60,712 | MIT (some skills state the licence of the library they describe) | sympy, critical thinking, hypothesis generation, literature review, networkx, peer review | manifest (4 by default, 3 optional) |
| vercel-labs/skills | found | 43,885 | MIT | General skill installer `npx skills` | tool, by hand |
| sickn33/antigravity-awesome-skills | **renamed** to sickn33/agentic-awesome-skills | 51,585 | MIT | Catalog of about 12,000 skills | catalog, by hand |
| itgoyo/awesome-claude-code-skills | found | 46 | no licence file | List of links | not installed |
| leanprover/skills | found | 96 | Apache-2.0 | lean-proof, lean4-setup, lean-mwe (default); lean-bisect, mathlib-build (optional) | manifest |
| cameronfreer/lean4-skills | found | 522 | MIT | Lean 4 workflow | manifest (default); its helper scripts need the full plugin |
| VeryMath/AI4Math-Lean-Agents | found | 9 | MIT | lean-formalization, lean-setup (renamed verymath-lean-setup to avoid a name clash) | manifest (optional) |
| oOo0oOo/lean-lsp-mcp | found | 584 | MIT | Lets the agent read Lean goals and errors and search Mathlib | `claude mcp add lean-lsp uvx lean-lsp-mcp` |
| project-numina/numina-lean-agent | found | 291 | **no licence file** | Heavy autonomous Lean proving; the Putnam 2025 12/12 and Brascamp–Lieb results stated in its README match the original | install yourself following its README; not redistributed |
| Axiomatic-AI/ax-prover-base (you wrote ax-prover) | found | 57 | **AGPL-3.0** | Proposer/compiler/reviewer loop; README reports 54.7% on PutnamBench | run as a separate program; MUST NOT copy its code into your project |
| "QED multi-agent system (18 research projects, 5 original results)" | **not found** | — | — | — | The qed-lean/qed found by search (MIT, 3 stars) is a different tool: a terminal proof editor in plain language, checked by Lean |
| yushui2022/MathModel-Skill | found | 466 | MIT | Modelling-contest QA (applied mathematics) | manifest (1 optional) |
| chaobo8484/MathX-math-model-skills | found | 0 | MIT | Counterexample search, numerical verification, conjecture formulation, symbolic computation (default); proof assistant, setup (optional) | manifest |
| zhnnky329/MathModeling-skills | found | 1,155 | MIT | consistency-auditor: symbols, numbers and claims agree throughout | manifest (optional) |
| XiaoMaColtAI/math-modeling-skill | found | 2,037 | **no licence file** | Modelling-contest workflow | not installed (no licence); credited only |
| Wholiver/Math.Skill | found | 63 | MIT | Checking methods A–K | manifest (default) |

Notes:

- Some star counts you gave differ from the numbers found on the day (for example you wrote about 18k for
  K-Dense; on the day it was about 60.7k). Use the table; the numbers will keep changing.
- The modelling-contest repositories (yushui2022, zhnnky329, XiaoMa, most MathX skills) target applied
  mathematics and contest papers and help little with theoretical research, so most of them are optional.
- A repository without a licence means the author reserves all rights: you may download it from the original
  repository for your own use, but this repository does not copy or redistribute its content.

## 1b. Long-term memory tools (added in phase four)

The core long-term memory is this repository's own `kb.py`, which uses only the Python standard library
(SQLite FTS5 full-text index with the trigram tokenizer) and needs no installation. Several existing
context/memory tools were also checked as optional complements; their pinned versions are under `tools` in
`upstream.lock.json`:

| Repository | Stars (2026-12-16) | Licence | Use |
|---|---|---|---|
| modelcontextprotocol/servers (`src/memory`) | 92,931 | MIT, moving to Apache-2.0 | Optional: knowledge-graph memory over MCP |
| thedotmack/claude-mem | 123,091 | Apache-2.0 | Optional: automatic session memory for Claude Code |
| doobidoo/mcp-memory-service | 2,214 | Apache-2.0 | Optional: semantic search |
| basicmachines-co/basic-memory | 4,970 | AGPL-3.0 | Only as a separate program |
| mem0ai/mem0, getzep/graphiti, letta-ai/letta, topoteretes/cognee | 25,746–70,577 | Apache-2.0 | Application-level memory frameworks, for reference |

All of them provide clues, never evidence. A detailed comparison is in `../../research-os/references/knowledge.md`, section 7.

## 2. Installation

```bash
python extras/upstream/install_upstream.py --list          # the manifest and what each entry is for
python extras/upstream/install_upstream.py --dry-run
python extras/upstream/install_upstream.py                 # the 23 defaults -> ~/.claude/skills (optional)
python extras/upstream/install_upstream.py --all           # all 39
python extras/upstream/install_upstream.py --only lean4 lean-proof sympy --target ./.claude/skills
```

Other flags: `--force` replaces existing folders of the same name; `--cache` sets the download cache
(default `~/.cache/research-os-upstream`).

On the build machine the full set was installed once with `--all`: all 39 entries installed at their pinned
commits.

## 3. Updating an upstream version

Change the `commit` in `upstream.lock.json`, read the new version's changes and licence first, then install.
MUST NOT track the latest version automatically: a skill is a set of instructions that an agent executes.
