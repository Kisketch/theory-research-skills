# Designing the whole paper

`figures/aesthetic-principles.md` makes each figure good. This page makes the paper look like **one
object**: the same typeface in the text and in every figure, a few fixed figure widths, colours that mean
the same thing on every page, headings that stay shallow, and a page rhythm in which the reader never meets
a long grey stretch. A referee forms an opinion of a paper in the first minute, from its first page and its
figures, before reading a proof; a coherent design says that the author took care.

Every rule here is written down once, in a **design brief** (`templates/design.toml`), before the first
figure is drawn. `scripts/design_audit.py` checks the paper, its source and its figures against the brief:

```bash
python <this skill>/modules/paper/scripts/design_audit.py --brief design.toml \
    --paper paper.pdf --tex paper.tex --figures figures/*.pdf
```

A finished paper reports `design_audit: clean`. The rule ids (D1–D11) below are the ids it prints.

## 1. Write the brief first

Copy `templates/design.toml` next to the manuscript and fill it in at step 4e of `GUIDE.md`, before
drawing. Deciding afterwards means redrawing figures. The brief records:

- the body font family and size of the document class;
- the figure widths allowed;
- the palette, and for each colour the **one** thing it means;
- the notation: one symbol per object;
- the structural limits: heading depth, page of the main result, longest stretch of plain prose.

The defaults in the template suit a mathematics paper in `amsart` (10 pt Computer Modern, text width
about 125 mm). For another class, measure `\the\textwidth` and the body size and change the numbers.

## 2. One typeface (D2, D3, D6)

**The text in a figure is set in the paper's typeface.** A figure in Helvetica inside a Computer Modern
paper looks pasted in, and a reader sees two voices. With `figstyle.use_journal("math")` matplotlib uses
Computer Modern for text and mathematics; TikZ figures inherit the document font automatically.

- **D2** checks that the main font family of every figure equals the paper's body family, that no figure
  mixes families, and that all figures agree with each other.
- **D3** checks sizes as printed: at most three sizes in a figure (labels and ticks, annotations, panel
  letters), none below 7 pt and none above the body size. Sub- and superscripts are not counted as sizes of
  their own. Text larger than the body text is a headline, and headlines belong in the caption.
- **D6** checks that every font in the compiled PDF is embedded and scalable. A Type 3 font is a bitmap
  font: it prints blurred and many journals reject it. The usual cause is a matplotlib figure saved without
  `pdf.fonttype 42` (`figstyle` sets it).

Wong (2011) gives the typographic reasons: one or two typefaces, few sizes, and size differences large
enough to read as intended.

## 3. A few fixed widths (D1, D1b)

Use **two or three figure widths in the whole paper**, for example 100 mm (single) and 125 mm (full text
width) in `amsart`. Equal widths make the pages line up, and figures of the same width can share font
sizes and line widths exactly.

- **D1** checks the width of each figure PDF against `[figures].widths_mm`.
- **D1b** flags `\includegraphics[width=...]`, `scale=` or `height=`. Rescaling in LaTeX changes every font
  size and line width in the figure, so the careful sizes of section 2 are lost. Draw the figure at its
  printed width (`figstyle.new_figure("single")`) and include it as it is.

## 4. Colours with meanings (D4)

Choose at most four colours for the paper and write down what each one means. Use grey for everything
that is context. Then keep the meaning on every page: if red is "the extremal graph" in Figure 1, it is
the extremal graph in Figure 2 and in every TikZ picture, and it is never used for anything else.

This is the Gestalt principle of **similarity** (Wong 2010a): the eye groups objects of the same colour, so
a colour that changes meaning between figures creates false groups. When a figure needs to separate two
sets of the same kind, change the marker (filled and open circles) or the line style, not the colour.
The after-version of the sample (`extras/paper/examples/before-after/`) does this for the neighbourhoods $N(x)$ and
$N(y)$.

- **D4** reads every stroke, fill and text colour of every figure and reports the non-grey ones that are not
  in `[palette].colors`. Colour maps and photographs report many colours; for a figure that needs a colour
  map, list it in the brief and use a perceptually uniform one (`color.md`).

## 5. Notation (documentation, checked by reading)

List every symbol in the brief's `[notation]` table with the object it names. Rules:

- One symbol per object and one object per symbol in the whole paper, including figures and captions.
- A symbol in a figure is exactly the symbol in the text: $e(G)$ in the text is $e(G)$ on the axis, not
  "edges" or "E".
- Define each symbol in a sentence before or at its first use, never only in a list.

`design_audit.py` does not parse mathematics; the check is a reading of the figures and the first page of
each section against the table.

## 6. Structure (D8, D9)

- **D8: the main result early.** A mathematics paper states its main theorem on page 1 or 2 (a short note:
  page 1), in a numbered theorem environment, before the background. The reader decides from it whether
  to read on. The audit finds the first line of the PDF that starts with "Theorem".
- **D9: shallow headings.** Two levels (section, subsection) are enough for most papers; three for a long
  survey. Deeper structure goes into run-in headings (`\paragraph`) or named proof steps. A section with
  exactly one subsection is a structural slip: either the section has two parts or none.

## 7. Page rhythm (D7, D10)

A reader moves through a page by its **anchors**: displayed formulas, theorem statements, figures, tables
and headings. Prose between anchors is grey; a long grey stretch is where readers skim and miss things.

- **D7** reports any run of more than `max_words_between_anchors` words (default 700, about one page of
  `amsart`) with no anchor. Fix it with a displayed formula for the key identity, a lemma for the key
  step, or a figure; or cut the stretch.
- **D10** reports a figure that lands more than one page after its first mention, a figure before its first
  mention by more than a page, a figure never mentioned, and figures not numbered in the order of first
  mention. Place floats with `[tbp]`, put the `figure` environment right after the paragraph that first
  cites it, and mention every figure in the text.

The Gestalt principle of **proximity** (Wong 2010a) is why D10 matters: a figure far from its sentence is
read as a separate thing, and the reader has to hold the sentence in memory while turning pages.

## 7b. Emphasis in the body: black on white, a few marks at most (D11)

Colour in top journals lives in the figures; the body is black text on white. Paragraphs on coloured
backgrounds, a "Key insight" box after each section or coloured sentences read like slides written by a
model, and when everything is marked nothing is.

- **Default**: no boxes, background colour, coloured or enlarged text in the body. Emphasis comes from
  the sentence (the new point at the end, `../writing/style.md` rule 2), a displayed statement, italics
  for a defined term, and position (first sentence of a paragraph, end of the introduction).
- **Exception**: the one or two statements a reader must not miss (the main theorem, the claim the paper
  stands on) may get a light box if the journal allows it: at most `max_boxes` (default 3) in the paper,
  each one statement of at most `max_box_words` words (default 80), never several paragraphs.
- **Look**: a thin grey frame or a fill of at most 5 % black, no coloured title bar, body font and size;
  colour only as the paper's single accent from the brief, never a new one. No coloured text; larger
  type only in headings. If the class or style guide forbids boxes, use the theorem environment.

D11 checks the source (tcolorbox, mdframed, framed, shaded, boxes defined with `\newtcolorbox`,
`\colorbox`, `\fcolorbox`, `\hl`, `\pagecolor`, `\textcolor` and `\color` on running text; figures,
tables and TikZ are left to D4) and the PDF (tinted boxes behind body text, coloured runs of four words
or more) against `[emphasis]`; `pdf_audit.py` A18 runs the PDF test on any paper. The coloured `panel`
boxes in the latex examples ex01 and ex06 frame a Before/After comparison for this guide only.
Sample: `extras/paper/examples/emphasis/`.

## 8. Inside one figure (summary)

The per-figure rules are in `figures/aesthetic-principles.md`; `figstyle.critique(fig)` checks them while
the figure is made (rules F1–F10, printed by `figstyle.save`). In short: no overlapping text, at most three
font sizes and three line widths, direct labels instead of a small legend, no rainbow colour maps, at most
four accent colours, no full box frame on a data plot, at most seven ticks per axis, every axis with a scale
has a label, and no titles inside panels (the caption carries the message).

## 9. The rules at a glance

| Id | Checks | Default limit |
|---|---|---|
| D1 | figure width | one of `widths_mm` ± 1.5 mm |
| D1b | `\includegraphics` without rescaling | no `width=`, `scale=`, `height=` |
| D2 | figure font = body font, one family per figure | exact family match |
| D3 | text sizes in a figure | ≤ 3 sizes, 7 pt ≤ size ≤ body size |
| D4 | colours in figures | non-grey colours only from the palette |
| D5 | embedded bitmaps | ≥ 300 dpi as printed |
| D6 | fonts in the paper PDF | all embedded, no Type 3 |
| D7 | prose between anchors | ≤ 700 words |
| D8 | page of the first theorem | ≤ 2 (short note: 1) |
| D9 | heading depth | ≤ 2; no lone subsection |
| D10 | figure placement and order | ≤ 1 page after first mention; numbered in order of mention |
| D11 | boxes, shading and coloured text in the body | ≤ 3 boxes, each ≤ 80 words; no coloured text |

The limits are this skill's editorial choices, drawn from the sources below and from papers in the
journals listed in `journals/`; they are not journal requirements. A justified exception is written as a
comment in the brief.

## Sources

- B. Wong, "Gestalt principles (Part 1)", Nature Methods 7 (2010), 863, doi:10.1038/nmeth1110-863 (cited
  as Wong 2010a); "Gestalt principles (Part 2)", Nature Methods 7 (2010), 941, doi:10.1038/nmeth1210-941.
- B. Wong, "Points of view: Typography", Nature Methods 8 (2011), 277, doi:10.1038/nmeth0411-277.
- N. P. Rougier, M. Droettboom and P. E. Bourne, "Ten simple rules for better figures", PLoS Computational
  Biology 10 (2014), e1003833.
- N. J. Higham, *Handbook of Writing for the Mathematical Sciences*, 3rd ed., SIAM, 2020,
  doi:10.1137/1.9781611976106.
