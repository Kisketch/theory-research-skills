# From a review with a real issue to a promoted theorem, before and after

`compare.py` runs the same small project on two versions of the skill: the goal, a survey, three rounds, a theorem, two
reviews of which one finds a gap, the fix, the re-review, the promotion. No model is called; the script plays the agent
and the reviewers, so it costs nothing and prints the same numbers every time (about ten seconds, Python only).

```
python extras/research-os/examples/fix-flow/compare.py [--old <commit>]
```

| | Before (2026-12-27) | Now |
|---|---|---|
| Full review sessions until the theorem is promoted | 3 | 2 |
| Narrow re-reviews | 1 | 1 |
| FAIL lines at session start after a correct fix | 2 (1 with sympy installed) | 0 |
| Stops refused out of 6, with a valid pause on record | 6 | 0 |
| Tool commands | 36 | 26 |
| Bytes the tools printed | 9,842 | 3,810 |
| Rules sent with every request | 24,046 | 10,400 |

Before, the fix changed the hash of the proof, so the self-check and the independent review no longer counted and the
review was paid for again; the changed proof was also taken for damage, and the Stop hook sent the agent back without
limit. What must still be refused (an unread change, a rewrite passed off as a fix, a report with open issues) is
checked by `tests/research-os/test_fix_flow.py`.
