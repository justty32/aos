aos-maigpt 上 GitHub：建私有 repo、push 前後驗 visibility、push 前兩種掃描（形狀掃寫進 hook；主機名比對是手動一步，字不落地）、之後的 push 規矩（已照 09 審查改）。

← [入口](README.md)

## 一、建與第一次 push（T3 最後一步；授權：他 12-15「可以的話push到github弄成justty32 private repo」，09 第 6 題確認這句夠）

1. 建之前：`gh api repos/justty32/aos-maigpt`。**只有回 404 才往下**；回 200（已存在）、沒登入、網路錯或其他錯誤都停下來回報窗口，不覆蓋、不重試別的做法。
2. 建：`gh repo create justty32/aos-maigpt --private --source ~/repo/aos-maigpt --remote origin`（**不加 `--push`**），不給描述、不給 homepage。
3. **push 前驗一次**：`gh repo view justty32/aos-maigpt --json visibility -q .visibility` 要是 `PRIVATE`。不是：不 push；那個空 repo **也不刪**（刪要他說），回報窗口。
4. 第二節的形狀掃（hook 會自己跑）與第三節的主機名比對都過，才 `git -C ~/repo/aos-maigpt push -u origin main`。push 失敗：重試一次；還失敗就回報，不改 remote、不用 `--force`。
5. **push 後再驗一次**：同一條指令還是 `PRIVATE`，`gh api repos/justty32/aos-maigpt -q .private` 是 `true`；`git ls-remote origin` 只有 `refs/heads/main`。
6. 回報：repo 名、visibility 兩次的結果、推上去的 commit。不寫 token、不貼 `gh auth status` 的輸出。

## 二、形狀掃（`hooks/pre-push`，每次 push 自己跑）

不拿主機名、公司名去比，用形狀與白名單；命中只印 `檔:行` 與遮掉的提示，不印原字。掃這次要推的 commit 裡的檔（`git ls-tree -r`），不是工作樹。

| # | 查什麼 | 過的條件 |
|---|---|---|
| 1 | 所有 `*.user.js` 的 `// @match` 行 | 主機都是佔位字 `MAIGPT-HOST-FILL-ME` |
| 2 | `scheme://主機` 的主機部分 | 在白名單：`127.0.0.1`、`localhost`、`MAIGPT-HOST-FILL-ME`、帶 `<` 的佔位寫法、`file:///C:/code/mine/aos-maigpt/…`、`wsl.localhost`、引用過的公開出處（白名單寫在 hook 裡）。不在的印 `檔:行: unknown host (N chars)`、擋 |
| 3 | 沒有 `scheme://` 的網域樣子的字 | 同一份白名單 |
| 4 | 檔名 | 沒有 `conf.json`、`.env*`、`log`、`*.log`、`sessions.json`、`*.har`、`*token*` |
| 5 | Windows 帳號路徑（`C:\Users\`、`/mnt/c/Users/` 後面不是 `<…>`） | **只印警告、不擋**（09 建議 3：他說路徑公開不要緊，這又是私有 repo） |

## 三、主機名比對（push 前手動跑的一步；窗口准了，09 第 5 題定稿）

**只在 push 前由跑 push 的人手動跑，不寫進 hook、`deploy`、aos-maigpt 的任何檔**（桌面路徑寫進 repo 就違反「不要硬指到桌面」）。他桌面那份不在（被刪了）就跳過，只做第二節。

```sh
D=$(ls /mnt/c/Users/*/Desktop/maigpt.user.js)            # 要剛好一個；這是路徑，不是主機名
H='s#^// @match[[:space:]]\{1,\}[a-z*]\{1,\}://\(\*\.\)\{0,1\}\([^/*:][^/:]*\).*#\2#p'
/usr/bin/sed -n "$H" "$D" | /usr/bin/grep -c .            # 要 ≥1；0＝沒取到主機名，停（不能當成「沒命中」）
git -C ~/repo/aos-maigpt log -p --all --format='%H%n%an <%ae>%n%B' \
  | /usr/bin/grep -ciF -f <(/usr/bin/sed -n "$H" "$D")    # 要 0；看印出的數字，不看返回碼
```

- 一律寫 `/usr/bin/grep -F`：這台的 `grep` 是包 ugrep 的 shell 函式，樣式出錯時會把樣式原文印出來；GNU grep 的 `-F` 不解析樣式。
- 主機名不進 argv、不進變數：不用 `$(…)`、`xargs`、`tee`，也不先單獨跑 `sed` 看一眼。`grep` 只用 `-c`，禁 `-o`、`-n`、`-l`、不帶旗標。
- 掃全部歷史與 commit 訊息（`log -p --all`）：第一次 push 會把整段歷史推上去。
- 只抓得到主機名；公司名寫成一般字、對話內容，靠規矩加審查看 diff。

## 四、之後的 push（09 第 6 題、必修 7；窗口 12-15 的決定）

> **已答（12-15，第三版補）**：他答「1.好。」——跟 aos 同時間，公司下午五點一起推，推前驗 PRIVATE、跑兩種掃描。下面是當時等答案的寫法，留作經過；落點見 [13 第一節](13-擴大-任務書草稿與未定.md)。

- 第一次（第一節）照他已給的授權做。
- **之後的先不推**，等窗口帶回答案：窗口會在裝殼那次（T4）的選項框問他 aos-maigpt 以後的 push 時間點（①跟 aos 同時間，公司下午五點一起推，推前先驗 PRIVATE、跑兩種掃描；②每次問他）。公司下午五點推 aos 是常設例外、不跳選項框，所以不搭那個時間點問。
- 答案出來後寫進 aos-maigpt 的 README「push」一節。
- 家機沒有這個 repo（他說「都放在公司本機」），不在家機 clone，要的話他說。
