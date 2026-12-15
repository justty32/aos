aos-maigpt 上 GitHub：建私有 repo、push 前後驗 visibility、push 前怎麼掃（要找的字串不落地）、之後的 push 規矩。

← [入口](README.md)

## 一、建與第一次 push（搬家那條線做；授權是他 12-15 那句「可以的話push到github弄成justty32 private repo」）

1. 建之前：`gh repo view justty32/aos-maigpt` 要失敗（還不存在）。已經存在就停、回報，不覆蓋。
2. 建：`gh repo create justty32/aos-maigpt --private --source ~/repo/aos-maigpt --remote origin`（**不加 `--push`**），不給描述、不給 homepage（那兩格公開頁面看不到，但也不必寫任何字）。
3. **push 前驗一次**：`gh repo view justty32/aos-maigpt --json visibility -q .visibility` 要是 `PRIVATE`；不是就停，不 push（照實回報，交窗口問他怎麼收）。
4. 掃（第二節）過了，才 `git -C ~/repo/aos-maigpt push -u origin main`。
5. **push 後再驗一次**：同一條指令還是 `PRIVATE`，另外 `gh api repos/justty32/aos-maigpt -q .private` 是 `true`；`git ls-remote origin` 只有 `refs/heads/main`。
6. 回報寫：repo 名、visibility 兩次的結果、推上去的 commit。不寫 token、不貼 `gh auth status` 的輸出。

## 二、push 前掃什麼（`hooks/pre-push`【擬】，`deploy` 也跑同一套）

要找的字串（主機名、公司名）**不寫進任何檔**，所以不拿它們去比對，改用「形狀」與「白名單」掃，命中時只印 `檔:行` 與遮掉的提示，不印原字：

| # | 查什麼 | 過的條件 |
|---|---|---|
| 1 | 所有 `*.user.js` 的 `// @match` 行 | 每行的主機都是佔位字 `MAIGPT-HOST-FILL-ME` |
| 2 | 全部已追蹤檔裡 `scheme://主機` 的主機部分 | 在白名單裡：`127.0.0.1`、`localhost`、`MAIGPT-HOST-FILL-ME`、帶 `<` 的佔位寫法、`file:///C:/code/mine/aos-maigpt/…`、`wsl.localhost`、引用過的公開出處（`www.tampermonkey.net`、`github.com` 等，白名單寫在 hook 裡）。不在的印 `檔:行: unknown host (N chars)` |
| 3 | 沒有 `scheme://` 的網域樣子的字（`名.名.常見頂級域`） | 同一份白名單 |
| 4 | 檔名 | 沒有 `conf.json`、`.env*`、`log`、`*.log`、`sessions.json`、`*.har`、`*token*` |
| 5 | Windows 帳號路徑 | `C:\Users\`、`/mnt/c/Users/` 後面一定是 `<…>` 佔位寫法 |

掃的是「這次要推上去的 commit 裡的檔」（`git ls-tree -r` 那份，不是工作樹）。

**掃不到的**：公司名寫成一般字、對話內容。這兩樣只能靠規矩（README 第一條）加上審查讀新紀錄的 diff。**一個更強的不落地檢查**（拿不準五，交窗口裁）：用 21 第四節 (2) 同一個 `sed` 從他桌面那份的 `@match` 行取出主機名，直接用管線接給 `grep -rlF -f -`，只印「有幾個檔命中」，字不經過畫面、不進檔。它會讀桌面那份；協調者這輪的規矩是不讀，21 准了裝殼那一次。准不准每次 push 前也這樣做，要窗口一句話；不准就只做上表。

## 三、之後的 push 規矩（拿不準六，交審查裁）

照 AGENTS.md 鐵律 2 的字面，push 要他確認；aos 的常設例外（公司下午五點、家裡 23:00）只寫了 aos。擬：

- **跟 aos 同一個時間點一起推**：窗口在下午五點推 aos 時，同一個時間點推 aos-maigpt（先跑第一節的第 3、5 步驗 visibility）。
- 要把常設例外延伸到 aos-maigpt，需要他說一句。擬在下一次問他 push 的選項框裡順帶加一個選項「aos-maigpt 也照同一個時間點推」，不另開一題。他沒說之前，第一次之後的每次 push 都由窗口在 aos 下午五點那次的同一個時間點問他一句（aos 照常推，不受影響）。
- 家機沒有這個 repo（他說「都放在公司本機」）；不在家機 clone，要的話他說。
