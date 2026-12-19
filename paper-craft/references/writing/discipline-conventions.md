# Writing conventions by discipline

## Physics
- Give the physical picture first, then the equations. Define every symbol in an equation immediately after it ("where … is …").
- Units and numbers: SI; a space between number and unit (5 K); quantities in italics, units upright ($T = 5\,\mathrm{K}$); `siunitx` is recommended.
- Experiment versus theory: theory curves as solid lines, experimental data as symbols; state the fitted parameters and the degrees of freedom.
- Write uncertainties as 1.234(5) or 1.234 ± 0.005, and state whether they are statistical or systematic.

## Chemistry
- Number compounds with bold Arabic numerals (**1**, **2a**) and give the structural formula at first appearance.
- In the experimental section (or SI), give complete characterization for every new compound: ¹H / ¹³C NMR (chemical shift, multiplicity, coupling constants, integration), HRMS, melting point, IR etc., formatted as the journal requires.
- Report isolated yields; report stereoselectivity as ee / dr together with the method used to determine it.
- Safety: hazardous reagents and procedures MUST be noted in the text (required by ACS).
- Computational chemistry: functional, basis set, dispersion correction, solvent model, software and version.

## Biology
- Genes in italics (mouse *Trp53*, human *TP53*), proteins upright (p53); species names in italics.
- State the number of biological and technical replicates, the statistical test and the multiple-comparison correction.
- Resource reporting: antibodies (catalog number, RRID), cell lines (source, authentication, mycoplasma testing), animals (strain, sex, age, ethics approval number).
- Images: state acquisition parameters and disclose all processing in the caption or Methods.
- Follow the field's reporting guidelines (e.g. ARRIVE for animal experiments, MIQE for quantitative PCR) and complete the journal's reporting checklist (Nature Reporting Summary, Cell STAR Methods).

## Mathematics
See `math-writing.md` for notation, theorem environments and proof writing, `layout.md` for the result-block page layout, and `exposition.md` for stating where each idea came from.

## Example: the same kind of sentence in four disciplines

| Discipline | Typical sentence | Conventions |
|---|---|---|
| Physics (PRL) | "The critical temperature reaches $T_c = 1.2$ K at half filling [Fig. 2(a)]." | Panels written as Fig. 2(a); citations in square brackets; symbols italic, units upright |
| Chemistry (JACS) | "Aryl chloride **1a** coupled with morpholine (**2a**) in 94% yield (Table 1, entry 3)." | Bold compound numbers; yield and entry number; reaction conditions written over the arrow (see `../../../paper-latex/gallery/ex05_chemistry.png`) |
| Biology (Cell) | "Loss of *x-1* shortened median lifespan by 32% (Figure 3A; n = 120 worms per group, log-rank test, p < 0.0001)." | Gene names italic, proteins upright; written as Figure 3A; statistics given in full |
| Mathematics | "By Lemma 3.2, the flattening $T_A$ has rank $n^2$, so Theorem 1.1 follows from Proposition 4.1." | Theorems cited by number; never "we can easily see" |
