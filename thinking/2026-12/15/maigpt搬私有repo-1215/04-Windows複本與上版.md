Windows 複本 `/mnt/c/code/mine/aos-maigpt` 是什麼、誰在什麼時候用什麼更新它（`deploy`，程式上到公司頁面的閘門），與往後的日常動作。

← [入口](README.md)｜對齊：21 第二節（最低防護五條）、第四節 (1)(3)、第五節

## 一、是什麼（照 21 裁定，不另起一套）

- **整個 repo 的 git clone**，origin 指 WSL 的 `~/repo/aos-maigpt`（不指 GitHub：GitHub 上或別台推上去的東西不會自己上到頁面）。
- 為什麼是整個 repo、不是只放 Tampermonkey 要讀的那個檔：clone 只能整個拿；他說的是「複製一份」；裡面多的是文件，放在他自己的機器上沒有多開什麼口。Tampermonkey 實際只讀 `C:\code\mine\aos-maigpt\maigpt.user.js`。
- `C:\code` 不在使用者設定檔底下，不會被 OneDrive 同步（21 擔心的桌面同步問題不在）。
- clone 好之後在複本設 `core.filemode false`（`/mnt/c` 上的權限位不可靠，免得複本看起來被改過）。他用 Windows 的 git 碰這個夾才會遇到換行與擁有者的警告；沒人該碰它。

## 二、`deploy`（21 裁定的名字與做法；這裡補施工細節，【擬】的是新補的）

叫法 `~/repo/aos-maigpt/deploy`，不帶參數；輸出英文，最後一行一句結果；成功退 0，被擋退 2，自己出錯退 1。

1. `~/repo/aos-maigpt` 的工作樹要乾淨（`git status --porcelain` 空，未追蹤的也算）——**只上已 commit 的**；不乾淨就擋：`working tree not clean; commit first`。
2. 跑 `hooks/pre-push` 的同一套掃描（[05](05-GitHub與push.md)）；不過就擋。
3. `git show HEAD:maigpt.user.js` 寫到暫存檔，`node --check` 要過（這台有 node 24，在 nvm 底下；找不到 node 就擋、不跳過）。
4. 版號：本體的版號常數要等於 `@version`，而且比複本現在那份新。**0.3.8 還沒有版號常數**：沒有常數時只比 `@version`、印一行警告（21 的必修 1 在 0.3.9 才加）。
5. 複本不存在：`git clone ~/repo/aos-maigpt /mnt/c/code/mine/aos-maigpt`。存在：工作樹要乾淨、HEAD 要等於上次上版記下的 commit，不然擋：`the Windows copy was changed outside deploy`。
6. `git -C /mnt/c/code/mine/aos-maigpt pull --ff-only`；把上去的 commit 記在 `~/repo/aos-maigpt/.git/aos-deployed`【擬】（`.git` 裡、不進版本），印 `deployed <版號> (<commit>) to /mnt/c/code/mine/aos-maigpt`。
7. **只在 W `idle`、沒有排著的 `reload-page` 時跑**（21：git 換檔不是原子的，頁面只在重載時讀本體，這樣排就碰不到）。`deploy` 自己查不到 W（它不知道 W 在哪、也不該綁 aos），所以這條寫在 README 的日常步驟裡，由跑的人先看 `webchat status`。

**誰寫 `deploy`**（拿不準四）：寫這份時 p9-wca 線已在 aos 工作樹的 `maigpt-1209/` 做了一份 `deploy`（未交）。推薦：**用它那份**，在來源 commit 之前交進 aos、隨搬家一起過去；搬家線只對照上面 7 步補缺的（例如 0.3.8 沒有版號常數時的處理、記上次 commit 的位置），**複本的第一次 clone 一定由 `deploy` 做**，不手動 clone。它那份若沒趕上來源 commit，就由搬家線照上面 7 步寫。

## 三、日常（使用者選了「agent 自己上版」）

| 步 | 誰 | 做什麼 |
|---|---|---|
| 1 | 改腳本的線 | 在 `~/repo/aos-maigpt` 改，照 [03](03-新repo.md) 第四節 commit |
| 2 | 同一條線 | 等 W `idle` → `./deploy` |
| 3 | 同一條線 | `aos req <W> webchat reload-page`；stdout 是新版號才算上好。不是：在複本 `git checkout` 回上一個 commit、再 `reload-page` 一次，回報卡住（21 第四節） |
| 4 | 同一條線 → 窗口 | 回報寫一句「本體換成 x.y.z（commit 雜湊）」，窗口轉給他看（他零動作） |
| 5 | 窗口 | 跟 aos 同一個時間點把 aos-maigpt 推上 GitHub（[05](05-GitHub與push.md)） |

`reload-page` 是 21 的施工（W 那半在 aos）；做好之前第 3 步改用 19 第五節那招（留一段再刪、讓分頁用網址重載，多花 2 個送出）。

**這一步就是「程式上到公司頁面」的閘門**：寫進複本＝下次分頁重載就在公司頁面上以他的身分跑。所以 README 寫明三條：只有 `deploy` 寫複本；只上 commit 過的；每次上版回報一句。21 第二節說過這擋不住「有人直接改複本」，只是事後查得出來（第 5 步）；那是靠規矩擋，跟 aos「namespace 還沒做」同一件事。
