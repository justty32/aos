這夾是線 decl-base-1220（decl-all 第 1 波第 1 批）的紀錄：base 頂層、base/req、base/ext、base/home 的 decl 檔（散文旁、唯讀），fixture `home` 與交叉表列。

# decl-base-1220：base 的 decl

← [12-20](../README.md)｜任務書 [wave1.md §2](../decl-fit0-1220/wave1.md)｜計畫 [decl-all-1220](../decl-all-1220/README.md)

## 他的原話與裁決（照 wave1.md）

「說明文字和檢查可以共存。查不了的就看說明。」「就是要全0才通過」：每條 require 都要 0，反向的在自己的 shell 裡先探正（`aos req X help`、`ext ls`、`bin/aos`）再看碼；寫法取短 shell。

## 做了什麼

| 規範 | 檔 | require | 物件（fits） |
|---|---|---|---|
| `base`（新） | `base/decl/` call-help、call-detail、call、main、main-metatable | 14（探正 5） | root、kernel、proc、agent |
| `base/req` | `decl.json` 不動；`decl/main.json` | 3 | 照舊 root、kernel、proc、agent |
| `base/ext` | `decl.json` 不動；`decl/main.json`、`decl/aspect.json` | 15（探正 2） | 照舊 root、kernel、agent |
| `base/home`（新） | `decl.json` | 9 | home（新物件，`$AOS_HOME` 這條路徑） |

- 查到的規則約 35 條：help 每行「字 TAB 句」、未知字 2 且 stdout 有英文、字只列一次、`status` 有就 0、`X/meta.json` 是物件、沒 metatable 時 read 照列、exec 失敗；sock 種類、未知字的回覆完整（不是 125）；`ext help`、`ls` 一行一名、`meta.json` 四鍵的形與一致、`ls` 與 `ext` 同名；aspect 的三種提示原文（放 `envs`）、非 aspect 夾不提示、兩種寫法同答；home 六夾、`bin/` 全是可執行、`aos-kernel`、`src/`、`tool/` 是夾、沒有 tools/toolkit、`iface/` 是規範樹、樹裡沒 socket。
- 其餘約 440 條留散文（數目照 inventory 粗估 ±15%）：side effect 與等待（`ext add/rm`、清理、連不上、安裝換版：第 2 波 `test/`）、should／建議、Windows 與指標檔、記錄性的說明（物件、領域、aoslua）、呼叫端的事（`AOS_MTPP` 與查找屬 cmd/）、fixture 沒有的可選項（頂層 `ls`、`.aosm`）。
- sonnet 寫的線路層檢查（內嵌 python 客戶端直接講 sock：首行空白與引號、壞格式、frame 標頭）沒收：不是短 shell，而且 base/req 被 proc、ext、timer 當子檢查跑，要便宜。這約 14 條留散文，見「留著的」。
- `fit/tree-base.sh`：`home` 物件，加核心物件上可選項的正控制（root 的 `status`、`meta.json`、`.sock`；agent 的 aspect 夾 `agent`）。`fit/kinds-base.tsv`：`base` 四列、`base/home` 一列。
- 四個 readme（`base/index.md`、`req/`、`ext/`、`home/`）加 decl 列；中文由窗口批次後跑 `spec-zh gen`。

## 驗了什麼

- 私有複本（HEAD＋本線檔）跑 `proto9/test/run`：147 過 0 不過；fit 58 過。repo 工作樹（含 cmd、proc 兩條兄弟線未交的檔）跑：fit 289 過、fit-test 51 過；只有別條線未交的 `mail` harness 8 個不過（它改了 `lib/agent/mail` 而 scratch home 沒裝，不是本線）。
- 突變：home 複本拿掉 `doc/` → `base/home` 不 fits；scratch 根的 `meta.json` 寫成 `ext` 多一個名 → `base/ext` 的 4、5 兩條不過，還原後 fits。
- 最慢一條 require 不到 300 ms；`base/ext` 整格約 1.2 s（含 base/req 子檢查）。

## 留著的（給窗口）

- **實作不合**：home/main.md:13「`bin/` 每個名字是 `aos` 或 `aos-` 開頭」：裝好的 `bin/` 有 `eca-llm`、`eca-usage`、`kernel`、`layout-check`、`llm-kernel`、`me`、`webchat`、`webchat-llm` 八個別名。這條沒寫成 require。
- **散文沒說清楚**：home/main.md:33 `tool/<kit>/<tool>/` 寫成夾，但 `tool/demo/echo` 是檔（tooldef 可能允許）；ext/main.md:66「四鍵」但沒 add/rm 過的 `meta.json` 只有兩鍵（不在＝空？）；ext/main-detail.md:9 哪些是「本來就有」從外面看不出，`ls` 的順序沒法查；ext/main-detail.md:79「不寫 `.aosm`」是禁任何 `X/.aosm` 還是只指 meta；aspect.md 提示的「最後一行」是 stderr 的還是兩條流合起來的；req/main.md:29 `"mapping"` 指別處的 `.sock` 時本線只看 `X/.sock`；call-help.md:19 未知字的英文只說「stdout」（stderr 可不可以也寫沒說）；main-detail.md 的 `AOS_MTPP` 被拒時沒定碼也沒定哪條流。
- **要裁**：首行與 frame 的線路層規則（req/main-detail.md「The first line」、main-detail-frame.md）要查就得有個原始客戶端；要不要出貨一支（例如放 `lib/base/req/`）讓 require 寫短，還是留散文。
- `fit/README.md` 的檔表沒列 `tree-base.sh`、`kinds-base.tsv`（end-check 報；本線不准改那頁，cmd、proc 兩線的檔也一樣）。
