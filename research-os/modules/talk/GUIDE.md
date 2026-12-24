<!-- research-os module `talk`. Paths below are relative to this module's folder. -->
# Talks: from the paper (or the log) to Beamer slides and a script

Two kinds of talk come up: a **result talk** (a seminar or conference talk about a finished paper) and a
**progress talk** (a group meeting: what was tried, what failed and why, what comes next). Both are built
as Beamer slides with the talk's spoken script in `\note{...}` on every frame, from `templates/talk.tex`.

Beamer is the default because the paper's macros, theorem environments and TikZ figures carry over
unchanged and the PDF shows the same everywhere. HTML slides are possible (a browser deck with KaTeX or
MathJax) when the human asks for animations or interactive figures; the rules below still apply, and the
formulas must be checked in the browser, since an HTML deck without a maths renderer shows raw TeX.

## 1. Settle first (ask the human what is missing)

1. Audience (specialists in the area, mathematicians in general, a mixed group) and length in minutes.
2. The one message: the sentence a listener should be able to repeat afterwards.
3. For a result talk, the paper and the figures in it; for a progress talk, the rounds to cover.

## 2. Result talk: what goes on the slides

- **The main theorem early.** State it within the first quarter of the frames, in its simplest true form;
  the full statement can come later. `talk_audit.py` checks T5.
- **Example before generality.** Show the smallest case first (a picture, a 2 by 2 instance, the first values
  of a sequence), then the general statement.
- **One idea per frame.** At most about 60 words of text and 6 items on a frame (T2); a formula a listener must
  remember gets its own line, and a symbol used again two frames later is reminded on the slide.
- **Start from a figure.** Reuse the paper's figures and symbol map (`../paper/references/figures/`); a
  result shown first as a picture, then derived, is easier to follow aloud than on paper.
- **Proofs as sketches.** The key move, why it works and where the obvious approach fails (the method
  section of `../paper/references/writing/line-of-thought.md`). A full proof stays in the paper: a proof
  environment longer than 8 lines on a slide is flagged (T6).
- **Limits and open questions** close the main part: what the method cannot do, and what is still open.
- **Backup frames** after `\appendix` for expected questions; they do not count towards the time.
- Every theorem, lemma or definition on a slide names its source in the paper with `% paper: <label>`
  on the line after `\begin{theorem}`; T4 checks that the label exists in the paper, so the slides never state
  something the paper does not.

## 3. Progress talk (group meeting)

Build it from the record, not from memory: `STATE.md`, the round summaries (`rlog.py` renders them), the
bets and the ledger. Frames: the goal and where the work stands; what was tried since the last meeting, each
attempt with its result and, for failures, the cause and the lesson; what changed in the plan and why; the
decisions the human or the group should make. Failed attempts are part of the talk, said plainly: they are
what the group can help with.

## 4. The script

Every frame has `\note{...}` with what is said on it: about 130 words a minute. `talk_audit.py --minutes N`
adds up the notes and the frames (T1, T3). Compile with notes on the second screen for rehearsal
(`\setbeameroption{show notes on second screen}`) and without notes for the shared PDF.

## 5. Checks

```bash
python <this module>/scripts/talk_audit.py talk/talk.tex --minutes 25 --paper paper/main.tex [--bib paper/refs.bib]
```

| Id | Checks |
|---|---|
| T1 | Number of frames before `\appendix` fits the length: about one to two minutes a frame |
| T2 | No frame with more than about 60 words of text or more than 6 items |
| T3 | Every frame has a spoken note, and the notes add up to the length (at 130 words a minute, within 30%) |
| T4 | Every `% paper: <label>` exists as a `\label{...}` in the paper; theorem-like environments without one are listed |
| T5 | The first theorem comes within the first quarter of the frames, or by frame 4 in a short talk |
| T6 | No proof on a slide longer than 8 lines |
| T7 | Every command used on the slides is defined there or by Beamer and its packages, if the paper defines it (copy the paper's macros) |
| T8 | Every `\cite` key is in the bibliography, if `--bib` is given |

Then compile it, look at every frame at the size of a projector (text must be readable from the back of the
room: no font below the template's default) and, for a result talk, give the PDF and the script to a red-team
subagent with the question "what would a listener not follow, and where?".
