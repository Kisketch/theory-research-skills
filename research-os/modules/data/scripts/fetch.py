"""fetch.py: polite, cached, reproducible downloads from scientific data APIs.

    import sys; sys.path.insert(0, "<skill_dir>/scripts")
    from fetch import get_json, get_text, Provenance
    from fetch import arxiv_search, crossref_works, openalex_works, pubchem_property, \
        uniprot_search, rcsb_entry, oeis_sequence, ncbi_esearch

Design:
* Every response is cached on disk (``.cache/`` next to your script, or $PAPER_DATA_CACHE),
  keyed by URL + params, so a rerun of the analysis never re-downloads and is reproducible.
* Retries with exponential back-off on 429/5xx and network errors; honours Retry-After.
* A minimum delay between calls to the same host (be polite; several APIs ask for <= 3 req/s).
* A generic User-Agent. Some APIs (Crossref "polite pool", NCBI) ask for a contact email:
  pass it yourself via ``mailto=`` / ``email=`` or the env var PAPER_DATA_CONTACT. Nothing personal
  is ever added automatically.
* ``Provenance`` records URL, parameters, time and SHA-256 of every response: save it next to
  the data and cite the source and access date in the Methods / Data availability section.

Endpoints follow each provider's public documentation as of 2026; check the docs if a call fails.
Only ``requests`` is needed.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlparse

import requests

UA = "research-os-data/1.0 (research data client)"
CACHE = Path(os.environ.get("PAPER_DATA_CACHE", Path.cwd() / ".cache"))
MIN_INTERVAL = {"default": 0.34, "eutils.ncbi.nlm.nih.gov": 0.34, "pubchem.ncbi.nlm.nih.gov": 0.21,
                "export.arxiv.org": 3.0, "oeis.org": 1.0}
_last_call: dict[str, float] = {}


@dataclass
class Provenance:
    """Log of every request made in this run; save with .write(path)."""
    records: list = field(default_factory=list)

    def add(self, url, params, sha256, from_cache):
        self.records.append({"url": url, "params": params, "sha256": sha256,
                             "from_cache": from_cache,
                             "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")})

    def write(self, path):
        Path(path).write_text(json.dumps({"records": self.records}, indent=2))


PROV = Provenance()


def _key(url, params):
    raw = url + "?" + urlencode(sorted((params or {}).items()), doseq=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:32], raw


def _throttle(host):
    gap = MIN_INTERVAL.get(host, MIN_INTERVAL["default"])
    wait = _last_call.get(host, 0) + gap - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    _last_call[host] = time.monotonic()


def get_bytes(url: str, params: dict | None = None, *, cache: bool = True, retries: int = 5,
              timeout: float = 60, headers: dict | None = None) -> bytes:
    """GET with disk cache, retries and per-host rate limiting."""
    key, raw = _key(url, params)
    path = CACHE / key[:2] / key
    if cache and path.exists():
        data = path.read_bytes()
        PROV.add(url, params, hashlib.sha256(data).hexdigest(), True)
        return data
    host = urlparse(url).netloc
    h = {"User-Agent": UA, **(headers or {})}
    delay = 1.0
    for attempt in range(retries):
        _throttle(host)
        try:
            r = requests.get(url, params=params, headers=h, timeout=timeout)
        except requests.RequestException as exc:
            if attempt == retries - 1:
                raise
            time.sleep(delay); delay *= 2
            continue
        if r.status_code in (429, 500, 502, 503, 504) and attempt < retries - 1:
            ra = r.headers.get("Retry-After")
            time.sleep(float(ra) if ra and ra.isdigit() else delay); delay *= 2
            continue
        r.raise_for_status()
        data = r.content
        if cache:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        PROV.add(url, params, hashlib.sha256(data).hexdigest(), False)
        return data
    raise RuntimeError(f"giving up on {raw}")


def get_text(url, params=None, **kw) -> str:
    return get_bytes(url, params, **kw).decode("utf-8", errors="replace")


def get_json(url, params=None, **kw):
    return json.loads(get_bytes(url, params, **kw))


def _contact(explicit):
    return explicit or os.environ.get("PAPER_DATA_CONTACT")


# ---------------------------------------------------------------- literature
def arxiv_search(query: str, max_results: int = 50, start: int = 0) -> list[dict]:
    """arXiv API (Atom feed). query uses arXiv syntax, e.g. 'cat:math.AG AND ti:tensor rank'."""
    import xml.etree.ElementTree as ET
    xml = get_text("https://export.arxiv.org/api/query",
                   {"search_query": query, "start": start, "max_results": max_results,
                    "sortBy": "submittedDate", "sortOrder": "descending"})
    ns = {"a": "http://www.w3.org/2005/Atom"}
    out = []
    for e in ET.fromstring(xml).findall("a:entry", ns):
        out.append({"id": e.findtext("a:id", "", ns).rsplit("/", 1)[-1],
                    "title": " ".join(e.findtext("a:title", "", ns).split()),
                    "published": e.findtext("a:published", "", ns),
                    "authors": [a.findtext("a:name", "", ns) for a in e.findall("a:author", ns)],
                    "summary": " ".join(e.findtext("a:summary", "", ns).split())})
    return out


def crossref_works(query: str, rows: int = 100, filters: dict | None = None, mailto: str | None = None):
    """Crossref REST API /works. filters e.g. {'from-pub-date': '2020', 'type': 'journal-article'}."""
    params = {"query": query, "rows": rows}
    if filters:
        params["filter"] = ",".join(f"{k}:{v}" for k, v in filters.items())
    if _contact(mailto):
        params["mailto"] = _contact(mailto)
    return get_json("https://api.crossref.org/works", params)["message"]["items"]


def openalex_works(search: str, per_page: int = 100, group_by: str | None = None, mailto: str | None = None):
    """OpenAlex /works. group_by='publication_year' returns counts per year (good for trend plots)."""
    params = {"search": search, "per-page": per_page}
    if group_by:
        params["group_by"] = group_by
    if _contact(mailto):
        params["mailto"] = _contact(mailto)
    js = get_json("https://api.openalex.org/works", params)
    return js.get("group_by") if group_by else js.get("results")


# ---------------------------------------------------------------- chemistry / biology
def pubchem_property(name: str, props=("MolecularFormula", "MolecularWeight", "CanonicalSMILES", "XLogP")):
    """PubChem PUG-REST: properties of a compound by name."""
    url = (f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{requests.utils.quote(name)}"
           f"/property/{','.join(props)}/JSON")
    return get_json(url)["PropertyTable"]["Properties"]


def pubchem_sdf_3d(cid: int) -> str:
    """3D conformer as SDF (convert to .xyz with Open Babel for the blender module)."""
    return get_text(f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid}/SDF",
                    {"record_type": "3d"})


def uniprot_search(query: str, fields="accession,protein_name,organism_name,length", size: int = 100):
    """UniProt REST: TSV rows as dicts. query e.g. 'gene:TP53 AND organism_id:9606 AND reviewed:true'."""
    import csv, io
    tsv = get_text("https://rest.uniprot.org/uniprotkb/search",
                   {"query": query, "fields": fields, "format": "tsv", "size": size})
    return list(csv.DictReader(io.StringIO(tsv), delimiter="\t"))


def rcsb_entry(pdb_id: str):
    """RCSB PDB Data API: metadata of one entry (resolution, method, citation)."""
    return get_json(f"https://data.rcsb.org/rest/v1/core/entry/{pdb_id.upper()}")


def rcsb_file(pdb_id: str, fmt: str = "cif") -> str:
    """Coordinates (mmCIF or pdb) for structure figures."""
    return get_text(f"https://files.rcsb.org/download/{pdb_id.upper()}.{fmt}")


def ncbi_esearch(db: str, term: str, retmax: int = 100, email: str | None = None, api_key: str | None = None):
    """NCBI E-utilities esearch (db='pubmed', 'gene', 'nuccore', ...). Returns the id list and count."""
    params = {"db": db, "term": term, "retmax": retmax, "retmode": "json", "tool": "research-os"}
    if _contact(email):
        params["email"] = _contact(email)
    if api_key or os.environ.get("NCBI_API_KEY"):
        params["api_key"] = api_key or os.environ["NCBI_API_KEY"]
    r = get_json("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi", params)["esearchresult"]
    return {"count": int(r["count"]), "ids": r["idlist"]}


# ---------------------------------------------------------------- mathematics
def oeis_sequence(anum: str) -> list[int]:
    """Terms of an OEIS sequence from its b-file, e.g. 'A000108' (Catalan numbers)."""
    n = anum.upper().lstrip("A").zfill(6)
    txt = get_text(f"https://oeis.org/A{n}/b{n}.txt")
    terms = []
    for line in txt.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            terms.append(int(line.split()[1]))
    return terms


if __name__ == "__main__":
    print(__doc__)
