#!/usr/bin/env python3
"""Self-test for choosing the Lean version: the newest stable release that Mathlib has a release for, read from the
release pages (simulated here), never a release candidate, and nothing written from memory when offline.
Run: python tests/research-os/test_lean_version.py (no pytest needed, no network needed)."""
import contextlib, io, json, os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace

S = Path(__file__).resolve().parents[2] / "research-os" / "scripts"
sys.path.insert(0, str(S))
import lean_audit as L  # noqa: E402

fails = 0


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


def fake(latest, prerelease=False, mathlib=(), lean=(), api=True, page=True, master=None):
    def f(url, timeout=10):
        if url == L.LEAN_API:
            return (200, json.dumps({"tag_name": latest, "prerelease": prerelease}), url) if api else (0, "", url)
        if url == L.LEAN_PAGE:
            return (200, "", f"https://github.com/leanprover/lean4/releases/tag/{latest}") if page else (0, "", url)
        for t in mathlib:
            if url == L.MATHLIB_RAW.format(tag=t):
                return 200, f"leanprover/lean4:{t}\n", url
        if master and url == L.MATHLIB_RAW.format(tag="master"):
            return 200, f"leanprover/lean4:{master}\n", url
        for t in lean:
            if url == L.LEAN_RAW.format(tag=t):
                return 200, "# Lean 4", url
        return 404, "", url
    return f


def run(args, cwd):
    out = io.StringIO()
    old = os.getcwd()
    os.chdir(cwd)
    try:
        with contextlib.redirect_stdout(out):
            rc = L.toolchain(SimpleNamespace(set="--set" in args, offline="--offline" in args))
    finally:
        os.chdir(old)
    return rc, out.getvalue()


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    os.environ["HOME"] = str(tmp / "home")
    cache = tmp / "home/.research-os/lean-latest.json"
    f = tmp / "formal"
    f.mkdir()
    (f / "lean-toolchain").write_text("leanprover/lean4:v4.35.1-rc1\n")
    (f / "lakefile.toml").write_text('[leanOptions]\nautoImplicit = false\n\n[[require]]\nname = "mathlib"\n'
                                     'scope = "leanprover-community"\nrev = "v4.35.0"\n')

    L._fetch = fake("v4.37.1", mathlib=["v4.37.1"], lean=["v4.37.1"])
    rc, out = run([], f)
    expect("a release candidate in lean-toolchain is flagged", rc == 1 and "release candidate" in out, out)
    expect("the newest stable release is read from the release page", "newest stable Lean: v4.37.1" in out, out)
    rc, out = run(["--set"], f)
    expect("--set writes the stable version and the same Mathlib tag",
           rc == 0 and (f / "lean-toolchain").read_text().strip() == "leanprover/lean4:v4.37.1"
           and 'rev = "v4.37.1"' in (f / "lakefile.toml").read_text(), out)

    cache.unlink()
    (f / "lean-toolchain").write_text("leanprover/lean4:v4.36.0\n")
    L._fetch = fake("v4.38.0", mathlib=["v4.37.1", "v4.37.0"], lean=["v4.37.1", "v4.37.0"])
    rc, out = run([], f)
    expect("when Mathlib has no release for the newest Lean yet, the newest one it has is chosen",
           "use: v4.37.1" in out and "no release for v4.38.0" in out, out)
    expect("an older project version is warned about", "older than v4.37.1" in out, out)

    cache.unlink()
    L._fetch = fake("v4.38.0-rc2", prerelease=True, api=True, page=False, mathlib=["v4.37.1"], lean=["v4.37.1"],
                    master="v4.38.0-rc2")
    latest, chosen, note = L.choose_version(cache=False)
    expect("a pre-release is never taken as the newest stable release", latest == "v4.37.1" and chosen == "v4.37.1",
           (latest, chosen, note))

    L._fetch = lambda url, timeout=10: (0, "", url)
    rc, out = run([], f)
    expect("from the cache within a day, without the network", "v4.37.1" in out, out)
    cache.unlink()
    rc, out = run([], f)
    expect("offline: no version is written, and the agent is told not to write one from memory",
           rc == 3 and "Do not write a version from memory" in out and
           (f / "lean-toolchain").read_text().strip() == "leanprover/lean4:v4.36.0", out)
    rc, out = run(["--offline"], f)
    expect("--offline checks only what is set", rc == 3 and "could not be read" in out, out)

    (f / "lean-toolchain").write_text("leanprover/lean4:nightly-2026-12-01\n")
    old = os.getcwd()
    os.chdir(f)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc = L.deps()
    os.chdir(old)
    expect("lean_audit.py deps fails on a nightly", rc == 1 and "nightly" in buf.getvalue(), buf.getvalue())

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
