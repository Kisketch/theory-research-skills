# Image integrity and statistical presentation

## Image-processing red lines (common ground of Nature, Cell Press, JCB and other journal policies)
- MUST NOT enhance, obscure, move, remove or add any specific feature within an image.
- Brightness, contrast and color balance may only be adjusted **linearly and to the whole image**, and MUST NOT obscure any information in the original (including the background). Nonlinear adjustments (e.g. gamma) MUST be stated in the caption.
- When splicing different gels, or non-adjacent lanes of the same gel: separate them with a thin line or a gap and state it in the caption. MUST NOT assemble two gels so that they look like one.
- A loading control validates only the gel it was run on. The same control band MUST NOT appear in several panels (if unavoidable, say so).
- MUST NOT leave placeholder images in a submission (Cell editors identify this as a common cause of corrections).
- Keep the original unprocessed images and full gels; journals may request them (the Nature journals require uncropped original gels/blots).
- Micrographs: a scale bar is mandatory; state any pseudocolor; for multichannel images also show each channel separately.

## Statistical presentation
- For small samples (e.g. N < 10) plot every data point.
- State whether error bars are SD / SEM / CI; 95% CI is recommended.
- Apply statistics only to independent replicates, never to technical replicates within one experiment.
- State the test used, one- or two-sided, the multiple-comparison correction and exact P values.
- Linear axes start at 0 (log axes excepted).
- MUST NOT replace the data themselves with a "bar chart of means + asterisks".

## Sources
- Rossner M, Yamada KM. What's in a picture? The temptation of image manipulation. *J Cell Biol* 166(1): 11–15 (2004). doi:10.1083/jcb.200406019
- Nature image integrity: https://www.nature.com/authors/policies/image.html
- Cell Press Crosstalk, common pitfalls in figure preparation: https://crosstalk.cell.com/blog/common-pitfalls-in-figure-preparation
- Statistics requirements in the author guidelines of Cell Insight (a Cell Press journal): https://legacyfileshare.elsevier.com/promis_misc/cellin-gfa.pdf

## Examples

(picture in the repository, not installed: `extras/paper/gallery/images/g03_show_the_data.png`)

*The four groups have exactly the same mean and SEM; only plotting every point reveals that their distributions differ (`extras/paper/gallery/scripts/g03_show_the_data.py`).*

(picture in the repository, not installed: `extras/data/gallery/ex02_fit_bootstrap.png`)

*Each replicate is fitted separately and every replicate's result is plotted; then the bootstrap 95% confidence interval of the difference is given, with "+0.49 [0.43, 0.55] min⁻¹" written directly on the figure. The data are synthetic; the code is in `<this skill>/modules/data/examples/ex02_fit_bootstrap.py` and the statistics functions in `<this skill>/modules/data/scripts/analysis.py`.*

Statistical information the caption MUST contain (template):

> Open circles, individual replicates (n = 6 per condition); filled circle and bar, mean with 95% bootstrap CI (10,000 resamples). Difference between drug B and control: +0.49 min⁻¹ [0.43, 0.55].

Checklist for a caption with statistics: (1) what each symbol is; (2) n and what n counts; (3) what the bar or band is (SD / SEM / CI, with level); (4) the resampling or test method; (5) the effect size with its interval.
