公司機把 `wf/` 換成 `AGENTS/` 的步驟，一次性；換完刪 `wf/` 時這頁一起刪。

# 公司機換到 AGENTS/

← [deploy](index.md)

家機 12-25 換好了（`b0de4d360`）。公司機不跑轉換，拉下來再改外面的舊路徑。整段還沒在公司機試過；停在哪一步，就照那步寫的處理。

## 1. 拉之前

1. 關著的 agent 先收完，這行要沒有輸出：
   `for p in $(pgrep -x bwrap); do tr '\0' '\n' </proc/$p/cmdline | grep -q 'wf/source$' && echo $p; done`
2. 各線把 `wf/` 的改動交掉、放掉宣告（`commit-request claims`、`release --line <線> --all`）。這行要是空的：`git status --short -uall -- wf`。
3. 有還沒 push 的本機 commit：先照平常合好。合的時候在 `wf/` 起衝突就停，寄信問家機 main。

## 2. 拉

1. 先 aos，再 `aos-private`，次序不能反：反了，關著的 agent 起不來。
2. `flock <快取夾>/lock git -C ~/repo/aos pull --ff-only`；快取夾是 `commit-request doctor` 印的 `cache`。
3. `git -C ~/repo/aos-private pull --ff-only`。家機還沒 push 的話，改用手改：`work-ns/work.json` 的 `wf/source` 換成 `AGENTS/source`，新舊不能兩行都留。

## 3. 改外面的舊路徑

`AGENTS/tools/repo-check --wf-left` 一行一處，改到 `0 left`。家機改過的是這幾種：

- `ln -sfn ~/repo/aos/AGENTS/tools/commit-request ~/.local/bin/commit-request`
- `.git/hooks/pre-commit` 裡的提示字。
- `chores` 的三個計時器：定義在 `aos-private`，拉下來就是新的；`kernel sleep chores` 再 `kernel wake chores` 就換上。
- `sol` 們的系統提示：`aos req <根> src merge`。

## 4. 看

- `AGENTS/tools/end-check --files AGENTS/index.md`、`AGENTS/tools/progress-view`、`commit-request doctor` 都不報錯。
- `CLAUDE_PROJECT_DIR=~/repo/aos sh AGENTS/tools/compact_reload.sh | head` 印得出偏好與交接。
- 進度 `wf-retire` 填公司機日期。兩台都有日期就 `git rm -r wf`、連同這頁、`--wf-left` 與 `wf_left.py` 一起交，不用再問（他 12-25「都按照推薦」「直接上手換沒關係」）。先確認兩台都沒有 `wf/user/private/`。
