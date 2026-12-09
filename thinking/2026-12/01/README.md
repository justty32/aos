# proto8 討論紀錄：2026-12-01

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [不要inst格式-1201](不要inst格式-1201.md) | 使用者想到「不需要 inst 格式，shebang／腳本就好」→ 定共存 → 再定 **aos-run／aos-exec 先放著，根基是一般 `#!` 腳本與執行檔**；接著「kernel 也可以直接是一支程式，`K CMD`」「這就代表他捨棄了這套介面」→ 讀成【擬】kernel＝能寫成 `K CMD` 用的東西，只是程式的 kernel 自己放棄 `.aos/` 介面；資料夾 kernel 的程式就是 `K/.aos/exec`；配方要不要出單檔版未談 |
| [以unix路徑為核心-1201](以unix路徑為核心-1201.md) | 使用者看完作業系統本質那頁：Inferno 已做得差不多，aos 的獨特在「自由」（介面可做可不做、unix 路徑找得到就行）；改走概念→規範→實作，概念「以 unix 路徑為核心」，**規範第 1 條：`X/.aos` 是 X 的 aos 屬性描述**；**定：不管手段，循址得到 `X/.aos` 就算；規範沒寫的就是允許；概念與規範放頂層夾 `spec/`，不跟原型綁**；proto9 自己的概念與規範放 `proto9/spec/`（6＋40 條），開發途中斟酌擢升 |
| [proto9-kernel與decl-1201](proto9-kernel與decl-1201.md) | **定**：Inferno 不試，有限度借用 Plan 9（要不要擺成檔案自由、借 v9fs 之類）；**kernel＝有 `.aos/kernel`，用 `.aos/kernel/exec` 起另一支 proc，可選 `.aos/kernel/decl/cmd` 宣告能 `K CMD`**；`.aos/interfaces` 可選、改名 `.aos/decl`、也可放自己的地盤；已寫進 proto9/spec，程式未改；四細項「都按照推薦」【擬】：`.aos/exec` 不定義、入口全搬 `.aos/kernel/exec`，`decl/cmd` 放了就算，程式下次開工派人改名搬家；**kernel＝機制＋一個 namespace，佔不佔一層看實作，多個 kernel 盡量合成一個、不行就合成數個串聯**（合併細節五題未問） |
| [全都選配與三層架構-1201](全都選配與三層架構-1201.md) | 晚（家，經 main）：**aos 全都選配、連最核心的也是，沒配的漏給 Linux**；執行單位就是 Linux proc；起停記誰起了誰選配（有 `.aos/kernel/decl/procs` 就默認有可寫的 `.aos/kernel/procs_ctl`、`ctl add xxx` 登記）；入口＝Linux 可執行檔＋基礎 Plan 9 檔案操作，**放棄 aos inst 格式**；越權靠 Linux 權限體系；cpu／mem／net 自己準備；**三層：概念→規範→實作**，aos-daemon 是其中一種現成做法；讀法【擬】；spec 要改的 16 處只列沒改；拆檔三選項未定 |
| [v1規範草稿-1201](v1規範草稿-1201.md) | 晚（家，跟 main）：使用者要整理用法出 **v1 規範＋基礎實作**，接著「其實可以我們自己弄」→ main 改寫成九條版（main-alt 第一版併入）；原話：decl 是主觀宣稱、別人驗過記在自己的 `notes/bob/.aos/decl/aaa-v2`；場景 `~/aos/procs/bob`、`./say`、看能不能當 kernel、寫一行進控制檔；規範也可選。全【擬】：核心三句、三層、參考規範九條；控制檔名兩案並列（`.aos/kernel/ctl`／`procs_ctl`）；**後半 agent**：agent＝宣稱能說話的 proc、四樣基本工具、記憶以 aos index 為前例、看與停參考 daemon ctl／aos-agent、傳訊可選宣告（A2A 可參考，先做機械回收到的）、**第一個 bob 先用甲（現有 aos agent 補 decl）**；網頁 artifact WrSXg5UDTcqnBYQwyEmyYf |
