#!/usr/bin/env python3
"""Self-test for backups and placement: the backup store, restore, the guard's copy before an overwrite, the
PostToolUse hook, files outside the kept folders, shrinking files, cited files that are gone, salvage, working
records and reports. Run: python tests/research-os/test_backup.py (no pytest needed)."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

S = Path(__file__).resolve().parents[2] / "research-os" / "scripts"
fails = 0


def run(cwd, *args, stdin=None, env=None):
    r = subprocess.run([sys.executable, *map(str, args)], cwd=cwd, capture_output=True, text=True, input=stdin,
                       env=env)
    return r.returncode, r.stdout + r.stderr


def expect(name, cond, out=""):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1
        print("     " + str(out).strip().replace("\n", "\n     ")[:900])


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    home = tmp / "home"
    home.mkdir()
    env = {**os.environ, "HOME": str(home)}
    env.pop("CLAUDE_PROJECT_DIR", None)
    p = tmp / "proj"
    run(tmp, S / "rinit.py", "new", p, "--title", "t", env=env)
    T = p / "tools/research-os"
    K, ST, GW = T / "keep.py", T / "state.py", T / "guard_writes.py"

    # ---- the template
    pol = (p / "policy.toml").read_text()
    expect("policy has a [keep] section with a store outside the project", "[keep]" in pol and
           'backup_dir = "~/.research-os/backup"' in pol and "watch_all = true" in pol, pol[-900:])
    sj = json.loads((p / ".claude/settings.json").read_text())
    expect("settings: a PostToolUse hook backs up every file the agent writes",
           any("keep.py" in json.dumps(g) and "backup --hook" in json.dumps(g)
               for g in sj["hooks"].get("PostToolUse", [])), json.dumps(sj)[:600])
    expect("derivations/ and salvage/ come with the template", (p / "derivations/README.md").exists()
           and (p / "salvage/README.md").exists())
    cl = (p / "CLAUDE.md").read_text()
    expect("CLAUDE.md: work lives in the project, derivations first, no summary in place of a file",
           "scratchpad" in cl and "keep.py draft" in cl and "summary of it" in cl and "keep.py salvage" in cl, cl[-1500:])

    # ---- files outside the kept folders are kept and backed up (the user's W files lived in their own folder)
    (p / "theorems").mkdir()
    w13 = p / "theorems/W13_case_split.md"
    w13.write_text("# W13\n\n" + "Case 1: n1 <= 16. " * 300 + "\n", encoding="utf-8")
    (p / "theorems/W17_bound.md").write_text("# W17\nthe bound\n")
    (p / "theorems/W28_rank.md").write_text("# W28\nrank 3\n")
    (p / "theorems/W117_report.md").write_text("# W117\nDetailed proof: see W13 and W17. Also W28.\n")
    (p / "formal").mkdir(exist_ok=True)
    (p / "formal/Main.lean").write_text("theorem t : 1 = 1 := rfl\n")
    rc, out = run(p, K, "snapshot", env=env)
    lock = json.loads((p / "KEEP.lock").read_text())
    expect("snapshot records files outside the kept folders", rc == 0 and "theorems/W13_case_split.md" in lock["files"], out)
    stores = list((home / ".research-os/backup").glob("proj-*"))
    expect("the backup store is outside the project", len(stores) == 1 and (stores[0] / "versions.jsonl").exists(),
           str(stores))
    store = stores[0]
    vs = [json.loads(l) for l in (store / "versions.jsonl").read_text().splitlines()]
    expect("every file is copied by content into the store", any(v["path"] == "theorems/W13_case_split.md" and
                                                               v["copied"] for v in vs), vs[:3])

    # ---- the guard: rm of a file outside the kept folders is refused once KEEP.lock has it
    def hook(cmd, tool="Bash", ti=None):
        data = {"tool_name": tool, "tool_input": ti or {"command": cmd}, "cwd": str(p)}
        r = subprocess.run([sys.executable, str(GW)], input=json.dumps(data), capture_output=True, text=True,
                           env={**env, "CLAUDE_PROJECT_DIR": str(p)})
        return r.returncode
    expect("the guard refuses rm on a kept file in any folder", hook("rm theorems/W13_case_split.md") == 2)

    # ---- deleted anyway (a script, another tool): check flags it and says how to restore; restore brings it back
    original = w13.read_text()
    w13.unlink()
    rc, out = run(p, K, "check", env=env)
    expect("check flags the missing file with the restore command", rc == 1 and "[K1]" in out
           and "keep.py restore theorems/W13_case_split.md" in out, out)
    expect("check also flags that W117 cites W13, which is gone, and how to restore it", "[K4]" in out and "W13" in out
           and "W117" in out, out)
    rc, out = run(p, K, "restore", "--missing", env=env)
    expect("restore --missing brings it back unchanged", rc == 0 and w13.exists() and w13.read_text() == original, out)
    rc, out = run(p, K, "check", env=env)
    expect("then check passes", rc == 0, out)

    # ---- replaced by a summary: the guard copies the old content first; check notes the shrink; restore --to
    rc = hook("", tool="Write", ti={"file_path": str(w13), "content": "summary"})
    expect("the guard lets the write through", rc == 0)
    w13.write_text("# W13\nsummary: three cases, all closed.\n")
    data = {"tool_name": "Write", "tool_input": {"file_path": str(w13)}, "cwd": str(p)}
    rc, out = run(p, K, "backup", "--hook", stdin=json.dumps(data), env=env)
    expect("the PostToolUse hook backs up what was written and never blocks", rc == 0, out)
    rc, out = run(p, K, "check", env=env)
    expect("check notes that the file shrank to less than half", "[K3]" in out and "W13_case_split.md" in out, out)
    rc, out = run(p, K, "history", "theorems/W13_case_split.md", env=env)
    expect("history lists the full version and the summary", rc == 0 and out.count("copy kept") >= 2, out)
    rc, out = run(p, K, "restore", "theorems/W13_case_split.md", "--version", "1", env=env)
    expect("restore does not overwrite a file with other content", rc != 0 and "--to" in out, out)
    rc, out = run(p, K, "restore", "theorems/W13_case_split.md", "--version", "1", "--to",
                  "theorems/W13_case_split.full.md", env=env)
    expect("restore --to brings the full text back next to it", rc == 0 and
           (p / "theorems/W13_case_split.full.md").read_text() == original, out)

    # ---- overwritten by a shell redirect: the guard copies the old content first
    w28 = p / "theorems/W28_rank.md"
    before = w28.read_text()
    w28.write_text(before + "more working " * 10)
    hook("echo x > theorems/W28_rank.md")
    w28.write_text("x\n")
    rc, out = run(p, K, "history", "theorems/W28_rank.md", env=env)
    vs = [json.loads(l) for l in (store / "versions.jsonl").read_text().splitlines() if '"theorems/W28_rank.md"' in l]
    expect("a > redirect onto a project file is backed up before it runs", any(v["reason"] == "before-write" for v in vs),
           out)

    # ---- a file cited but never kept (lost before any backup)
    (p / "theorems/W128_summary.md").write_text("# W128\nAs shown in W09 and W31, the profile is excluded.\n")
    rc, out = run(p, K, "check", env=env)
    expect("a cited id the store never had is a note, with what to do", "[K5]" in out and "W09" in out and "W31" in out
           and "--ack" in out, out)
    rc, out = run(p, K, "refs", "--ack", "W09", "--why", "lost; rebuilt from W117 and W128 as W09-rebuilt", env=env)
    expect("an acknowledged loss is recorded", rc == 0, out)
    rc, out = run(p, K, "check", env=env)
    expect("and no longer flagged", "W09" not in out and "W31" in out, out)
    run(p, ST, "render", env=env)
    card = (p / "STATE.md").read_text()
    expect("the state card lists the cited file that is gone", "W31 is cited" in card, card)
    expect("research-os ids that are not files are not taken for files", "C1" not in out and "S01" not in out, out)

    # ---- salvage: what worked in a round, the round kept whole
    rnd = p / "theorems/R07_round.md"
    rnd.write_text("\n".join(f"line {i}: " + ("failed branch" if i < 40 else "this case closes") for i in range(1, 61)))
    before = rnd.read_text()
    rc, out = run(p, K, "salvage", "theorems/R07_round.md", "--lines", "40-60", "--to", "R07-case-closes",
                  "--why", "the second case closes by the rank bound", env=env)
    sv = p / "salvage/R07-case-closes.md"
    expect("salvage copies the part that worked with its source and lines", rc == 0 and sv.exists()
           and "R07_round.md" in sv.read_text() and "line 45: this case closes" in sv.read_text(), out)
    expect("and the round's record stays whole", rnd.read_text() == before)
    expect("the salvage index lists it", "R07-case-closes" in (p / "salvage/SALVAGE.md").read_text())

    # ---- working records and reports
    rc, out = run(p, K, "draft", "W122-case-split", "--title", "case split for W122", env=env)
    d1 = p / out.strip().splitlines()[-1]
    expect("draft starts derivations/D001-... with kind: derivation", rc == 0 and d1.name.startswith("D001-")
           and "kind: derivation" in d1.read_text(), out)
    rc, out = run(p, K, "draft", "W122-recheck", "--kind", "check", env=env)
    d2 = p / out.strip().splitlines()[-1]
    rep = p / "paper/report-W122.md"
    rep.parent.mkdir(exist_ok=True)
    rep.write_text("# W122 report\n\nkind: report\n\nThe profile is excluded.\n")
    rc, out = run(p, K, "check", env=env)
    expect("a report that lists no derivations is flagged", rc == 1 and "[K6]" in out, out)
    rep.write_text(f"# W122 report\n\nkind: report\nderivations: {d2.relative_to(p).as_posix()}\n\nExcluded.\n")
    rc, out = run(p, K, "check", env=env)
    expect("a later check listed as the derivation is flagged", rc == 1 and "[K7]" in out and "kind: check" in out, out)
    rep.write_text(f"# W122 report\n\nkind: report\nderivations: {d1.relative_to(p).as_posix()}, "
                   "derivations/D009-gone.md\n\nExcluded.\n")
    rc, out = run(p, K, "check", env=env)
    expect("a listed derivation that is not in the project is flagged", rc == 1 and "D009-gone.md" in out, out)
    rep.write_text(f"# W122 report\n\nkind: report\nderivations: {d1.relative_to(p).as_posix()}\n\nExcluded.\n")
    rc, out = run(p, K, "check", env=env)
    expect("a report that lists its derivation passes", rc == 0, out)

    # ---- room: prune only touches old copies of large files in the store
    big = p / "data/raw/big.bin"
    big.parent.mkdir(parents=True, exist_ok=True)
    for i in range(4):
        big.write_bytes(bytes([i]) * (6 * 2**20))
        run(p, K, "backup", "data/raw/big.bin", env=env)
    rc, out = run(p, K, "space", env=env)
    expect("space shows the project and the store", rc == 0 and "backup store" in out, out)
    rc, out = run(p, K, "prune-backups", "--min-mb", "5", "--keep", "2", env=env)
    vs = [json.loads(l) for l in (store / "versions.jsonl").read_text().splitlines() if '"data/raw/big.bin"' in l]
    kept_objs = [v for v in vs if (store / "objects" / v["sha256"][:2] / v["sha256"]).exists()]
    expect("prune-backups removes old copies of the large file only, keeping the newest two", rc == 0
           and len(kept_objs) == 2 and big.exists() and w13.exists(), out)
    rc, out = run(p, K, "restore", "theorems/W17_bound.md", "--to", "theorems/W17.copy.md", env=env)
    expect("small files keep every copy", rc == 0, out)

print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
