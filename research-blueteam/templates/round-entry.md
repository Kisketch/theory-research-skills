# Template for recording one round (fill in the commands; do not write log files by hand)

```bash
R=tools/research-os
python $R/rlog.py round open S##  --goal "what this round should achieve" --hypothesis "what I expect to happen, and why"
python $R/rlog.py search <keywords>                     # check first whether this is a known dead end
python $R/rlog.py attempt S##.R## --method "exactly what was done (commands, parameters, seed)" \
       --result worked|failed|partial|inconclusive|abandoned \
       --why "root cause (the mechanism, not the symptom)" --lesson "what this teaches about the problem" \
       --revive-if "under what condition this is worth trying again" --artifact code/... --tag ... \
       --origin "where the idea came from (analogy, special case, figure, failed attempt, reference)"
python $R/rlog.py method --from S##.R##.A# --name ... --when ... --steps ... --limits ...
python $R/rlog.py round close S##.R## --summary "what was learned" --next "what the next round does (or stop and change route)"
python $R/rlog.py render && python $R/rlog.py check   # render also writes log/provenance.md
```

`--why` is required for every result except `worked`. Save figures produced during the round (plots,
drawings, dynamic-geometry screenshots) and pass each one with `--artifact`.

Three review questions after the round: Which assumption did this round overturn? Is the plan still
right? Is there a claim that should be entered in the ledger?
