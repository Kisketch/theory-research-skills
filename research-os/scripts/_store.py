"""Append-only JSONL store with a hash chain.

Every record carries seq, ts, prev (hash of the previous record) and hash
(sha256 of the record without its own hash). Editing or deleting an old line
breaks the chain, and `verify_chain` reports where. Corrections are new
records that point at the old one; nothing is ever rewritten.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
from pathlib import Path

GENESIS = "0" * 64


def now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat()


def _digest(rec: dict) -> str:
    body = {k: v for k, v in rec.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def append(path: Path, rec: dict) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    recs = read(path)
    rec = dict(rec)
    rec["seq"] = len(recs) + 1
    rec.setdefault("ts", now())
    rec["prev"] = recs[-1]["hash"] if recs else GENESIS
    rec["hash"] = _digest(rec)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return rec


def verify_chain(path: Path) -> list[str]:
    """Return a list of problems; empty means the file is intact."""
    problems, prev = [], GENESIS
    for i, rec in enumerate(read(path), 1):
        if rec.get("seq") != i:
            problems.append(f"{path.name} line {i}: seq {rec.get('seq')} (expected {i}): a line was removed or inserted")
        if rec.get("prev") != prev:
            problems.append(f"{path.name} line {i}: prev hash does not match line {i-1}: history was edited")
        if _digest(rec) != rec.get("hash"):
            problems.append(f"{path.name} line {i}: content does not match its hash: this line was edited")
        prev = rec.get("hash")
    return problems


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def find_root(start: Path | None = None) -> Path:
    """Walk up to the folder that holds RESEARCH.md (the project root)."""
    p = (start or Path.cwd()).resolve()
    for q in [p, *p.parents]:
        if (q / "RESEARCH.md").exists():
            return q
    raise SystemExit("No RESEARCH.md found here or above: run rinit.py first, or cd into the project.")
