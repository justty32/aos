Line chores-quiet-1220: the chores scripts write their page to a file and mail only when they find something wrong (option 乙 of ideas-plan-1220 review.md 「A1 edges」).

# chores-quiet-1220

依據：他 12-20 「剩下都按推薦」（review.md (b) 1 推薦 乙：只在有發現時寄信，早上那頁寫進檔，窗口開 session 時讀）。

## Why

Each chores letter costs the window `main` a turn at full context. On a clean day the scripts should cost zero turns.

## What changes

The three scripts `wf/tools/repo-check`, `wf/tools/tree-check`, `wf/tools/scratch-sweep`:

- `-o FILE`: write the whole page (the same text as stdout) to FILE, replaced each run; parent folders are made. Unix convention for an output file.
- `--mail-to ROOT`: now mails only when the run has findings, one short letter: title `<script> <YYYY-MM-DD HH:MM>: N finding(s)`, body = the FYI line, the findings (at most 20, then "… and K more"), and `full page: FILE`. Still `--status DONE --topic chores`. No findings, no letter.
- Each page ends with its findings section (tree-check keeps its `problems:` section; those are its findings).
- Exit codes unchanged: 0 page made (findings or not, so the timer does not fire `timer_failed`), 1 writing the page or sending the letter failed (then the `timer_failed` hook mails FAILED), 2 usage.

What counts as a finding (something wrong, not just news):

| Script | Finding | Not a finding (page only) |
|---|---|---|
| repo-check | fetch failed; branch not main; a git query that could not answer; a day's commit with no 「依據：」; day index missing or folders without a row; md over 8 KB in wf/workflows; tree-check problems; tree-check failed or timed out; a part that raised | ahead/behind counts, uncommitted files, quotes entry, claims, locks, progress counts, inbox count, tree-check unknowns |
| tree-check | each line of `problems:` | `unknown:` lines |
| scratch-sweep | stale groups listed (one line: count and size); a mention source unreadable; a deletion that failed | kept items |

## Where the pages go

> **Moved 12-20 (line [chores-home-1220](../chores-home-1220/README.md)).** The pages now go into `chores`' own root, `<chores>/logs/timer/` (`morning.txt`, `wrapup.txt`, `scratch.txt`), like its own log; the window reads them read-only. He said 「11-14太久了，忽略他。」 and chose chores' own folder, so the 11-14 reason below no longer holds; he also said 「相關的筆記也刪掉」 (the 11-14 quote in aos-teams/07 03-commit.md is gone). The rest of this section is the old record.

`wf/temp/chores/` in the repo: `morning.txt`, `wrapup.txt`, `scratch.txt`. `temp/` at any depth is git-ignored, and `wf/temp/<name>` is where the user said kernels under `repo-aos` get a work area (11-14 「你可以在wf弄temp/xxx分給他們」); `chores` is one. Not under `wf/ws/main/`: a workstation may hold only README.md, now.md, map.md (end-check).

The window reads `wf/temp/chores/morning.txt` at session start (AGENTS.md 開場 step 3). A page not dated today means the clock did not run: the silence that used to show as "no letter" now shows as an old date.

## Done

- Code (sonnet): `wf/tools/chores_out.py` (page file, one letter on findings) shared by the three scripts; the three were over 8 KB, so split into `repo_check_parts.py`, `tree_check_walk.py`, `scratch_sweep_scan.py`. All seven ≤300 lines and 8 KB; end-check ok.
- Docs: the clock lines in `wf/workflows/dev-env/03-換機.md` 「這台該有的鐘」 gain `O=…/wf/temp/chores` and `-o $O/<page>.txt`; AGENTS.md 開場 step 3 and `wf/ws/main/README.md` tell the window to read `morning.txt`.

## Checked (scratch tree, sonnet; live tree untouched)

A `chores` and a fake window `win` (both `human`) in a scratch tree, repo-check on local clones:

| Case | Clean | Planted |
|---|---|---|
| morning (repo-check + tree) | exit 0, `findings: 0`, 0 letters | 2 commits without 「依據：」, a folder without a day row, a 9 KB md, a timer with a bad target: exit 0, 1 letter, 5 findings |
| wrapup (repo-check) | 0 letters | 1 letter, 4 findings |
| scratch-sweep (fake dir) | 0 letters | item aged 10 days: 1 letter |
| tree-check alone | 0 letters | bad timer: 1 letter |
| usage | `--mail-to` without `AOS_AGENT_SELF`: exit 2, nothing written; `-o` unwritable: exit 1, page still on stdout | |
| real timers, clock-line form | three timers fired: pages written, only the planted run mailed (1 letter), `timer ls` last exit 0, `timer_failed` hook did not fire | |
