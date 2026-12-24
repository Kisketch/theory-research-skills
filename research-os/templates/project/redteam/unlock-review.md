# Template: unlock review (copy to RT###-C###-unlock.md)

about: C###
kind: unlock
verdict: allow | refuse
change: weaker | stronger | equivalent | correction
by: red-team-<session>

The claim's statement was locked when its proof started. `ledger.py unlock` reads the five lines above;
`ledger.py restate` then accepts one new statement, which is locked in turn.

## Old and new statement

<Copy both, word for word.>

## What changed

<Every difference: hypotheses added or dropped, domain or field, range of parameters, exceptions,
constants, quantifiers. Say for each whether it lets less or more be proved.>

## Verdict

<Allow a correction of a statement that was wrong or mistyped, or a change the human asked for. Refuse a
change whose only purpose is to let a stuck proof pass. A weaker statement can be allowed, but it is
stamped WEAKENED and does not meet a goal criterion that names this claim: the original stays open.>
