# formal (Lean project)

Create it with `lake new formal math`, then: pin Mathlib to a release tag, keep `lake-manifest.json`,
set `autoImplicit = false`, and import every file from the library's root file (`modules/lean/GUIDE.md` in the research-os skill, section 2).

Every theorem gets a witness theorem showing its hypotheses can all hold. After someone other than the
prover has checked the statement against the informal one, freeze both:
`python ../tools/research-os/lean_audit.py freeze Formal/X.lean thm --claim C### --reviewed-by B --witness thm_witness`.

Nothing here counts until `python ../tools/research-os/lean_audit.py verify --report ../evidence/C###/lean-verify.txt`
ends with `lean_audit verify: PASS`. Only Lean core, Mathlib and the packages Mathlib pins may be used;
anything else needs the user's approval in `policy.toml` `[lean]`. Details: `modules/lean/GUIDE.md` in the research-os skill.
