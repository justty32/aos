新 repo `~/repo/aos-maigpt` 長什麼樣：目錄、README 寫什麼、帶哪些規矩、.gitignore、commit 怎麼交、搬過去的前三筆 commit（已照 09 審查改）。

← [入口](README.md)｜對齊：21 第四、五節（搬家後在 aos-maigpt 的 `notes/21-…`）

## 一、目錄

```
~/repo/aos-maigpt/            分支只有 main
├── README.md                 新寫：入口與規矩（8 KB 內）
├── CLAUDE.md                 一行「去讀 README.md」：Claude Code 開在這夾時自動讀到規矩
├── .gitignore
├── maigpt.user.js            分頁腳本本體；位置釘死（殼的 @require 指這裡），以後不搬
├── maigpt-loader.user.js     載入殼，主機名是佔位字
├── deploy                    上版（755；wca 線寫的那份，見 04）
├── only-from-hook            （755）
├── 真頁面DOM-1209.md
├── hooks/pre-push            push 前的形狀掃描（755；git config core.hooksPath hooks）
└── notes/
    ├── 腳本說明.md             原 maigpt-1209/README.md
    ├── 18-… 19-… 20-… 21-… 22-…  原 p9-wca-1214 同名檔
    └── <月日>-<主題>.md        之後新寫的
```

`notes/`、`notes/腳本說明.md`、`notes/<月日>-<主題>.md`、`CLAUDE.md`、`hooks/pre-push` 這幾個名字審查（09）沒有異議，照用。舊 README 超過 8 KB，搬家不拆（09 第 10 題：只搬不改，`cmp` 才有意義），記成之後的整理。

## 二、README.md 的內容（大綱）

1. 第一行一句話：這是 aos 的 webchat proc（W）在 MaiGPT 分頁上的那半，在公司本機與 GitHub 私有 repo。
2. **規矩**（給之後的 agent，放最前面）：
   - 那家服務的主機名、網址、公司名、頁面上的對話內容，不寫進任何檔、commit 訊息、log、回報；`@match` 一律佔位字 `MAIGPT-HOST-FILL-ME`，主機名只存在他 Tampermonkey 裡。
   - 他桌面帶主機名的檔不搬進任何 repo；只在兩處讀它（裝殼那次的 `sed`、push 前的手動比對），兩處都不印出主機名。**桌面路徑不寫進這個 repo 的任何檔**（他說「不要硬指到桌面」），比對指令留在 aos 的這份計畫 05。
   - Windows 複本 `/mnt/c/code/mine/aos-maigpt` 只由 `deploy` 寫，誰都不手改。
   - 新檔第一行一句話；程式的輸出（訊息、usage、log）英文；文件繁體中文；只有 `main`。
   - 本體是一個檔、超過 300 行是例外（拆檔就要多幾行 `@require`，殼就得重貼）。殼要多一個 grant、connect 或 match 才需要他重貼殼。
   - 同一時間只有一條線改這個 repo（第四節）。
   - 其他規矩（授權、刪檔、不寫自動記憶）照 `~/repo/aos/AGENTS.md`；push 照第五節的「push」。
3. 檔案表（上面那棵樹，一行一句）。
4. 日常：改 → commit → `./deploy --w <W>` → 回報一句版號與 commit（見 [04](04-Windows複本與上版.md)）。
5. 跟 aos 的關係：W、`reload-page`、W 跟分頁之間的協定、webchat／wca 規範在 aos 的 agent-1207 與 iface；W 跑在 `~/aos9/run/root/kernel/procs/webchat-maigpt`，原始碼夾 `~/webchat-maigpt`；協定改動兩邊同一天各交一筆（21 第七節）。
6. push：照 [05](05-GitHub與push.md) 第四節，寫成當時窗口帶回的答案。
7. 來源：搬自 aos 的哪一筆 commit、哪些路徑（同第一筆 commit 訊息）。

## 三、.gitignore

`__pycache__/`、`*.pyc`、`*.prev`、`*.new`、`*.tmp`、`temp/`、`log`、`*.log`、`conf.json`、`.env*`、`*.filled.user.js`（萬一有人在夾裡產生填了主機名的殼）。

## 四、commit 怎麼交（09 第 7 題：甲）

直接 `git commit`；只 `git add <點名的檔>`，不 `-A`／`.`；開工前 `git status` 要乾淨；**同一時間只派一條線改這個 repo**（窗口排開）。訊息照 aos 的寫法：做了什麼＋原話出處＋線名＋ trailer；守常設那條（主機名、網址、公司名、對話內容不寫）。

## 五、搬過去的前三筆（不帶 aos 的 git 歷史）

1. **原樣搬入**：每個檔 `git -C ~/repo/aos show <S>:<舊路徑> > <新路徑>`（只拿 S 已 commit 的內容）；`deploy`、`only-from-hook` `chmod 755`；逐檔 `cmp` 跟 `git show` 一樣，`git ls-tree` 的 mode 跟 aos 那邊一樣。訊息寫：「從 aos `<S 的完整雜湊>` 搬入」、舊路徑 → 新路徑對照表、各檔在 aos 的最後一筆 commit（`git log -1 --format=%h <S> -- <舊路徑>`）。
2. **改第一行與連結**：`notes/` 裡指回 aos 的相對連結改成文字「aos 的 `<路徑>`」，同 repo 內互指的改新路徑；新寫 README.md、CLAUDE.md、.gitignore。`maigpt.user.js`、`maigpt-loader.user.js`、`deploy` 一個字不改。
3. **`hooks/pre-push`**（755，[05](05-GitHub與push.md) 第二節）＋ `git config core.hooksPath hooks`（這一步在 `.git/config`，不進版本，README 寫一句）。
