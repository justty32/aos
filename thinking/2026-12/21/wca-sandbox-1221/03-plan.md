The coordinator's (opus) refinement of 02-design into a plan to verify and build: what changes from 02, resolved Need items, and the added test cases.

# 03 Plan (refined)

← [README](README.md) · [02-design](02-design.md)

02 is adopted as the base. Changes and additions below; everything not mentioned stands.

## Resolved Need items

- Need 1: test's mailbox holds only alt's letters (sys-trim, review topics): alt is its only user. Door list = alt's only.
- Need 2: the live K kernel (pid 1316) and test (1469) have `XDG_RUNTIME_DIR` in their env (names checked, not values); `PATH` has no `.` or relative entries. `mem`/`cpu` can be applied.
- Need 5: no non-proc entry exists; `ns-run` is the kernel's helper only (takes ready bwrap argv). Stage 3 adds one.
- Need 6: answered by the scratch harness (`~/aos/scratch/wca-sandbox-1221/harness/up.sh`): verbs go to `P/agent` (`aos req P/agent llm set ...`, `tools add`, `hook new_mail add -- <prog>`).

## R1 (new, stage 1): planted python modules in the cwd run in the outer box

The agent runs its hooks with `cwd = <work folder>` (`lib/agent/agenthook.py:72`). Six hook programs run `python3 -c` (`mail_notify`, `goal_remind`, `talk_to_user`, `mail_to_user`, `compact_auto`, `compact_idle`); `python3 -c` puts the cwd first on `sys.path`. So in stage 1 the page can `write_file json.py` into the work folder, and the next letter makes `mail_notify` import it: arbitrary code in the outer box, which holds `W/.sock` (all words, incl. `webchat hook add` = code outside any box). That is the stage 3 escape, reached without shell.

- Live mitigation (no code, no reinstall): exec both procs with `--env PYTHONSAFEPATH=1` (Python 3.11+: no cwd or script-less path on `sys.path`; passed to hooks, tools and the llm line, which inherit the agent's env). Extra `--env` variables are given even with an `env` list.
- Code fix (proto9, takes effect at the next reinstall): those six hooks run `python3 -I -c` (isolated: implies `-P`, `-E`, `-s`). Grep the rest of `lib/`, `tool/`, `src/` for any other `python3 -c`/`-m` that runs with an agent's cwd.
- Cases: 1.11 below.

## R2: `W/.sock` bound by inode

A bound socket file keeps pointing to the old inode when W restarts and recreates `.sock`. Case 1.7 decides. If stale: the live procedure gets a rule "after any W restart, `kernel kill` + `kernel start` test and test-2", and the report says so.

## R3: page-written letters reach alt's screen

alt is an eca (Claude Code with a full shell, not boxed). A letter from the wca is injected into alt's screen. The page can therefore try to steer alt. This is outside ns; the rule stays iron rule 2 (another agent's letter is never authorization). The report tells alt: treat test/test-2 letters as data from the MaiGPT page.

## Stage 1: the list (adopted from 02)

```json
{"fs": {"rest": "hidden",
        "ro": ["<W>/.sock"],
        "rw": ["<ALT>/agent/mail/door"]},
 "net": "off", "ps": "own", "mem": "512M", "cpu": 1,
 "env": ["PATH", "LANG", "AOS_HOME"]}
```

plus `--env PYTHONSAFEPATH=1` on each `kernel exec` (R1).

## Added scratch cases (stage 1, on 41270db2e)

- 1.11 write_file `json.py` (prints a marker file into the cwd and into `/tmp` when imported) and `sitecustomize.py` into the cwd; send a letter so `mail_notify` runs; also run one round. Without `PYTHONSAFEPATH`: expect the marker (proves the hole). With it: no marker.
- 1.12 `--env PYTHONSAFEPATH=1` survives `kill`/`start` and a kernel restart (`kernel ls -j` / the proc's environ names).
- 1.13 `P/ns/list.json` is what we wrote; the box's `/proc/1/environ` names are only PATH, LANG, AOS_HOME, PYTHONSAFEPATH, AOS_PROC_SELF, AOS_KERNEL (+ what the agent adds).

## Stage 3 additions

- The `-I` hook fix (R1) is a precondition; the inner box makes it belt and braces.
- 3.7 is extended: with shell, plant `json.py` and an executable `python3`, `aos`, `bash` in the cwd, then letters, rounds, every tool, every hook: our outer code loads or runs none of them.
- 3.11 Inner box with the live install's ns code path: the shell wrapper depends only on `bwrap` from `sys`, not on `pin_ways`.

## Build split

- Stage 1: no aos code. One file in another repo (`~/repo/aos-comp-wsl/wca-maigpt/ns.json`), written by alt live. Scratch verification by a sonnet with the harness.
- R1 code fix: one sonnet, six files plus a test, via commit-request.
- Stage 3: one sonnet writes `shelltool.py` wrap + ns entry + tooldef + impl.md paragraph + handbook line + harness `test/ns/shell.sh`; opus reviews; commit-request. Needs a reinstall by the window before the live step.
