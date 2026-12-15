新 repo `~/repo/aos-maigpt` 長什麼樣：目錄、README 寫什麼、帶哪些規矩、.gitignore、commit 怎麼交、搬過去的前三筆 commit。

← [入口](README.md)｜對齊：[21 審查](../../../../wf/ws/cmain/p9-wca-1214/21-審查-免重貼腳本.md) 第四、五節（搬家後它在 aos-maigpt 的 `notes/`）

## 一、目錄（標【擬】的是這份新取的名字；不標的是 21 已裁或原檔名）

```
~/repo/aos-maigpt/            分支只有 main
├── README.md                 新寫：入口與規矩（8 KB 內）
├── CLAUDE.md【擬】            一行「去讀 README.md」：Claude Code 開在這夾時自動讀到規矩
├── .gitignore
├── maigpt.user.js            分頁腳本本體；位置釘死（殼的 @require 指這裡），以後不搬
├── maigpt-loader.user.js     載入殼，主機名是佔位字（21 施工時才加）
├── deploy                    上版：把已 commit 的版本送到 Windows 複本（Python；見 04）
├── only-from-hook
├── 真頁面DOM-1209.md
├── hooks/pre-push【擬】        push 前的掃描（見 05）；git config core.hooksPath hooks
└── notes/【擬】               說明與紀錄
    ├── 腳本說明.md【擬】        原 maigpt-1209/README.md
    ├── 12-…、14-…、18-…～21-…  原 p9-wca-1214 同名檔
    └── <月日>-<主題>.md【擬】    22 以後新寫的
```

理由：Tampermonkey 要讀的只有最上層那一個檔，放最上層路徑最短、最不會被整理掉；其餘全收進一個 `notes/`，少取名字。舊 README 32 KB，超過 8 KB 的拆檔門檻，搬家不順手拆（只改第一行與連結），記成之後的整理。

## 二、README.md 的內容（大綱）

1. 第一行一句話：這是 aos 的 webchat proc（W）在 MaiGPT 分頁上的那半，只在公司本機與 GitHub 私有 repo。
2. **規矩**（給之後的 agent，放最前面）：
   - 那家服務的主機名、網址、公司名、頁面上的對話內容，不寫進任何檔、commit 訊息、log、回報；`@match` 一律佔位字 `MAIGPT-HOST-FILL-ME`。主機名只存在他 Tampermonkey 裡。
   - 他桌面那份帶主機名的腳本不讀、不搬進任何 repo（例外只有 21 第四節 (2) 裝殼那一次的 `sed`）。
   - Windows 複本 `/mnt/c/code/mine/aos-maigpt` 只由 `deploy` 寫，誰都不手改。
   - 新檔第一行一句話；程式的輸出（訊息、usage、log）英文；文件繁體中文；只有 `main`。
   - 本體是一個檔、超過 300 行是例外（拆檔就要多幾行 `@require`，殼就得重貼）。殼要多一個 grant、connect 或 match 才需要他重貼殼。
   - 其他規矩（授權、刪檔、push、不寫自動記憶）照 `~/repo/aos/AGENTS.md`；push 見本 repo 的「push」一節。
3. 檔案表（上面那棵樹，一行一句）。
4. 日常：改 → commit → `deploy` → `webchat reload-page` → 回報一句版號與 commit（見 [04](04-Windows複本與上版.md)）。
5. 跟 aos 的關係：W、`reload-page`、webchat／wca 規範在 aos（公開）；W 跑在 `~/aos9/run/root/kernel/procs/webchat-maigpt`，原始碼夾 `~/webchat-maigpt`；協定改動兩邊同一天各交一筆（21 第七節）；aos 那邊不寫頁面細節。
6. 來源：搬自 aos 的哪一筆 commit、哪些路徑（同第一筆 commit 訊息）。

## 三、.gitignore

`__pycache__/`、`*.pyc`、`*.prev`、`*.new`、`*.tmp`、`temp/`、`log`、`*.log`、`conf.json`、`.env*`、`*.filled.user.js`【擬】（萬一有人在夾裡產生填了主機名的殼）。重點是後三條：值與主機名進不了 git。

## 四、commit 怎麼交

新 repo 沒有 commit-request。兩案（審查裁）：

| 案 | 做法 | 後果 |
|---|---|---|
| 甲（推薦） | 直接 `git commit`；只 `git add <點名的檔>`，不 `-A`／`.`；開工前 `git status` 要乾淨；**同一時間只派一條線改這個 repo**（窗口排開） | 簡單；檔少、改的人少，夠用。兩條線同時改會互踩，靠排開擋 |
| 乙 | 用 aos 的 `commit-request --repo ~/repo/aos-maigpt`（程式有這個選項，快取夾照 repo 路徑分開） | 有 claim 與排隊；但沒在別的 repo 試過，`commit_queue.json` 讀不到會警告。要用得先在暫存區的假 repo 試一次 |

commit 訊息照 aos 的寫法：做了什麼＋原話出處＋線名＋ trailer；**不寫頁面細節**。

## 五、搬過去的前三筆（不帶 aos 的 git 歷史）

1. **原樣搬入**：每個檔用 `git -C ~/repo/aos show <S>:<舊路徑> > <新路徑>`（S＝來源 commit，見 [07](07-先後與他動手.md)；只拿已 commit 的內容），`only-from-hook` 設 755；搬完逐檔 `cmp` 跟 `git show` 一樣。訊息寫：「從 aos `<S 的完整雜湊>` 搬入」，加一張舊路徑 → 新路徑的對照表，與各檔在 aos 的最後一筆 commit（`git log -1 --format=%h <S> -- <舊路徑>`）。
2. **改第一行與連結**：`notes/` 裡各檔指回 aos 的相對連結改成文字「aos 的 `<路徑>`」（同 repo 內互指的改成新路徑）；新寫 README.md、CLAUDE.md、.gitignore。`maigpt.user.js` 一個字都不改。
3. **`deploy` 與 `hooks/pre-push`**（見 04、05）。
