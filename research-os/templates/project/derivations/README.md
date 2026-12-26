# derivations (working records)

The original working of the project: case splits, hand derivations, draft proofs, failed branches included.
Start one with `python tools/research-os/keep.py draft <name>`: it writes `D###-<name>.md` with `kind: derivation`
in its first lines.

- Write a case split or a derivation here, in its own file, before it goes into a report or a proof. A
  derivation that so far exists only in the conversation is written here before the session goes on.
- A report says `kind: report` and lists what it rests on: `derivations: derivations/D004-....md, ...`.
  `keep.py check` flags a report that lists none, a listed file that is gone, and a listed file that is only a
  later check.
- A later summary or re-check of a derivation is `kind: check` (`keep.py draft <name> --kind check`). It can
  confirm a result; it never replaces the derivation it checks.
- Never replace a derivation with a summary of it, and never delete one. Add to it, or write a new file.
