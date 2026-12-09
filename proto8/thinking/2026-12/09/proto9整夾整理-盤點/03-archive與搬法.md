archive 放哪、長什麼樣，搬完 `proto9/README.md` 剩什麼，搬的順序、分批、會踩的坑。
← [入口](../proto9整夾整理-盤點.md)｜上一份 [02-experiments](02-experiments.md)｜下一份 [04-拿不準](04-拿不準.md)

## archive 放哪、長什麼樣

建議照預設：**`proto9/archive/`，裡面照原來的相對路徑擺**。

```
proto9/archive/
├── README.md          索引：一列一項（原路徑、封存日期、原因），只准往下加列
├── cpp/  docs/  home/  mini-sandbox/  pi-sandbox/
├── py/                舊 kernel、agent、alice、全部測試（第 1 題選甲的話）
├── spec/              concept.md、tool.md、obey.md（第 2 題選甲的話）
└── experiments/       20 個舊試驗夾，夾名不改
```

為什麼照原來的相對路徑擺：舊試驗夾之間、以及它們跟 `py/`、`cpp/`、`pi-sandbox/` 之間，是用 `../../cpp/aos-daemon` 這類相對路徑互相叫的。整批平移進 `archive/` 以後，這些路徑照樣對得上，以後要翻出來跑也比較有機會跑得動。

想過的另外兩種，都不選：

- **repo 根的 `archive/`**：11-17 已經刪掉了（AGENTS.md 第一段）。STRUCTURE 04 也規定封存放進「所屬的那一層」。
- **攤平成 `archive/<日期>-<名>/`**：攤平以後，相對路徑全部對不上。

跟 [STRUCTURE 04](../../../../../wf/STRUCTURE/04-archive與資料檔.md) 不一樣、要先講好的兩處（我自己定的，調度者覺得不妥可以改）：

1. **不留指標頁**。04 的預設是在原路徑留幾行指標頁，但他第 276 段要的是把 proto9 整理乾淨。800 多個檔各留一頁，就等於沒整理。所以真的用 `mv` 搬走，交件帶 `--rm`。
2. **不在每個檔頭加「封存」那一行**。很多是程式，第一行是 `#!`，加了會改到程式。只在 `archive/README.md` 的索引列寫封存日期與原因。

## 搬完 `proto9/README.md` 剩什麼

整份改寫，目標 100 行內。舊表 40 多列的長說明不搬去別處，靠 git 歷史與 `archive/README.md` 找。大綱如下：

- 第一行一句話：proto9＝照 `spec/aos/` 做的 aos 第九版。
- 上一層連結：`AGENTS.md`、`proto8`。
- 「現在有什麼」一張表，一列一句話：
  - `spec/`：規範與原話
  - `experiments/agent-1207/`：照 spec-1209 的原型
  - `experiments/maigpt-1209/`：第 3 題留的話才有這列
  - `install/`
  - `tool/`
  - `py/`：只剩檢查器，等 iface-check 照新規範重做
  - `iface/`
  - `user-advice/`
  - `thinking/`
  - `archive/`：舊的實驗與實作，索引在它的 README
- 「為什麼開這一版」縮成一句，連到 thinking 的 9p-proc-1125。他 11-25 的原話照 tidy 第 5 條，只留「使用者 11-25」這種指標。

## 順序與分批

**先決條件**（三件都齊了才開搬）：

- 他答完 [04](04-拿不準.md) 的三題。
- p9-thinking-move 最後一批（12-09 整天）交完。
- 規範夾精簡 S1～S3、D、T 都交完，`proto9/` 底下沒有別條線的 claim（`commit-request claims` 查）。

搬 archive 排在它們之後，是因為那兩條線都在改 proto9 底下的檔、以及指到 proto9 的連結。先搬會撞 claim，連結也要修兩次。

**分四批，一批一個 commit**。每批都由 opus 帶 sonnet 做：sonnet 用 `mv` 搬、列清單，opus 交件與核驗。

| 批 | 搬什麼 | 檔數（git 追蹤的） | 同一個 commit 一起改的 |
|---|---|---|---|
| A1 | `cpp/`、`docs/`、`home/`、`mini-sandbox/`、`pi-sandbox/` → `archive/` | 203 | 開 `archive/README.md`（先放這五列） |
| A2 | 20 個舊試驗夾 → `archive/experiments/` | 613 | `.gitignore:44` 改成 `!proto9/archive/experiments/pack-1129/layers/**/bin/`（見下面的坑）；索引加 20 列 |
| A3 | `py/` 的舊部分、`spec/` 的舊檔（照第 1、2 題的答案） | 第 1 題選甲時 82，第 2 題選甲時 3 | `py/README.md` 改寫成只講檢查器；索引加列 |
| L | 連結收尾，不搬檔 | — | 見下面「連結怎麼收」 |

每一批交件都用 `--files <新路徑…> --rm <舊路徑…>`，交完用 `git show --name-status -M <雜湊>` 確認是 R（改名），不是 D 加 A。

## 連結怎麼收（L 批）

照 tidy 第 1 條：指到被封存檔的連結**拿掉**（改成純文字），不改指到 `archive/` 的路徑。

- **留下的 proto9 檔**：
  - `proto9/README.md`：改寫時那些列自然就沒了。
  - `install/README.md:7`：指 `../home/README.md`。
  - `iface/README.md`：指 `../spec/tool.md`、`../spec/iface.md`。
  - agent-1207 README 裡指 `home` 的那一處。
  - `spec/aos/README.md:23`：指 `../obey.md`，第 2 題選甲時要拿掉。
- **proto9 以外的活文件**：
  - `proto8/kernels/README.md:5`：指 `proto9/mini-sandbox`。
  - 根層 `spec/README.md:51`：指 `agent-sock-1202`。
  - `wf/workflows/common/user/02-交接與收工.md:15` 只寫路徑字樣，不是連結，不用改。
- **thinking（日誌）**：
  - 有 65 份提到要搬的東西，其中 35 份是 markdown 連結。
  - 照規範夾那條線的做法：只拿掉連結語法，字不動。
  - 那時候這些檔大多已經在 `proto9/thinking/` 了，要用新位置重數一次。
- **不改的**：
  - `wf/ws/` 的筆記（10 份）。
  - 凍結的 `wf/workflows/tidy/reports/`（5 份）。
  - 原話檔、凍結的 UA：它們記的是當時的事。
  - archive 裡面的連結。
- **驗收**：每個搬走的項，`git grep -n '<舊路徑>' -- ':!proto9/archive' ':!wf/ws' ':!wf/workflows/tidy/reports'` 剩下的都要是純文字，不是 `](…)` 連結。

## 會踩的坑

1. **`--rm` 可能要使用者親手跑**。agent 的權限模式可能不讓跑帶 `--rm` 的指令（tidy README「何時不用」、STRUCTURE 04）。四批裡有三批要帶，開搬之前先跟他約好：是他親手跑，還是當場放行。
2. **`.gitignore` 會把搬過去的檔擋掉**。根層 `.gitignore` 第 5 行是 `bin/`，第 44 行替 `pack-1129/layers/**/bin/` 開了例外。搬到 `archive/` 以後例外對不上，`pack-1129/layers/` 底下兩個 `bin/` 裡的 2 個追蹤檔，在工作樹會變成被擋的。`intercept/`、`scenario/` 底下 `bin/` 裡的另外 9 個，靠它們自己夾裡的 `.gitignore`（`!bin/`）開例外，那兩份 `.gitignore` 會跟著搬，所以不受影響，但搬完要用 `git check-ignore` 核對一次。所以 `.gitignore` 要跟 A2 同一個 commit 改。
3. **單檔 1 MB 上限**。最大的是 `cpp/third_party/nlohmann/json.hpp`，953,436 B，沒超過。
4. **`--files` 不收資料夾，要一個一個檔列**。A2 有 613 個；不 claim 只會警告，但還是 claim 比較好，免得撞到別條線。被 `.gitignore` 擋的 `build/`、`__pycache__` 跟著 `mv` 一起走就好，不用交。
5. **index_gen**：現在的範圍裡沒有 proto9（`wf/tools/index_gen.json`）。thinking-move 會加一個 `proto9/thinking` 範圍，`archive/` 不要被加進去。
