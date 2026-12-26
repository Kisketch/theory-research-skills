#!/usr/bin/env python3
"""Score the panel against a known answer: did it catch the real errors without inventing fatal ones or
flooding the report with small points?

    calibrate.py --dir REVIEW_DIR --key KEY.json [--key KEY2.json ...]

A key is either a seeded-error key from seed.py, or an answer key for a worked example:

    {"expect_fatal": ["T1"],            # claims that really fail (the panel should find a fatal on each)
     "expect_major": [],                # real gaps that are not fatal (fatal also counts as found)
     "must_not_fail": ["L2", "L3"],     # claims that are true and proved: a confirmed fatal/major here is a false alarm
     "hint": "where the real error is (for the human reading the result)"}

Printed: caught / missed real errors, false alarms, the number of minor and presentation points (the
nitpick load), and whether the gate decision is the right one. Exit 1 if a real fatal error was missed or a
true claim was failed.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rp import find_dir, load_json  # noqa: E402


def claims_of(f: dict) -> set[str]:
    return {c for c in re.split(r"[,\s]+", f.get("claim", "")) if c}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir")
    ap.add_argument("--key", action="append", required=True)
    a = ap.parse_args()
    d = find_dir(Path(a.dir or ".").resolve())
    fj = load_json(d / "findings.json")
    v = load_json(d / "verdict.json", {})
    if not fj:
        sys.exit("calibrate: no findings.json (run `rp.py xexam close`)")
    F = fj["findings"]
    live = [f for f in F if f.get("status") == "confirmed" and f["severity"] in ("fatal", "major")]
    claims = {c["id"]: c for c in load_json(d / "claims.json")["claims"]}
    bad = 0
    for kp in a.key:
        key = json.loads(Path(kp).read_text(encoding="utf-8"))
        if "change" in key:  # seed.py key: match by file and nearby line, or by the claim whose location names it
            hit = []
            for f in live:
                loc = f.get("location", "") + " " + f.get("evidence", "") + " " + f.get("breaks", "")
                near = re.findall(r"(?:line|l\.|行)\s*(\d+)", loc)
                if key["file"].split("/")[-1] in loc and any(abs(int(n) - key["line"]) <= 3 for n in near):
                    hit.append(f["id"])
                elif key["after"] in loc and key["context"][:30] in loc:
                    hit.append(f["id"])
            print(f"seeded {key['change']} at {key['file']}:{key['line']} ({key['where']}): "
                  + (f"CAUGHT by {', '.join(hit)}" if hit else "missed (or caught without a matching location: "
                     "read the confirmed findings)"))
            if not hit:
                bad += 1
            continue
        found_fatal = {c for f in live if f["severity"] == "fatal" for c in claims_of(f)}
        found_any = {c for f in live for c in claims_of(f)}
        for c in key.get("expect_fatal", []):
            ok = c in found_fatal
            print(f"real error on {c}: {'caught as fatal' if ok else ('caught, but only as major' if c in found_any else 'MISSED')}")
            bad += 0 if ok else 1
        for c in key.get("expect_major", []):
            print(f"real gap on {c}: {'caught' if c in found_any else 'missed'}")
        # a "this is known / below the bar" point is about significance, not about whether the claim holds
        sound = [f for f in live if f.get("type") != "novelty" and f.get("seat") != "novelty"]
        fa = [f["id"] for f in sound if claims_of(f) & set(key.get("must_not_fail", []))]
        print(f"false alarms on true claims: {len(fa)}" + (f" ({', '.join(fa)})" if fa else ""))
        nov = [f["id"] for f in live if f not in sound]
        if nov:
            print(f"significance points (not false alarms): {', '.join(nov)}")
        bad += len(fa)
        want = "fail" if key.get("expect_fatal") else "pass"
        print(f"gate: {v.get('gate')} (expected {want}){'' if v.get('gate') == want else '  WRONG'}")
        bad += 0 if v.get("gate") == want else 1
    minor = sum(1 for f in F if f["severity"] == "minor" and f.get("status") == "listed")
    pres = sum(1 for f in F if f["severity"] == "presentation")
    refuted = sum(1 for f in F if f.get("status") == "refuted")
    print(f"nitpick load: {minor} minor, {pres} presentation; {refuted} fatal/major points refuted on cross-examination")
    _ = claims
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
