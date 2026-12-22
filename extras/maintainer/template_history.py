#!/usr/bin/env python3
"""Write research-os/templates/history.json from the git history of the project template.

`rinit.py upgrade` uses it to tell a rule file that the user never edited (its bytes match some released
template) from one they changed, and to tell a policy value the user chose from an old default. Run it from
a clone with history whenever a template file changes; tests/install/test_install.py fails until it is run.

    python extras/maintainer/template_history.py
"""
import hashlib, json, subprocess, sys, tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TPL = "research-os/templates/project/"
OUT = REPO / "research-os/templates/history.json"


def git(*a, binary=False):
    r = subprocess.run(["git", *a], cwd=REPO, capture_output=True, check=True)
    return r.stdout if binary else r.stdout.decode()


def flat(d, pre=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat(v, f"{pre}{k}."))
        else:
            out[f"{pre}{k}"] = v
    return out


def main():
    commits = git("log", "--format=%H", "--", TPL).split()
    hashes, policy_values = {}, {}
    for c in commits:
        for line in git("ls-tree", "-r", c, "--", TPL).splitlines():
            meta, path = line.split("\t", 1)
            blob = meta.split()[2]
            rel = path[len(TPL):]
            data = git("cat-file", "blob", blob, binary=True)
            hashes.setdefault(rel, set()).add(hashlib.sha256(data).hexdigest())
            if rel == "policy.toml":
                try:
                    for k, v in flat(tomllib.loads(data.decode())).items():
                        policy_values.setdefault(k, [])
                        if v not in policy_values[k]:
                            policy_values[k].append(v)
                except tomllib.TOMLDecodeError:
                    pass
    # the working tree too, so an uncommitted template change is covered
    for p in (REPO / TPL).rglob("*"):
        if p.is_file():
            hashes.setdefault(str(p.relative_to(REPO / TPL)), set()).add(hashlib.sha256(p.read_bytes()).hexdigest())
    cur = flat(tomllib.loads((REPO / TPL / "policy.toml").read_text()))
    old_defaults = {k: [v for v in vals if v != cur.get(k)] for k, vals in policy_values.items()}
    out = {"about": "sha256 of every released version of each template file, and the earlier default of each "
                    "policy.toml value; written by extras/maintainer/template_history.py",
           "files": {k: sorted(v) for k, v in sorted(hashes.items())},
           "policy_old_defaults": {k: v for k, v in sorted(old_defaults.items()) if v}}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=False) + "\n")
    print(f"{OUT.relative_to(REPO)}: {len(out['files'])} files, "
          f"{sum(len(v) for v in out['files'].values())} versions, {len(out['policy_old_defaults'])} changed policy values")


if __name__ == "__main__":
    sys.exit(main())
