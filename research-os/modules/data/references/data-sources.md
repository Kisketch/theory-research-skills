# Data sources (by discipline)

Endpoints are taken from each provider's public documentation (2026). When a call fails, first check the
official documentation for changes. Terms of use differ: read the Terms of Use before any bulk download,
and cite the database's own paper in your paper.

## General / literature

| Source | Contents | Endpoint | `fetch.py` function | Notes |
|---|---|---|---|---|
| arXiv | Preprint metadata, abstracts | `https://export.arxiv.org/api/query` (Atom) | `arxiv_search` | At most 1 request every 3 seconds; for bulk full text use arXiv's S3/Kaggle datasets |
| Crossref | DOI metadata, citation counts, journals | `https://api.crossref.org/works` | `crossref_works` | Pass `mailto` to enter the polite pool; `filter=from-pub-date:2020,type:journal-article` |
| OpenAlex | Works, authors, institutions, citation network | `https://api.openalex.org/works` | `openalex_works` | `group_by=publication_year` returns yearly counts directly; free, open licence |
| Semantic Scholar | Papers, citations, authors | `https://api.semanticscholar.org/graph/v1/` | use `get_json` | Strict rate limit without a key; an API key can be requested |
| Zenodo / Figshare / Dryad / OSF | Raw data accompanying papers | Each has its own REST API | use `get_json` | Prefer the authors' archived raw data over data extracted from their figures |

## Mathematics

| Source | Contents | Endpoint / access | Notes |
|---|---|---|---|
| OEIS | Integer sequences | b-file: `https://oeis.org/A000108/b000108.txt`; search: `https://oeis.org/search?q=...&fmt=json` | `oeis_sequence("A000108")`; cite by A-number |
| LMFDB | L-functions, modular forms, elliptic curves, number fields | "Download" on each page, plus an API (`https://www.lmfdb.org/api/`) | Results carry LMFDB labels; quote the labels in the paper |
| House of Graphs | Interesting graphs (graph theory) | Download from the website in graph6 format | Read with `networkx.read_graph6` |
| Fast Matrix Multiplication Catalogue and similar | Matrix multiplication algorithms and known ranks | Download from the website/repository | Cite the bound from the original paper and check it |
| Your own computations | Searches, enumerations, certificates | Store in a machine-readable format (JSON/CSV) + the script that generated it | A computer-assisted proof MUST provide a verifiable certificate and the code |

## Physics

| Source | Contents | Access |
|---|---|---|
| NIST Atomic Spectra Database | Atomic energy levels and spectral lines | Query on the website, export CSV/TSV |
| NIST CODATA | Physical constants | `scipy.constants` has CODATA values built in (state the version) |
| CERN Open Data / HEPData | High-energy physics data and data behind paper figures | Every HEPData table has a YAML/CSV download and a DOI |
| NASA/IPAC (NED, IRSA), MAST, SIMBAD, Gaia Archive | Astronomy | Unified access via `astroquery` (`pip install astroquery`) |
| Materials Project | Computed materials properties, crystal structures | `mp-api` (free API key required) |

## Chemistry

| Source | Contents | Endpoint / access | Notes |
|---|---|---|---|
| PubChem | Compound properties, structures, 3D conformers | PUG-REST `https://pubchem.ncbi.nlm.nih.gov/rest/pug/...` | `pubchem_property("aspirin")`, `pubchem_sdf_3d(cid)`; at most 5 requests per second |
| ChEMBL | Bioactivity, targets | `https://www.ebi.ac.uk/chembl/api/data/` | Or `chembl_webresource_client` |
| COD (Crystallography Open Database) | Crystal structures (CIF) | Website and REST | Open licence; CSD/ICSD require a subscription |
| NIST Chemistry WebBook | Thermodynamics, spectra | Website | Cite the entry |
| Materials Project | See Physics | `mp-api` | |

## Biology

| Source | Contents | Endpoint | Notes |
|---|---|---|---|
| NCBI E-utilities | PubMed, Gene, Nucleotide, Protein, SRA and more | `https://eutils.ncbi.nlm.nih.gov/entrez/eutils/` | `ncbi_esearch("pubmed", term)`; 3 requests/s without a key, 10 with one; Biopython's `Entrez` also works |
| UniProt | Protein sequences and annotation | `https://rest.uniprot.org/uniprotkb/search` | `uniprot_search("gene:TP53 AND organism_id:9606 AND reviewed:true")` |
| RCSB PDB | Protein structures | Metadata `https://data.rcsb.org/rest/v1/core/entry/{id}`; coordinates `https://files.rcsb.org/download/{id}.cif` | `rcsb_entry`, `rcsb_file`; render structures with ChimeraX/PyMOL or the blender module |
| AlphaFold DB | Predicted structures | `https://alphafold.ebi.ac.uk/api/prediction/{UniProt}` | The caption MUST say the structure is predicted and give pLDDT |
| Ensembl | Genome annotation | `https://rest.ensembl.org/` | |
| GEO / ArrayExpress / SRA | Expression and sequencing data | NCBI / EBI endpoints | Cite by GEO accession (GSE…) |
| GBIF | Species occurrence | `https://api.gbif.org/v1/` | Cite the DOI of the download |

## Machine learning and general datasets

| Source | Access |
|---|---|
| UCI Machine Learning Repository | `pip install ucimlrepo` or download from the website |
| Hugging Face Datasets | `pip install datasets`; `load_dataset(name)` |
| Kaggle | `kaggle` CLI (requires an account token) |
| OpenML | `pip install openml` |

## General rules

1. Save raw responses unchanged (`.cache/` or `data/raw/`) and save processed tables separately. MUST NOT overwrite raw data.
2. Record the query, date and database version (`PROV.write`, `save_dataset`).
3. Databases change: the same query may return different results next year, so state the access date in the paper.
4. Do not digitize data from figures in other papers unless there is no other source; if you do, say so in the text.
