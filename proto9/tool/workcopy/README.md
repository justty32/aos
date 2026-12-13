# workcopy

Give a worker a disposable copy of a git repo instead of the real one. The worker edits only the copy and hands back a diff; the dispatcher reviews the diff and is the only one who touches the real repo. Python 3 standard library plus `git` and `tar`; one file, `workcopy`.

```
workcopy new   --repo DIR --to DEST [--rev HEAD] [--with-uncommitted PATH...]
workcopy diff  DEST [-o FILE]
workcopy check DEST --repo DIR [--only PATH...]
workcopy apply DEST --repo DIR [--only PATH...] [--force-dirty]
workcopy drop  DEST
```

Run it as `python3 proto9/tool/workcopy/workcopy ...` (or `chmod +x` it). Tests: `bash proto9/tool/workcopy/test.sh` (builds throwaway repos in /tmp, prints `PASS n FAIL m`).

Put DEST first in `check`/`apply`/`diff`; for paths that start with `-` write `./-name` or `--only=-name`.

## What each command does

- `new` makes DEST (must not exist, must not be inside any git work tree or inside `--repo`; never `/`, home, the repo or its parents). It prints the path and the base. `--with-uncommitted` copies the named files or directories (relative to the repo root) in their current work-tree state, including untracked files and deletions, into the base, for a worker who continues someone's unfinished work. The base is recorded in `DEST/.workcopy.json` (source repo, source commit, time, base commit); the file is excluded from diffs through `.git/info/exclude`.
- `diff` prints the copy's diff against the base (`git diff --binary`, renames, mode changes, new and deleted files) and a summary (files, +/- lines per file). Read-only: it uses a temporary index and object dir, so even the copy's `.git` is not changed. Without `-o` the patch goes to stdout and the summary to stderr; with `-o FILE` the patch goes to the file and the summary to stdout. Files ignored by `.gitignore` are not in the diff (a note says how many).
- `check` answers "would this diff apply to the repo now?" without changing anything: files changed in the repo since the base (committed, and uncommitted), the overlap with the diff, and the result of `git apply --check`. Exit 0 applicable, 1 not, 2 usage error.
- `apply` runs `check`, refuses (exit 1, nothing changed) if the diff does not apply, refuses if a file the diff touches has uncommitted changes in the repo (unless `--force-dirty`), then runs `git apply` on the work tree. No `git add`, no commit. It prints the files it touched, one per line; that list is the `--files` for `commit-request`. `--only` applies just the named files or directories. With `--with-uncommitted` copies, files that were carried over are still uncommitted in the repo, so `--force-dirty` is the normal case.
- `drop` deletes a copy. Only a directory that contains `.workcopy.json`, whose real path is under `~/aos9/scratch`, `~/.aos/scratch` or `/tmp`, and which is not a symlink itself. Anything else is refused.

Exit 2 also means "refused as unsafe" (for example DEST inside the repo, drop of an unmarked directory).

## Trade-offs

- **Copy method: `git archive REV | tar -x`, then `git init` and one base commit.** The copy has no history, no remote, no alternates and shares nothing with the original `.git`, so `git push` in it has nowhere to go, and `git gc` or wrecking its `.git` cannot hurt the original. It is small and fast. The alternative, `git clone --no-hardlinks` plus removing the remote, keeps history (handy for `git log` in the copy) but is bigger, leaves origin refs and reflogs behind, and relies on a cleanup step to be safe. Cost of the chosen way: `export-ignore`/`export-subst` in `.gitattributes` apply, submodules are not populated, ignored and untracked files of the source are absent (unless carried with `--with-uncommitted`), and the worker has no history to look at.
- The diff is "copy work tree versus base commit", so it stays right even if the worker commits, resets or rewrites history inside the copy.
- All git calls are argument arrays (no shell), global and system git config are ignored, paths are `realpath`ed, and the original repo's `.git/config` is never written. Only `apply` writes to the repo, and only through `git apply` on the work tree.

## Not stopped

- The worker can still do anything to the rest of the home directory (and the machine) with the same Linux account; workcopy only removes the reason to touch the real repo. Putting the copy under `~/aos9/scratch` or `/tmp` does not sandbox it.
- Inside the copy the worker can do anything; the damage is limited to the copy. `diff` and `apply` run git inside the copy, so treat its `.git/config` as untrusted (filters or similar could run commands); hooks and fsmonitor are switched off, but this is not a sandbox. Review the diff before `apply`.
- A worker who deletes `.workcopy.json` makes `diff`/`drop` refuse; remove such a copy by hand.
- The diff is a text artifact for a human to read; `apply` does not judge whether a change is a good one.

## Paragraph for a task brief (paste as is)

English:

> Your working directory is a disposable copy of the repo: `<DEST>`. Edit files only inside it, and do not touch the original repo (`<REPO>`) in any way. When you are done, run `python3 <path-to>/workcopy diff <DEST> -o <DEST-parent>/<name>.diff` and report the path of that diff file and the summary it prints. Do not commit in, push from, or delete the copy; the dispatcher will review the diff and apply it.

中文版：

> 你的工作夾是 repo 的一份可丟的副本：`<DEST>`。只在裡面改檔，原 repo（`<REPO>`）一個字都不要碰。做完跑 `python3 <路徑>/workcopy diff <DEST> -o <DEST 的上一層>/<名字>.diff`，回報那個差異檔的路徑與它印出的摘要。不要在副本裡 commit、push，也不要刪副本；差異由派工的人看過再套。

(The diff file path must not be inside the copy; `diff -o` refuses that.)

## Dispatcher flow

```
workcopy new --repo ~/repo/aos --to ~/aos9/scratch/<line>/wc      # then give the worker the paragraph above
workcopy diff <wc> -o <out>.diff                                   # or read the worker's report
workcopy check <wc> --repo ~/repo/aos
workcopy apply <wc> --repo ~/repo/aos                              # prints the --files list
wf/tools/commit-request submit ... --files <that list>
workcopy drop <wc>
```
