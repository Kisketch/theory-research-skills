---
name: paper-data
description: >-
  Fetch, tidy and analyse research data in Python and turn it into paper figures: download from public
  datasets and APIs such as arXiv, Crossref, OpenAlex, PubMed/NCBI, UniProt, RCSB PDB, PubChem,
  Materials Project, OEIS and LMFDB (with caching, retries and provenance records), reshape into tidy
  tables, fit curves, compute bootstrap confidence intervals and effect sizes, then hand off to
  paper-craft's figstyle for plotting. Use when the user needs data from a public database or API for
  a paper, wants a reproducible analysis pipeline, curve fitting with uncertainty, confidence
  intervals, or a data-availability statement.
license: Apache-2.0 (see LICENSE)
---

# Paper Data: data acquisition, analysis and reproducibility

The pipeline is fixed: **fetch → store the raw data → tidy table → analyse (with uncertainty) → plot →
record provenance**. Every step has a runnable template. Do not skip a step: a figure whose numbers cannot
be traced back to a stored raw response and a recorded query is not reproducible.

## 1. Environment

```bash
pip install numpy scipy pandas matplotlib requests
```

`scripts/fetch.py` depends only on `requests`; `scripts/analysis.py` depends on numpy, scipy and pandas.

## 2. Fetching: `scripts/fetch.py`

```python
import sys; sys.path.insert(0, "<skill_dir>/scripts")
from fetch import arxiv_search, crossref_works, openalex_works, ncbi_esearch, \
    uniprot_search, rcsb_entry, pubchem_property, oeis_sequence, get_json, PROV

papers = arxiv_search("cat:math.AG AND abs:\"tensor rank\"", max_results=50)
trend  = openalex_works("matrix multiplication tensor rank", group_by="publication_year")
catalan = oeis_sequence("A000108")
PROV.write("data/provenance.json")        # URL, parameters, time and SHA-256 of every request
```

- **Caching**: every response is stored in `.cache/` (or the directory in the environment variable
  `PAPER_DATA_CACHE`). Rerunning the analysis does not download again, so results are reproducible.
- **Politeness**: per-host rate limiting, automatic back-off and retry on 429/5xx, a generic User-Agent.
  Where Crossref, NCBI and others ask for a contact email, the user passes it themselves with
  `mailto=` / `email=` or sets `PAPER_DATA_CONTACT`. The script MUST NOT add any personal information on its own,
  and you MUST NOT fill in the user's email unless they supply it.
- The list of data sources (by discipline) and notes on each API: `references/data-sources.md`.

## 3. Analysis: `scripts/analysis.py`

| Function | Purpose |
|---|---|
| `summarize(x)` | n, mean, SD, SEM, median, IQR: every number a caption or the Methods needs |
| `bootstrap_ci(x)` | Bootstrap 95% CI for any statistic |
| `bootstrap_diff(x, y)` | Effect size (difference) with its CI, instead of reporting only a P value |
| `fit_with_band(f, x, y, p0)` | `curve_fit` fit + parameter errors + 95% confidence band of the curve |
| `save_dataset(df, path, source)` | Save CSV + `.meta.json` (source, date, version, SHA-256, request log) |

Statistics and reporting rules: `references/analysis-recipes.md` (each rule has a code example).

## 4. Examples (copy, then change the data source)

| Example | Script | Output | Description |
|---|---|---|---|
| Sequence and asymptotic formula | `examples/ex01_sequence_asymptotics.py` | `gallery/ex01_sequence_asymptotics.png` | Exact values (dots) + leading term (grey) + correction term (accent colour), slope triangle for the error; `--oeis` fetches from OEIS |
| Fit + bootstrap + effect size | `examples/ex02_fit_bootstrap.py` | `gallery/ex02_fit_bootstrap.png` | Wide table → tidy → fit per replicate → one point per replicate + mean and CI → "difference [CI]" |
| Literature trend (OpenAlex) | `examples/ex03_literature_trend.py` | Generated when run | Bar chart of papers per year, peak in the accent colour |

`ex01` and `ex02` have been run locally and their figures checked (`ex02` uses **simulated data** with a
fixed random seed). `ex03` and the network part of `fetch.py` have **not been run online** (the build
environment could not reach these APIs); the parsing, caching and retry logic was tested with mocked responses.

## 5. Exploratory figures during research

Plot data while the research is still open, not only for the final paper: a sequence against its
conjectured asymptotic (`ex01`), a parameter sweep, the residuals of a fit. Such plots are how patterns
and counterexamples are spotted.

- Save each exploratory plot as a file and record it in the research log as an artifact of the attempt
  that produced it (see `../research-os`).
- Keep the script and the cached data that produced it, so the plot can be regenerated for the paper.
- How exploratory figures become explanatory figures in the paper:
  `../paper-craft/references/figures/explanatory-figures.md`.

## 6. What to write at submission

- **Data availability**: data sources (database name, version or access date, query string / list of IDs),
  and where your own data are deposited (a Zenodo/Figshare/OSF DOI).
- **Code availability**: repository and version of the analysis scripts (tag a release, archive it on Zenodo for a DOI).
- In each caption state what n means (biological or technical replicates), what the error bars are
  (SD / SEM / 95% CI), and which test was used.
- Template sentences: `references/analysis-recipes.md`, section 6.
