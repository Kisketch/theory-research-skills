# See first, derive second: one model, two ways of writing it

The same mathematics (in the SIR epidemic model the infected share peaks when $S/N = 1/R_0$, and
vaccinating a share $p_c = 1 - 1/R_0$ prevents growth), written twice. Eleven quantities are involved:
contact rate, transmission chance, infectious period, the two rates built from them, $R_0$, the population,
the mixing assumption, $R_e(t)$ and the two results.

- `before.tex` is how an unguided model tends to write it. Every formula is right, but the reader is told,
  never shown: the eleven quantities appear in passing in one sentence, the peak result arrives with no hint
  of where it came from, the lemmas are stacked, and there is no figure at all.
- `after.tex` follows `research-os/modules/paper/references/figures/symbol-maps.md`. The introduction asks the question, says why the
  obvious route (solve for $I(t)$) fails, and points to the clue: plotted against $S/N$ instead of time,
  the simulated curves all peak at $1/R_0$ (Figure 2b, simulated and labelled so). A roadmap (Figure 1)
  shows the four parts with the symbol each hands to the next on its arrow, and the text reads the arrows.
  Before any derivation, a symbol map (Figure 3) shows every quantity as a box (what it is, whether it is
  measured, fitted, assumed or derived, where its value comes from) with arrows from each to what is built
  from it; the notation table is generated from the same spec. Section 4 then builds the map from left to
  right, one subsection per box, and Section 5 hands the method over: it transfers to the SEIR model
  (latent plus infectious cases peak at the same level, checked numerically) and stops at uneven mixing.

All figures use one palette with one meaning (navy derived, red result), one font and at least 8 pt text.

| File | What it is |
|---|---|
| `spec.toml` | the eleven quantities, for `symbol_map.py draw`, `table` and `check` |
| `roadmap.toml` | the four parts and the symbols on the arrows, for `symbol_map.py roadmap` |
| `make_figures.py` | draws the three figures and checks every fact the text reads off them (peak at $1/R_0$ for each run, final size, no growth below the threshold, the SEIR peak) |
| `build.py` | figures, notation table, both PDFs, page images, then the checks |

![before](../../gallery/images/symbol-map-before.png)

![after](../../gallery/images/symbol-map-after.png)

## What the checkers report

| Check | before | after |
|---|---|---|
| `intro_audit.py` findings (all codes) | 23 | 0 |
| quantities with no map (I18) | 11, no map | Figure 3 and Table 1 |
| a result that starts from something seen (I19) | none | Proposition 4.1, after Figure 2 |
| overview figure for six sections (I20) | no | Figure 1, arrows labelled |
| `symbol_map.py check` flags (M1-M3) | 8 | 0 |
| `pdf_audit.py` A13-A16 on the PDFs | 4 | 0 |
| `figure_text_check.py` (T1-T3, `fig-*.labels.json`) | 6 | 0 |

Both versions list the three classical references as not verified (A1): they have no DOI to look up.
`symbol_map.py check` notes on both that $S$, $I$ and $R$ are not in the map (M4); they are the state of
the model, named in the text where the equations are written.

`figure_text_check.py` reports five values on Figure 2 of the before-version (the two $R_0$ values and the
three final sizes) that its text never states, and one near-spelling ('infections' on Figure 3 beside
'infectious' in the text; both are words, so this one is a false alarm to read and keep).
