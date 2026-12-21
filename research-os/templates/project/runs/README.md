# runs/: simulations and modelling runs

Every run that produces numbers, figures or data the project may use is made with

    python tools/research-os/keep.py run --name <what> [--seed N] -- <command>

which creates `RUN###-<what>/` with `stdout.txt`, `stderr.txt`, whatever the command writes to `$RUN_DIR`,
and `run.json` (command, seed, start time, running time, exit code, git commit, Python version, platform,
and the hash of every output). Runs are written once and never deleted or edited; a corrected run is a new
run. Cite a run in the log with `rlog.py attempt ... --artifact runs/RUN###-<what>/run.json`.
