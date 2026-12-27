# Credits and sources

All text in this skill suite is an original summary; no text from the projects or documents below has
been copied. The suite itself is licensed under the Apache License 2.0 (`LICENSE`, `NOTICE`); the projects
below keep their own licences. With thanks to:

## Official journal author guidelines (read 2026-12)
- Nature — Final submission; Research Figure Guide; Image integrity policy
- APS — PRL Publishing Guidelines; APS Journals Style Guide
- ACS — Author guidelines (JACS); Graphics and tables
- Annals of Mathematics — Submission guidelines
- Springer — Inventiones Mathematicae submission guidelines
- AMS — Graphics Guidelines; Author Handbook
- Cell Press — Crosstalk blog (graphical abstract; figure pitfalls); Cell Insight guide for authors
- Science, Cell figure guidelines, PNAS, Angewandte: the official websites could not be read directly; secondary summaries were used (manusights.com, conceptviz.app) and are marked "unverified"

## Literature
- Crameri F, Shephard GE, Heron PJ (2020) The misuse of colour in science communication. Nat Commun 11:5444. doi:10.1038/s41467-020-19160-7
- Wong B (2011) Points of view: Color blindness. Nat Methods 8:441. doi:10.1038/nmeth.1618
- Nuñez JR, Anderton CR, Renslow RS (2018) Optimizing colormaps with consideration for color vision deficiency. PLoS ONE 13:e0199239. doi:10.1371/journal.pone.0199239
- Rougier NP, Droettboom M, Bourne PE (2014) Ten Simple Rules for Better Figures. PLoS Comput Biol 10:e1003833. doi:10.1371/journal.pcbi.1003833
- Weissgerber TL et al. (2015) Beyond Bar and Line Graphs. PLoS Biol 13:e1002128. doi:10.1371/journal.pbio.1002128
- Krzywinski M, Altman N (2013) Error bars. Nat Methods 10:921–922. doi:10.1038/nmeth.2659
- Rossner M, Yamada KM (2004) What's in a picture? J Cell Biol 166:11–15. doi:10.1083/jcb.200406019
- Mensh B, Kording K (2017) Ten simple rules for structuring papers. PLoS Comput Biol 13:e1005619. doi:10.1371/journal.pcbi.1005619
- Whitesides GM (2004) Whitesides' Group: Writing a Paper. Adv Mater 16:1375–1377. doi:10.1002/adma.200400767
- Gopen GD, Swan JA (1990) The Science of Scientific Writing. American Scientist 78(6):550–558
- Halmos PR (1970) How to write mathematics. L'Enseignement Math. 16:123–152
- Knuth DE, Larrabee T, Roberts PM (1989) Mathematical Writing. MAA Notes 14
- Machado GM, Oliveira MM, Fernandes LAF (2009) A physiologically-based model for simulation of color vision deficiency. IEEE TVCG 15(6) — `cvd_check.py` uses its published simulation matrices
- Tao T, Career advice: https://www.math.ucla.edu/~tao/advice.html
- Higham NJ (2020) Handbook of Writing for the Mathematical Sciences, 3rd ed. SIAM. doi:10.1137/1.9781611976106
- Wong B (2010) Gestalt principles (Part 1). Nat Methods 7:863. doi:10.1038/nmeth1110-863; (Part 2) Nat Methods 7:941. doi:10.1038/nmeth1210-941
- Wong B (2011) Points of view: Typography. Nat Methods 8:277. doi:10.1038/nmeth0411-277
- Kobak D, González-Márquez R, Horvát E-Á, Lause J (2025) Delving into LLM-assisted writing in biomedical publications through excess vocabulary. Sci Adv. doi:10.1126/sciadv.adt3813 — evidence that certain style words surged after 2022; the stock-phrase list in `proselint.py` is our own
- Liang W et al. (2024) Mapping the Increasing Use of LLMs in Scientific Papers. arXiv:2404.01268
- Mantel W (1907) Problem 28. Wiskundige Opgaven 10:60–61; Turán P (1941) Mat Fiz Lapok 48:436–452 — the mathematics of the before/after sample paper

## Open-source tools and related skills (ideas only; no code copied)
- matplotlib (PSF-style licence)
- SciencePlots, John Garrett (MIT) — the idea of per-journal matplotlib style presets
- K-Dense-AI/claude-scientific-writer (MIT) and claude-scientific-skills — how scientific writing / visualization skills are organized
- ChenLiu-1996/figures4papers — a unified style for paper figures
- coleam00/excalidraw-diagram-skill (no licence file, so ideas only) — a diagram should still show the structure with its labels hidden, and should teach something checkable; one visual pattern per kind of idea; free text instead of boxed labels; rewritten as the shape test, the check test and the pattern table in `operation-figures.md`
- 0xe1337/thesis-figure-skill (MIT) — the figure contract before drawing (claim, deletion list, focal element) and TikZ engineering notes (rounded corners, arrowheads that scale with the line, `bending`, labels outside skewed scopes, vectors without `shorten`); rewritten as the four-line plan in `operation-figures.md` and section 16 of `aesthetic-principles.md`, no code copied
- subinium/3b1b-style-animation-skill and adithya-s-k/manim_skill (MIT) — concrete before abstract, the example before the definition; behind the explainer and operation figures
- K-Dense-AI/claude-scientific-skills (MIT) and dwzhu-pku/PaperBanana (Apache-2.0) were read; their data-integrity rules are already here, and their image-model pipelines are not used (see `schematics-and-tools.md`, AI image generators)
- google-gemini/demolab, skill research-visuals (Apache-2.0) — the subtraction pass, looking at every rendered figure against the text and fixing once before simplifying or dropping it, halos on text that crosses lines, no twin axes, raw values next to ratios, generated images only as layout sketches; rewritten for papers in `aesthetic-principles.md` sections 14–15, `figure-design.md`, `schematics-and-tools.md` and checked by `figure_text_check.py` and critique rules F11–F12
- Okabe–Ito palette; Paul Tol palettes; Scientific colour maps (Crameri); ColorBrewer

## Open-source software used by the sub-skills (the scripts only call their interfaces; this repository contains none of their code)
- Blender / bpy (GPL-2.0-or-later) — the `blender` module scripts model and render through the bpy API; rendered images belong to their author and are not subject to the GPL
- SciPy, pandas, NumPy, requests, NetworkX (BSD / Apache 2.0 licences) — `data` module and the example figures
- siunitx, booktabs, cleveref, newtx, microtype, PGF/TikZ, pgfplots, tikz-cd, chemfig, mhchem, tcolorbox from TeX Live (LPPL or GPL, as stated by each package) — templates and examples of `latex` module
- Data-source APIs (arXiv, Crossref, OpenAlex, PubChem, UniProt, RCSB PDB, NCBI E-utilities, OEIS) — terms of use are those on each provider's official website; `research-os/modules/data/references/data-sources.md` lists the links
- Shannon RD (1976) Revised effective ionic radii. Acta Cryst A32:751–767. doi:10.1107/S0567739476001551 — ionic radii in `crystal_lattice.py`
- Laderman JD (1976) A noncommutative algorithm for multiplying 3×3 matrices using 23 multiplications. Bull AMS 82:126–128; Bläser M (2003) On the complexity of the multiplication of matrices of small formats. J Complexity 19:43–60 — the upper and lower rank bounds in `g08_math_tensor.py`

## Upstream projects integrated and distilled by research-os (this repository contains none of their files; `install_upstream.py` installs them from the original repositories at pinned commits)

Their methods are restated in our own words, with no text copied, in `research-os/references/methodology.md` and in the methods, math-check and lean modules (`modules/methods/GUIDE.md`, `modules/math-check/GUIDE.md`, `modules/lean/references/proving.md`).
Checked on 2026-12-16. The full table (commit, purpose, installation method) is in `research-os/references/integrations.md`.
- obra/superpowers (MIT) — verification before completion, root-cause debugging, brainstorming, writing plans, subagents
- mattpocock/skills (MIT) — grilling: a one-question-at-a-time decision tree
- multica-ai/andrej-karpathy-skills (no licence file: credited for the idea only; not redistributed and no longer installed) — coding guidelines
- DietrichGebert/ponytail (MIT) — minimal complete changes
- anthropics/skills (skill-creator: Apache-2.0)
- huggingface/skills (Apache-2.0)
- K-Dense-AI/scientific-agent-skills (MIT) — sympy, scientific critique, hypothesis generation, literature review
- leanprover/skills (Apache-2.0) — lean-proof and others
- cameronfreer/lean4-skills (MIT) — lean4 workflow
- VeryMath/AI4Math-Lean-Agents (MIT)
- oOo0oOo/lean-lsp-mcp (MIT)
- kim-em/mathlib-minimizer and kim-em/lean-minimizer — named in `modules/lean/references/proving.md` as tools to run; nothing from them is included
- project-numina/numina-lean-agent (no licence file: not redistributed) — the ideas "check that the proof matches the formal statement" and "try to falsify first"
- Axiomatic-AI/ax-prover-base (AGPL-3.0: used only as a separate program, no code copied) — the division of roles into proposer / compiler / reviewer / notebook
- qed-lean/qed (MIT)
- chaobo8484/MathX-math-model-skills (MIT) — discipline for counterexample search and graded numerical verification
- Wholiver/Math.Skill (MIT) — checking methods A–K
- yushui2022/MathModel-Skill (MIT), zhnnky329/MathModeling-skills (MIT), XiaoMaColtAI/math-modeling-skill (no licence file: credited only; not redistributed and no longer installed)
- Directories and tools: affaan-m/ECC (MIT), vercel-labs/skills (MIT), sickn33/agentic-awesome-skills (MIT), itgoyo/awesome-claude-code-skills (no licence file)
- Literature for the example project (bibliographic data checked against Crossref): Strassen V (1969) Gaussian elimination is not optimal. Numer Math 13:354–356. doi:10.1007/BF02165411; Winograd S (1971) On multiplication of 2×2 matrices. Linear Algebra Appl 4:381–388. doi:10.1016/0024-3795(71)90009-7; Hopcroft JE, Kerr LR (1971) On minimizing the number of multiplications necessary for matrix multiplication. SIAM J Appl Math 20:30–36. doi:10.1137/0120004

## Long-term memory (research-os/kb.py)

`kb.py` is our own implementation and uses only the Python standard library (SQLite FTS5 trigram full-text index). The following tools were checked and are listed as optional complements; this repository contains none of their code:
the memory server of modelcontextprotocol/servers (MIT, migrating to Apache-2.0), thedotmack/claude-mem (Apache-2.0),
doobidoo/mcp-memory-service (Apache-2.0), basicmachines-co/basic-memory (AGPL-3.0, used only as a separate program),
mem0ai/mem0, getzep/graphiti, letta-ai/letta, topoteretes/cognee (all Apache-2.0).

Literature for the seed theorems (bibliographic data checked against Crossref; statements are paraphrased, read the originals before use):
Laderman JD (1976) A noncommutative algorithm for multiplying 3×3 matrices using 23 multiplications. Bull AMS. doi:10.1090/S0002-9904-1976-13988-2;
Bläser M (2003) On the complexity of the multiplication of matrices of small formats. J Complexity. doi:10.1016/S0885-064X(02)00007-9;
Stromquist W (1989) Inscribed squares and square-like quadrilaterals in closed curves. Mathematika. doi:10.1112/S0025579300013061.

## Optimistic explorer and pessimistic red team (research-os/bets.py, redteam module)

Our own design. Two ideas from the literature shaped it (bibliographic data checked against Crossref):
Kahneman D, Lovallo D (1993) Timid choices and bold forecasts: a cognitive perspective on risk taking. Management Science 39(1):17–31. doi:10.1287/mnsc.39.1.17 (bold forecasts and timid choices as a pair of errors; the outside view);
Klein G (2008) Performing a project premortem. IEEE Engineering Management Review. doi:10.1109/emr.2008.4534313, reprinted from Harvard Business Review (2007) (imagine the project has failed and explain why).

## Goal contract (research-os/goal.py, stop_gate.py)

Our own design, written after a user's trial runs in which models stopped after a sub-step and waited for
instructions. The Stop hook uses Claude Code's documented hook interface (a Stop hook may return a decision
to block, with a reason shown to the agent).

## Top-venue house styles (venue module)

The structure of these papers was recorded from their arXiv versions and described in our own words; no
text or figure is reproduced. Huang H (2019) Induced subgraphs of hypercubes and a proof of the Sensitivity
Conjecture. Ann Math 190(3). doi:10.4007/annals.2019.190.3.6, arXiv:1907.00847; Maynard J (2015) Small gaps
between primes. Ann Math 181(1). doi:10.4007/annals.2015.181.1.7, arXiv:1311.4600; Viazovska MS (2017) The
sphere packing problem in dimension 8. Ann Math 185(3). doi:10.4007/annals.2017.185.3.7, arXiv:1603.04246;
Greene JE, Lobb A (2021) The rectangular peg problem. Ann Math 194(2). doi:10.4007/annals.2021.194.2.4,
arXiv:2005.09193; Park J, Pham HT (2024) A proof of the Kahn-Kalai conjecture. J AMS. doi:10.1090/jams/1028,
arXiv:2203.17207; Campos M, Griffiths S, Morris R, Sahasrabudhe J, An exponential improvement for diagonal
Ramsey. Ann Math 203(3) (2026), arXiv:2303.09521; Kelley Z, Meka R, Strong bounds for 3-progressions. FOCS
2023, arXiv:2302.05537; Babai L, Graph isomorphism in quasipolynomial time. STOC 2016, arXiv:1512.03547;
Chen L, Kyng R, Liu YP, Peng R, Probst Gutenberg M, Sachdeva S, Maximum flow and minimum-cost flow in
almost-linear time. FOCS 2022, arXiv:2203.00671; Duan R, Wu H, Zhou R, Faster matrix multiplication via
asymmetric hashing. FOCS 2023, arXiv:2210.10173; Jacot A, Gabriel F, Hongler C, Neural tangent kernel.
NeurIPS 2018, arXiv:1806.07572; Ho J, Jain A, Abbeel P, Denoising diffusion probabilistic models. NeurIPS
2020, arXiv:2006.11239; Vaswani A et al., Attention is all you need. NeurIPS 2017, arXiv:1706.03762.

Venue rules summarised from: STOC 2026 call for papers (https://acm-stoc.org/stoc2026/stoc2026-cfp.html),
NeurIPS 2025 call for papers (https://neurips.cc/Conferences/2025/CallForPapers), Annals of Mathematics
submission guidelines (https://annals.math.princeton.edu/submission-guidelines), all read 2026-12-19.

Specimen literature (checked against Crossref): Erdős P, Ko C, Rado R (1961) Intersection theorems for
systems of finite sets. Quart J Math 12:313–320. doi:10.1093/qmath/12.1.313; Hilton AJW, Milner EC (1967)
Some intersection theorems for systems of finite sets. Quart J Math 18:369–384. doi:10.1093/qmath/18.1.369;
Katona GOH (1972) A simple proof of the Erdős–Chao Ko–Rado theorem. J Combin Theory Ser B 13:183–184.
doi:10.1016/0095-8956(72)90054-8.


## Codex support, questions back to the human, comparison table, talks, paper watch (2026-12-23)

Ideas taken from open-source skill collections, described in our own words; no text or code was copied.

- Cross-model review (one model family does the work, another reviews it) and Beamer talks generated from a
  paper: ARIS, Auto-claude-code-research-in-sleep by wanshuiyin (MIT),
  https://github.com/wanshuiyin/Auto-claude-code-research-in-sleep. Its Codex bridge also showed which
  `codex exec` options a non-interactive review needs.
- Questioning the author before fixing the research question: the Socratic mode of Academic Research Skills
  for Codex by Imbad0202 (CC BY-NC 4.0, so only the idea is used; nothing from it is in this repository),
  https://github.com/Imbad0202/academic-research-skills-codex.
- A daily or weekly digest of new papers from arXiv, Crossref and OpenAlex by keyword: daily-literature-digest-skill
  and research-radar-paper-vault by xuezheng627 (MIT), https://github.com/xuezheng627/daily-literature-digest-skill.
- Codex file locations, hook events, hook input and output, subagent files and `codex exec` behaviour: OpenAI's
  Codex documentation (skills, hooks, subagents, non-interactive mode), read 2026-12-23.

## Other agent tools (2026-12-24)

Where each tool reads skills, rules, hooks and subagents, its hook input and output, and its limits, from the
tools' own documentation, read 2026-12-23: Agent Skills (agentskills.io); Gemini CLI (geminicli.com: hooks,
hooks reference, skills; Google Developers Blog on subagents); Cursor (hooks and skills pages); GitHub Copilot CLI
(docs.github.com: CLI hooks reference, adding skills); OpenCode (opencode.ai: skills, rules, agents; plugin page);
Cline (docs.cline.bot: skills; hooks as documented for the extension). No text or code was copied.

## Referee panel (referee-panel/, 2026-12-26)
Ideas only; no text or code copied.
- Imbad0202/academic-research-skills, `academic-paper-reviewer` (CC BY-NC 4.0): reviewer seats that commit their reports without seeing each other; every critical point from the devil's advocate adjudicated in the open
- scdenney/open-science-skills, `journal-review` (CC BY-NC 4.0): a ledger of load-bearing claims before any finder runs; a separate pass that filters the finders' own errors
- pedrohcgs/claude-code-my-workflow, `review-paper` (no licence stated): each major concern labelled fatal, addressable or taste; a finding must name a concrete failing case
- OpenAIReview (Chicago Human+AI Lab), blog post: reading the paper in order with a running summary of definitions and claims raised recall over a one-shot read; the chair's notation table follows this idea
- NeurIPS 2025 Reviewer Guidelines: separate scores for quality, clarity, significance and originality, a confidence scale, and "fixating on minor issues" listed as a mark of a bad review
- E. Rowland, How to referee a math paper: test the theorem statements on your own examples before reading the proofs (the statement seat)
- AMS, Guidelines for the submission, refereeing and publication of computer-assisted proofs: every calculation examinable by independent researchers (the computation seat)
- Venue profiles (`referee-panel/references/venues.md`, read 2026-12): NeurIPS 2025 Reviewer Guidelines; ICML 2025 Reviewer Instructions; ICLR 2025 Reviewer Guide and the score ranges of its public reviews; STOC 2025 and FOCS 2025 Calls for Papers; Journal de l'École polytechnique (Mathématiques), Instructions for referees; PRL criteria as summarised in UIUC PHYS 596, "How to write a referee report" (2024), since the APS referee pages turned automated readers away. Scales and criteria are restated in our own words
- Materials and reproduction (the artifact seat, `artifact_check.py`, `research-os/modules/paper/references/artifacts.md`, read 2026-12): POPL 2025 Artifact Evaluation call (README with the paper's claims and where each is checked, a half-hour setup and sanity run, a claim-to-code map for mechanized proofs, soundness commands, no sorry in reusable proofs, archived copy); ACM Artifact Review and Badging terminology (Results Reproduced / Replicated); leanblueprint by P. Massot (Apache-2.0; `\lean{}`, `\leanok`, `\uses{}`, `checkdecls`); the Lean reference manual on lake-manifest.json and lean-toolchain; Zenodo's guide to archiving a GitHub release with a DOI; NeurIPS 2025 Call for Papers (code and data in the supplementary material). Ideas only
- Hidden instructions to AI reviewers as a known way to game AI review: work on manipulating LLM reviewers (for example arXiv:2606.13044); the patterns in `rp.py` are our own
- Worked examples: A. B. Kempe, Amer. J. Math. 2 (1879) 193–200, doi:10.2307/2369235, and P. J. Heawood, Quart. J. Pure Appl. Math. 24 (1890) 332–338 (the four and five colour examples); D. Borwein and J. M. Borwein, Ramanujan J. 5 (2001) 73–89, doi:10.1023/A:1011497229317 (the sinc example)
