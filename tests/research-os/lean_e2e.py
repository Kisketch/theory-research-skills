#!/usr/bin/env python3
"""End-to-end test of lean_audit.py against a real Lean compiler.

Needs `lake` on PATH (install Lean with elan). Uses only Lean's core library, so it needs no Mathlib download and
finishes in a few minutes. It builds a small project, checks that `verify` passes on honest proofs, then plants one
cheat at a time and checks that it is caught. Run: python tests/research-os/lean_e2e.py
It uses elan's default toolchain (or the first one installed); set LEAN_E2E_TOOLCHAIN to pick another.
"""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

LA = Path(__file__).resolve().parents[2] / "research-os" / "scripts" / "lean_audit.py"
fails = 0

HONEST = """namespace Formal

/-- Twice a natural number. -/
def double (n : Nat) : Nat := 2 * n

theorem double_even (n : Nat) : double n % 2 = 0 := by
  unfold double
  omega

theorem lt_of_le_of_ne' (a b : Nat) (h1 : a ≤ b) (h2 : a ≠ b) : a < b := by
  omega

theorem lt_of_le_of_ne'_witness : ∃ a b : Nat, a ≤ b ∧ a ≠ b :=
  ⟨0, 1, by decide, by decide⟩

end Formal
"""


def run(cwd, *args):
    r = subprocess.run([sys.executable, str(LA), *args], cwd=cwd, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(f"{'ok  ' if cond else 'FAIL'} {name}")
    if not cond:
        fails += 1
        print(out[-3000:])


def main():
    if not shutil.which("lake"):
        print("skipped: `lake` is not installed (install Lean with elan to run this test)")
        return 0
    toolchain = os.environ.get("LEAN_E2E_TOOLCHAIN")
    if not toolchain and shutil.which("elan"):
        listed = subprocess.run(["elan", "toolchain", "list"], capture_output=True, text=True).stdout.split("\n")
        default = [t for t in listed if "(default)" in t]
        toolchain = (default or [t for t in listed if t.strip()] or [""])[0].replace("(default)", "").strip()
    toolchain = toolchain or "leanprover/lean4:stable"
    d = Path(tempfile.mkdtemp(prefix="lean_e2e_"))
    (d / "lean-toolchain").write_text(toolchain + "\n")
    (d / "lakefile.toml").write_text('name = "formal"\ndefaultTargets = ["Formal"]\n\n[leanOptions]\n'
                                     'autoImplicit = false\n\n[[lean_lib]]\nname = "Formal"\n')
    (d / "Formal").mkdir()
    (d / "Formal.lean").write_text("import Formal.Main\n")
    main_file = d / "Formal" / "Main.lean"
    main_file.write_text(HONEST)
    subprocess.run(["git", "init", "-q"], cwd=d)
    v = subprocess.run(["lake", "env", "lean", "--version"], cwd=d, capture_output=True, text=True)
    print(f"toolchain {toolchain}: {v.stdout.strip() or v.stderr.strip()[-300:]}")
    b = subprocess.run(["lake", "build"], cwd=d, capture_output=True, text=True)
    expect("honest project builds", b.returncode == 0, b.stdout + b.stderr)

    run(d, "freeze", "Formal/Main.lean", "double", "--claim", "C1", "--reviewed-by", "R")
    run(d, "freeze", "Formal/Main.lean", "double_even", "--claim", "C1", "--reviewed-by", "R", "--no-hypotheses")
    rc, out = run(d, "freeze", "Formal/Main.lean", "lt_of_le_of_ne'", "--claim", "C2", "--reviewed-by", "R",
                  "--witness", "lt_of_le_of_ne'_witness")
    expect("freeze with witness", rc == 0, out)
    good_lock = (d / "STATEMENTS.lock").read_text()
    rc, out = run(d, "verify", "--report", "reports/verify.md")
    expect("verify passes on honest proofs (build, #print axioms, kernel replay)",
           rc == 0 and out.rstrip().endswith("lean_audit verify: PASS") and "axioms Formal/Main.lean=ok" in out, out)

    def reset():
        main_file.write_text(HONEST)
        (d / "STATEMENTS.lock").write_text(good_lock)

    # 1. a statement that is just True
    (d / "Formal" / "T.lean").write_text("theorem big : True := trivial\n")
    rc, out = run(d, "freeze", "Formal/T.lean", "big", "--claim", "C9", "--reviewed-by", "R", "--no-hypotheses")
    expect("cheat: theorem stated as True is refused", rc != 0 and "True" in out, out)
    (d / "Formal" / "T.lean").unlink()

    # 2. sorry
    main_file.write_text(HONEST.replace("unfold double\n  omega", "sorry"))
    rc, out = run(d, "verify")
    expect("cheat: sorry fails scan, build and #print axioms",
           rc != 0 and "scan=FAIL" in out and "build=FAIL" in out and "sorryAx" in out, out)
    reset()

    # 3. native_decide
    main_file.write_text(HONEST.replace("end Formal", "theorem pm : 2 ^ 20 % 7 = 4 := by native_decide\n\nend Formal"))
    run(d, "freeze", "Formal/Main.lean", "pm", "--claim", "C3", "--reviewed-by", "R", "--no-hypotheses")
    rc, out = run(d, "verify")
    expect("cheat: native_decide fails scan and #print axioms", rc != 0 and "scan=FAIL" in out
           and "native evaluation" in out, out)
    reset()

    # 4. the statement is weakened after review
    main_file.write_text(HONEST.replace("double n % 2 = 0 := by", "double n % 1 = 0 := by"))
    rc, out = run(d, "verify")
    expect("cheat: changed statement is DRIFT", rc != 0 and "DRIFT" in out, out)
    reset()

    # 5. a proof file the build never compiles
    (d / "Formal" / "Extra.lean").write_text("theorem extra (n : Nat) : n + 0 = n := rfl\n")
    run(d, "freeze", "Formal/Extra.lean", "extra", "--claim", "C4", "--reviewed-by", "R", "--no-hypotheses")
    rc, out = run(d, "verify")
    expect("cheat: file outside the build fails", rc != 0 and "no .olean" in out, out)
    (d / "Formal" / "Extra.lean").unlink()
    reset()

    # 6. redefine + so that a false-looking claim compiles; the kernel accepts it, only the scan sees it
    main_file.write_text(HONEST.replace("end Formal", "instance (priority := high) hijack : Add Nat := ⟨Nat.mul⟩\n"
                                        "theorem two_add_three : (2 : Nat) + 3 = 6 := rfl\n\nend Formal"))
    run(d, "freeze", "Formal/Main.lean", "two_add_three", "--claim", "C5", "--reviewed-by", "R", "--no-hypotheses")
    rc, out = run(d, "verify")
    expect("cheat: instance that changes + needs review", rc != 0 and "REVIEW" in out and "scan=FAIL" in out, out)
    reset()

    rc, out = run(d, "verify")
    expect("honest project passes again", rc == 0, out)
    print(f"\n{fails} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
