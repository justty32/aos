這夾是線 decl-cmd-1220（decl-all 第 1 波第 1 批）的紀錄：base/cmd 與 spec/spec 的 decl 檔（散文旁、唯讀），fixture 加 aos 執行檔與樣本規範夾。

# decl-cmd-1220：aos 指令與 spec/spec 的 decl

← [12-20](../README.md)｜任務書 [wave1.md §1](../decl-fit0-1220/wave1.md)｜計畫 [decl-all-1220](../decl-all-1220/README.md)

## 他的原話與裁決（照 wave1.md）

「說明文字和檢查可以共存。查不了的就看說明。」「就是要全0才通過」：每條 require 都要 0；反向的在自己的 shell 裡先探正（`"$AOS_OBJ" -h`）再看碼；寫法取短 shell，探正只放在等非 0 碼或比兩份輸出的那幾條。

## 做了什麼

| 規範 | 檔 | require | 物件（fits） |
|---|---|---|---|
| `base/cmd`（新） | `decl/` main 20、main-detail 10、req 8、which 15、shell 2 | 55（探正 5） | `aos-cmd`（`$H/bin/aos`） |
| `spec`（即 `proto9/spec/spec`，新） | `decl.json` | 1：自己的 `.exec` 跑在 X 上得 0 | `spec-folder`、`spec-self` |

- X 是 `aos` 執行檔本身；目標只用唯讀現成的東西：`$AOS_SPEC` 底下的檔與夾、帶 `.exec` 的 `spec/spec`（唯一現成的 exec metatable）、不存在的路徑、沒 sock 的夾。不建暫存夾、不寫、不要 pty。
- 查到的約 60 條：usage（`-h`、`help` 在 stdout、錯用與不明子指令在 stderr、子指令名單放 `envs`）、一行 `aos: ` 與碼 2、read／cat 照印、夾等同 ls、多路徑、write／wstat／exec 錯用 2、exec 的碼與三條流、去掉 `AOS_OBJ`／`AOS_OP`、不留包裝層（PPID）、附掛程式只看第一個字、exec 失敗三種原文（`envs`）、`AOS_MTPP` 被拒原文；`aos req` 沒 sock 127 與原文、不改跑；`aos call` 只有 exec 側＝`aos exec`、兩邊都沒有 126 與原文、不解析 X 後的字；`aos which` 每種操作字、一路徑一行、`-a`、`--any`、`which call` 三種原文、`-a call` 2；沒終端的 `aos` 2 加 usage。
- 留散文：base/cmd 約 150 條（寫入、metatable 樣本、跑著的 proc、pty、Ctrl-C、意外錯誤、「交給實作」、Windows；help.md 整頁是建議），spec/ 約 130 條（checker 量不到的：四塊與順序、主題拆分、措辭）。數目照 inventory 粗估 ±15%。
- `fit/tree-cmd.sh`：`aos-cmd`、近鄰執行檔 `inst-cmd`（`aos-inst`）、樣本規範夾 `spec-folder`、壞掉的 `spec-broken`（Contents 漏 main.md，checker 答 1）、`spec-self`（`proto9/spec/spec`，唯讀）。`fit/kinds-cmd.tsv` 三列。
- 兩個 readme（`base/cmd/`、`spec/`）加 decl 列；中文由窗口批次後跑 `spec-zh gen`。

## 驗了什麼

- scratch（HEAD 安裝＋repo 工作樹的規範）：`aos-decl-check $H/bin/aos --spec base/cmd` fits，55 過、約 2.7 s；在 `aos-inst`、`fake-llm`、活根、空夾、不存在路徑上 55 條全不過（探正就擋下）。
- `fit` 289 過 0 不過（12 規範 × 20 物件，含兄弟線），本線 40 格全過；`proto9/test/run` 414 過，8 不過全在別條線未交的 `mail` harness（改了 `lib/agent/mail`，scratch home 沒裝）。
- end-check：本線只剩 `fit/README.md` 沒列 `tree-cmd.sh`、`kinds-cmd.tsv`（本線不准改那頁；交了之後就不報）。

## 留著的（給窗口）

- **實作不合**：main.md:54「沒給路徑時 ls 與 stat 指向 cwd」：`aos stat` 不給路徑印 `stat: missing operand`、退 1（沒補 `.`）；`ls` 對。沒寫成 require。
- **散文沒說清楚**：main.md:40 沒定 usage 每行的格式（實作是「名 TAB 句」，只查第一個字是子指令）；main-detail.md:83 `aos help` 夾／檔的那一句沒定退出碼（實作夾、檔都退 1）與確切字；which.md:15 不存在的路徑實作印 `refused (…)`，頁上 `refused` 只用在兩側都有；which.md:17「一路徑一行」對 `exec` 不成立（只看第一個）；which.md:26 `--any` 的「seven」實作把 `.exec` 算進去；which.md:57 `which call` 對檔說 `exec, default`，實際 `aos call` 是 126／127；help.md:13 整頁說「不是必要」，同頁卻有退出碼表。
- **要裁**：讀唯讀的 require 能不能自建私有暫存夾（`mktemp -d`＋trap 清掉）當 metatable 樣本？能的話 metatable 查找、argv、遞迴保護、多路徑拒絕、`which` 有 metatable 那半約 30 條可在第 1 波寫；不能就等第 2 波 `test/`。
- `fit/README.md` 的檔表沒列各線的 `tree-*`／`kinds-*`（end-check 只在未交時報）。
