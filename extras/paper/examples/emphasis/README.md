# Emphasis: the same page, coloured and quiet

`loud.tex` and `quiet.tex` hold the same words (a short section proving Mantel's theorem).

- `loud.tex` is set the way an unguided model sometimes sets a page: the opening paragraph on a yellow
  background, "Key insight" and "Takeaway" boxes with dark title bars, two sentences of the proof in blue
  and red, the equality case on green.
- `quiet.tex` follows `research-os/modules/paper/references/design/paper-design.md` section 7b: black
  text on white, the key observation as an ordinary paragraph that says it is the key observation, and a
  thin grey frame around the theorem only.

![emphasis before and after](../../gallery/images/emphasis-before-after.png)

| Check | loud | quiet |
|---|---|---|
| `design_audit.py` D11, source: boxed passages (limit 3) | 4 | 1 |
| `design_audit.py` D11, source: words of coloured text (limit 0) | 12 | 0 |
| `design_audit.py` D11, PDF: tinted boxes behind text (the grey frame has no fill) | 4 | 0 |
| `design_audit.py` D11, PDF: words in coloured runs (formulas count by pieces) | 19 | 0 |
| `design_audit.py` total D11 findings | 4 | 0 |

`python build.py` rebuilds both PDFs and the picture and prints the counts.
