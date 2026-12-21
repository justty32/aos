This file is the shared part of every wave 2 sub-line brief (line decl-wave2-1221): the hard rules and how to work; each sonnet reads it before its own brief.

# decl-wave2-1221 / shared brief

← [plan](plan.md)

## Hard rules (company WSL; your shell carries the live tree's environment)

1. The live tree is `~/aos/run`. Do not write under it, do not send any request or letter into it. `~/aos/home` (the install), `~/aos/peer`, `~/aos/mnt` are not yours either: do not change them. `~/aos/scratch` is temporary: only your own folder there.
2. Your shell has `AOS_*` of the live tree. Run every aos command, test or harness through `~/repo/aos/wf/tools/scratch run <env> -- <cmd>` (it removes `AOS_*`). Multi-word loops go in `bash -c '…'` or a bash script (your shell may be zsh).
3. Make your env with `~/repo/aos/wf/tools/scratch up --line <your sub-line>-1221 --no-boot`; remove it at the end with `scratch down <env> --rm`. Stop only pids you recorded, or `aos-shutdown <your own root>`. Never pkill, killall, or kill by name.
4. Run `pgrep -u "$USER" -af "$HOME/aos/"` at the start and at the end and compare: nothing of the live tree missing, nothing of yours left. Not equal: stop and report.
5. git: do not `git add`, commit, stash, reset, checkout or clean. The lead commits. Only edit the files your brief gives you.
6. Fakes only (`fake-llm`, the stub claude of `proto9/test/eca/peek-llm.sh`). Never a real model.
7. Never use a new name that a user would see. Internal test file names follow the plan.

## How to work

- Read: [plan.md](plan.md) (all), `proto9/spec/spec/writing-decl.md`, `proto9/test/fit/README.md`, `proto9/spec/base/decl.md` (the `--test` and time-limit parts), `proto9/spec/agent/timer/test/late.json` + `late.sh` (the model test), your wave-1 README under `thinking/2026-12/20/` (its list of implementation faults), your pages, and the existing `decl.json`/`decl/` of your folders (their probes). Big files: `grep -n` first.
- Fixture: read the `tree-*.sh` that build your objects. Add your own objects only in `proto9/test/fit/tree-test-<sub>.sh` (prefix your variables and functions; use `obj`, `need`, `waitfor`, `rec_pid`); list cells in `proto9/test/fit/tests-<sub>.tsv` (first line `# <one sentence>`, then `spec<TAB>object`).
- Develop with `scratch run <env> -- bash ~/repo/aos/proto9/test/fit/fit-test.sh <env>/home <env>/work/ft --spec <Y>…` (only your specs). The other line in the same working tree may be half-done: judge only your own cells.
- Each test file starts with its kind's positive probe. A require over 1.5 s is the inst way with `timeout_ms`. A cell (all test files of a spec on one object) ≤ 10 s. Tests leave X as found (trap). No `.md` inside `test/`; add `test/` to the folder's readme.md or index.md file table (one row).
- Proof for each test file: passes on its listed object; fails on `folder`, `stopped` and the nearest other kind (run `aos-decl-check <path> --spec <Y> --test` through scratch run). Write what you ran in your notes.
- A rule the implementation fails: do not bend the test, do not keep it; list it (spec file:line, what happens).
- Notes: `thinking/2026-12/21/decl-wave2-1221/<sub>.md`, Traditional Chinese, ≤3 KB, first line one sentence saying what the file is: pages, rules checked vs left (and why), failing rules, cell times, proof.
- Files in `thinking/` and spec pages: lines ≤200 chars; scripts ≤300 lines, 8 KB; a new file's first line (after a shebang) is one sentence saying what it is.
- Final reply to the lead (≤15 lines): verdict word (DONE / BLOCKED / PARTIAL), files you added or changed (full list), cell times, failing rules, what is left, pgrep start/end equal or not.
