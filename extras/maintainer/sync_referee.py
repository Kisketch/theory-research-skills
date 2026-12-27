#!/usr/bin/env python3
"""One source for referee-panel: this repository. The standalone repository holds a copy.

    python extras/maintainer/sync_referee.py ../referee-panel --check    # what differs; exit 1 if anything does
    python extras/maintainer/sync_referee.py ../referee-panel            # copy it over; commit there as usual

Copied: the skill folder, its self-test, the link checker and the worked examples. The standalone repository's own
README.md, NOTICE, CREDITS.md and LICENSE are its own and are never touched. A file that exists only in the copy is
listed, never deleted: decide by hand.
"""
import filecmp
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MAP = {"referee-panel": "referee-panel",
       "extras/referee-panel/examples": "worked-examples",
       "tests/referee-panel/test_referee_panel.py": "tests/test_referee_panel.py",
       "tests/install/linkcheck.py": "tests/linkcheck.py"}


def files(p: Path) -> set[Path]:
    if p.is_file():
        return {Path(".")}
    return {f.relative_to(p) for f in p.rglob("*") if f.is_file() and "__pycache__" not in f.parts}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    dst = Path(args[0]).resolve()
    if not (dst / "referee-panel" / "SKILL.md").is_file() or dst == REPO:
        sys.exit(f"{dst} is not a checkout of the standalone repository (no referee-panel/SKILL.md)")
    check, n = "--check" in sys.argv, 0
    for a, b in MAP.items():
        src, to = REPO / a, dst / b
        for rel in sorted(files(src)):
            s, t = src / rel if rel != Path(".") else src, to / rel if rel != Path(".") else to
            if t.is_file() and filecmp.cmp(s, t, shallow=False):
                continue
            n += 1
            print(("differs  " if t.is_file() else "missing  ") + str(t.relative_to(dst)))
            if not check:
                t.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(s, t)
        for rel in sorted(files(to) - files(src)) if to.is_dir() else []:
            n += 1
            print(f"only in the copy (left alone)  {(to / rel).relative_to(dst)}")
    print("the two copies are the same" if not n else f"{n} file(s) " + ("differ" if check else "copied or listed"))
    return 1 if n and check else 0


if __name__ == "__main__":
    raise SystemExit(main())
