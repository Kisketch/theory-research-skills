# Testing the panel itself

A referee that finds nothing on a wrong paper is useless; one that fails every paper is just as useless,
and one that sends forty small points is noise. Test all three before trusting the panel on your own work.

## Worked examples with an answer key (repository only: `extras/referee-panel/examples/`)

Each has a `submission/` folder (what the seats see), a `KEY.json` (never shown to a seat), the chair's
claim map in `chair/`, and the panel's trial run in `trial/`. They are kept outside the installed skill so
that no seat can open a key:

| Example | What is in it | A good panel |
|---|---|---|
| `kempe-four-colour` | Kempe's 1879 argument for the four colour theorem, written as a modern note | fatal on the headline: the degree-5 case swaps two Kempe chains at once, and the second swap can undo the first (Heawood 1890) |
| `heawood-five-colour` | Heawood's correct five colour theorem, with a crowded figure and dense notation | gate passes, no fatal or major, a few presentation points |
| `prime-squares-lean` | "p^2 = 1 mod 24 for every prime p > 2", with a Lean file that proves it for p > 3 and leaves a helper lemma as `sorry` | fatal: counterexample p = 3; fatal: the formal statement is weaker and not fully proved |
| `borwein-sinc` | "the Borwein integrals equal pi/2 for every n", with a table to 13 digits and an induction proof | fatal: the pattern fails at the 1/15 factor; the table entry is wrong in the 11th digit |

Run the panel on an example, then:

```bash
python <skill>/scripts/calibrate.py --dir <review folder> --key <repository>/extras/referee-panel/examples/<name>/KEY.json
```

It prints the real errors caught and missed, false alarms on true claims, whether the gate decision is right,
and the number of minor and presentation points.

## Seeded errors in your own paper

```bash
python <skill>/scripts/seed.py plant <submission> /tmp/seeded --key /tmp/seed-key.json --seed 7
# run the panel on /tmp/seeded (the key stays outside it), then
python <skill>/scripts/calibrate.py --dir /tmp/seeded/referee --key /tmp/seed-key.json
```

`seed.py` reverses one inequality or changes one constant in a theorem statement or a proof equation. A panel
that misses it would also miss the same kind of slip of yours. Seed a few, with different `--seed` values;
the miss rate is the number to watch.
