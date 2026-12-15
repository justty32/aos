Windows 複本 `/mnt/c/code/mine/aos-maigpt` 是什麼、誰在什麼時候用什麼更新它（wca 線寫的 `deploy`，程式上到公司頁面的閘門），與往後的日常動作。照 09 必修 1 改成照 `deploy` 的實際寫法，不另列一套步驟。

← [入口](README.md)｜對齊：21 第二節（最低防護五條）、第四節 (1)(3)；程式本身＝aos 工作樹 `proto9/experiments/maigpt-1209/deploy`（12-15 寫這份時還沒交，搬家後在 aos-maigpt 最上層）

## 一、是什麼（21 的裁定）

- **整個 repo 的 git clone**，origin 指 WSL 的 `~/repo/aos-maigpt`，不指 GitHub：GitHub 上或別台推上去的東西不會自己上到頁面。
- 整個 repo 而不是只放一個檔：clone 只能整個拿；他說的是「複製一份」；多的是文件，在他自己的機器上沒多開什麼口。Tampermonkey 只讀 `C:\code\mine\aos-maigpt\maigpt.user.js`。
- `C:\code` 不在使用者設定檔底下，不被 OneDrive 同步。

## 二、`deploy` 做什麼（以程式為準；這裡只摘要，程式改了以程式為準、不回頭改這份）

叫法：`./deploy [--w W] [--dest DIR]`（只能從 aos-maigpt 的最上層跑；`--dest` 預設就是上面那個複本）。退出碼：0 上好了或沒有更新的版本、1 被擋或失敗、2 叫法錯。

- **只上已 commit 的**：本體與殼有沒 commit 的改動就擋。
- `git show HEAD:maigpt.user.js` 過 `node --check`；**`VERSION` 常數要有、而且等於 `@version`，沒有常數就擋**。所以 0.3.8 上不了，**來源 commit S 一定要含 0.3.9 以後**（[07](07-先後與他動手.md) 的交接條件）。
- 複本：不存在就 `git clone`；存在就要工作樹乾淨、HEAD 等於上次上版記下的 commit（記在 aos-maigpt 的 `.git/aos-deployed`），不然擋：`the Windows copy was changed outside deploy`。版本不比複本新就印 `nothing to deploy`、退 0。
- 給了 `--w`：先查 W 是 `idle` 才動；`pull --ff-only` 後自己叫 `webchat reload-page`，分頁報回 `script <新版號>` 才算上好；報的不對就把複本 `reset --hard` 回上一版、記錄改回、再叫一次 `reload-page`，退 1。沒給 `--w`：不重載，分頁下次載入才換。
- 不跑 push 掃描：複本在他自己的機器上、不對外，掃描只放在 `hooks/pre-push`（09 必修 1）。

## 三、第一次（搬家 T3 那一步）

`./deploy`（**不帶 `--w`**）：建出 clone，印 `deployed: maigpt.user.js <版號> …` 與 `the tab was not reloaded`。分頁那時跑的還是他 Tampermonkey 裡整份貼的那份，裝殼之前沒有人讀這個複本，所以這一步不碰頁面。

接著（09 建議 2）：`git -C /mnt/c/code/mine/aos-maigpt config core.filemode` 是 `false`（不是就設成 `false`；`/mnt/c` 的權限位不可靠，免得複本看起來被改過），再跑一次 `./deploy`，要印 `nothing to deploy`，不能是 `changed outside deploy`。

## 四、日常（他選了「agent 自己上版」）

| 步 | 誰 | 做什麼 |
|---|---|---|
| 1 | 改腳本的線 | 在 `~/repo/aos-maigpt` 改，照 [03](03-新repo.md) 第四節 commit；`VERSION` 與 `@version` 一起升 |
| 2 | 同一條線 | `./deploy --w ~/aos9/run/root/kernel/procs/webchat-maigpt`；退 0 而且印 `the tab reloaded and runs <版號>` 才算上好；退 1 照它印的原因回報（複本已自己退回上一版） |
| 3 | 同一條線 → 窗口 | 回報一句「本體換成 x.y.z（commit 雜湊）」，窗口轉給他看（他零動作） |
| 4 | 窗口 | push 照 [05](05-GitHub與push.md) 第四節 |

**裝殼之前不帶 `--w`**：分頁跑的是 Tampermonkey 裡整份貼的舊版，不會 `reload`（W 回 2），重載了也是載 Tampermonkey 裡那份、不是複本，`deploy` 會把複本退回。T4 換殼後的第一次重載照 21 第三節第 1 步（19 第五節那招）；S 那份已在 T3 上進複本，T4 再跑 `deploy` 只會印 `nothing to deploy`（09 建議 4）。

**這一步就是「程式上到公司頁面」的閘門**：寫進複本＝下次分頁重載就在公司頁面上以他的身分跑。README 寫明：只有 `deploy` 寫複本；只上 commit 過的；每次上版回報一句。21 第二節說過這擋不住有人直接改複本，只是下次上版時查得出來；那是靠規矩擋，跟 aos「namespace 還沒做」同一件事。
