Argon's review of agent-ops-1222 `plan.md` and check of revised `design.md` against argon's round 3 points.

# Plan Review (argon)

Round 3 points in `design.md`: all 8 handled, except two remaining §5 gaps (A6, A7) and `compacting:` dropped in `plan.md` (A4).

## (A) Review

1. Missing `proto9/install/` wiring (Steps 1, 4, 7): new `tool/{top,watch,fork}/` folders without `install/{install,install-copy,install-bin}` edits
   make `install` exit 3 (`UNSORTED`, `install-end:21-30`) and omit commands from `$AOS_HOME/bin/`, breaking `scratch up` and `test/run`.
   Fix: update `install`, `install-copy`, `install-bin` in Steps 1, 4, 7 (or put scripts in `lib/`, B1).

2. Unrunnable test paths (Steps 1, 3-7): Step 1 L23 uses `test/misc/top/`, ignored by `misc.sh:8` (runs only `p-*.sh`);
   Steps 3-7 omit harness paths and `test/run` / `test/README.md` entries.
   Fix: use `test/misc/p-{top,watch,fork}.sh` or register harnesses in `test/run` and `test/README.md`.

3. Wrong proto9 files/functions (Steps 2, 3, 7):
   - Step 2 L30 puts `kill`/`sleep` in `kernlib.py` (`c_kill`/`c_sleep` in `kerncalls.py:177,192`) and omits `kernreg.py` `KEPT`/`entry_why`/`load`.
   - Step 3 L38 omits `agenthook.py` (`call_hook`), `agenttools.py` (`run_tool`), and `agentround.py` `take()` (drops `at` leaving `inbox`).
   - Step 7 L71 patches `timerclock.py` for missing `next`, but `timerproc` `load()` (`L57-72`) must fill it before `clock()`/`ls` read `t['next']`.
   Fix: correct the file/function lists in Steps 2, 3, and 7.

4. Dropped `compacting:` checks and missing `eca/usage.jsonl` (Steps 1, 4, 6): Step 6 L63 drops `compacting:` from `unresponsive` (`design.md:50`, risking
   killing a paid compact) and Steps 4/6 omit it from `overdue` (`design.md:51`). Step 1 L22 prints `cli_turn_usd` (`eca/usage.jsonl`, `facts-agent.md:24`),
   missing from L21 `procview.py`; L21 reads only `inbox` counts, breaking Step 3 `held`.
   Fix: add `compacting:` checks/tests in Steps 4/6; read `eca/usage.jsonl` tail and full `inbox`/`groups` entries in Step 1.

5. Step 6 tests too slow for `test/run` (Step 6 L63-64): `unresponsive` hardcodes 60 s grace + 3 probes >= 30 s apart (>= 120 s/case),
   unlike `wait_sec` in Step 5's policy; 4 cases stall `test/run` for minutes.
   Fix: put timing defaults in `watch.policy/1` (B3) or add a test override so Step 6 finishes in seconds.

6. `exec --stopped` writing `P/agent/forking` breaks generic use (Step 7 L70, `design.md:63`): hardcoding `P/agent/forking` in `kernexec.py`
   leaks agent layout into the kernel and breaks standalone `kernel exec --stopped` + `kernel start`.
   Fix: add kernel-level `--staging` (refuses `start` until `rename` clears it) or let `aos-fork` write/remove `P/agent/forking`.

7. `eca-llm` cannot safely clear `forked.recap` in `save.json` (Step 7 L71, `design.md:70-71`): `agent.py` rewrites `save.json` whole from memory
   every step/round (`agentsave.py:62-80`, `agentround.py:284`), clobbering subprocess edits and racing `save_lock`.
   Fix: store eca recap in `X/eca/fork-recap.txt` (unlinked by `eca-llm` once `session.json` is saved) or clear it in memory inside `agent.py`.

8. Undesigned `no_answer` verdict and `--full` flag (Step 1 L21, Step 4 L45): Step 4 invents `no_answer` (not in `design.md:46-52`) while listing
   `unresponsive` without `--state` (`design.md:54` reads `<POLICY>.state.json`); Step 1 adds unapproved `--full` (`design.md:22`).
   Fix: read `<POLICY>.state.json` read-only in Step 4 (drop `no_answer`) or defer `unresponsive` to Step 5; drop `--full` (516 KB parses in ~3 ms) or put it in `design.md`.

## (B) Proposals

1. Put `aos-top`/`aos-watch` in `lib/proc/` and `aos-fork` in `lib/agent/` (like `aos-boot`/`aos-shutdown`): avoids 3 `tool/` allowlist edits and reuses `aos_path.py` lookup.
2. Split Step 7 into 7a (kernel `exec --stopped` + FSM `aos-fork`) and 7b (eca `--recap` + `eca-llm` handoff): smaller diffs; FSM fork ships independently of eca CLIs.
3. Move watch timings into `watch.policy/1` (`grace_sec: 60`, `probe_gap_sec: 30`, `probe_fails: 3`, `overdue_grace_sec: 60`): fast Step 6 tests without test-only knobs.
4. Add doc/index edits per step (`lib/README.md` for `procview`/`agentfork`; `spec/agent/{readme,index}.md` for `fork.md`) so `end-check` and `speccheck.py` pass in-commit.
