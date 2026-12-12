這個檔是調查線 alt-dept-1212 的蒐集件：把 repo/aos 的產品照種類（切法甲）與照領域（切法乙）各盤點一次，附分不乾淨之處、近期 12 條工作線碰到幾個種類／領域的統計、既有先例；只放事實與數字，不提建議（來源：原話第 443 段，`proto9/spec/aos-原話/第423段起.md`）。

標〔推論〕的是我自己的歸類或估計。數字用 `git ls-files`、`stat`、`git log` 量，2026-12-12，HEAD 9b004bab6。

## 1. 產品盤點（切法甲：照種類）

| 種類 | 路徑 | 檔數 | 大小 | 一句話 |
|---|---|---|---|---|
| thinking | `thinking/`（10 月 297、11 月 1888、12 月 178） | 2364 | 24.9 MB | 年-月/日/主題的討論、調查、報告；12-10、12-11 只剩 4、2 檔（之後的報告在 `wf/ws/`） |
| 概念 | `proto8/docs/CONCEPTS*` | 59 | 272 KB | proto8 概念層；proto9 沒有獨立概念檔，概念在 `proto9/spec/aos/base/01-概念.md`（算在規範裡） |
| 規範（proto8） | `proto8/docs/NORMS*`（90）、`CONVENTION*`（39） | 129 | 637 KB | 程式 12-04 後沒再改 |
| 規範（proto9） | `proto9/spec/aos/`（含 `map/`、`ext/`、分件夾） | 79 | 全文約 223 KB、`map/` 約 220 KB | 現行規範，一系列一檔 |
| 原話 | `proto9/spec/aos-原話/`＋`aos-原話.md` | 26 | 312 KB | 第 216 段起，照段號放（23 個「第N段起」檔） |
| 原話（凍結） | `proto9/user-advice/` | 3 | 416 KB | UA，`20261207-aos呼叫格式.md` 一檔 411 KB |
| 實作 | `proto9/experiments/agent-1207/`（`tests/` 54 檔 504 KB） | 186 | 1.6 MB | 原型：kernel、llm kernel、agent、eca、wca、webchat、timer、mail、ext |
| 實作 | `proto9/aos`（17）、`install`（13）、`tool`（47）、`py`（13）、`iface`（3）、`experiments/maigpt-1209`（12） | 105 | 約 0.9 MB | aos 指令、安裝腳本、工具包、iface-check、網頁聊天腳本 |
| 實作（proto8） | `py` 911、`cpp` 256、`templates` 274、`frontend` 126、`kernels` 12 | 1579 | py 6.1 MB、cpp 2.5 MB | 上一代本體與範本、前端 |
| 實作（C++） | `impl_cpp/` | 46 | 83 KB | 董事長 11-09 起親手重寫的 C++23 核心 |
| 文檔 | `docs/`（網站 html） | 16 | 208 KB | 對外網站 |
| 文檔 | `proto8/knowledge`（163）、`knowledge-zh-md`（173） | 336 | 567、650 KB | 給 agent 讀的知識樹，入口 `aos/_description.md` |
| 文檔〔推論〕 | 各實作夾 README.md、`agent-1207/docs/`、`install/guide`、`install/agent.md`、`proto8/docs/notes`（17）、`tutorial`（12） | 約 50 | 約 0.5 MB | 算文檔或實作的一部分，repo 沒明說 |
| 歸檔 | `proto9/archive`（912）、`proto8/archive`（23） | 935 | 11 MB | 已退場 |
| 不算 | `wf/` | 653 | — | 腳手架（第 443 段） |

出處：`git ls-files <路徑> | wc -l`，大小用 `stat` 加總。

## 2. 照切法乙分到四個領域

### 2.1 規範（`proto9/spec/aos/`，27 份：base、主線 18、aos-cmd、ext 7）

規範自己說的：檔頭「領域爲X」只有 8 份有：agent、agent-src→agent；eca→eca；wca→wca；kernel→kernel；llm-kernel→llm；iface-check→iface；webchat→webchat（`grep -o '領域爲[a-z]*' proto9/spec/aos/*.md`）。**沒有現成的「通用／kernel／agent／其他」清單**；`map/` 不按領域分，是每份規範一個同名出處檔（`map/README.md`）；`README.md` 只分基礎通用（1）／主線（18）／工具包（1）／已拿掉（2）／擴充（7）。只有 `base.md` 自稱「所有領域都要遵守」。以下領域欄是我的歸法〔推論〕：

| 領域 | 規範（全文含分件，KB） | 依據 |
|---|---|---|
| 通用（8 份，約 54 KB） | base 10.9、req 8.3、iface 6.8、iface-check 11.4、ext-common 6.5、tooldef 1.3、hook 4.6、llm 3.9 | base 自稱；llm.md、hook.md 第 1 行寫「agent、llm kernel、eca、wca 都照它」；ext-common、iface 檔頭「哪一級要用就聲明需要本規範」 |
| kernel（4 份，約 40 KB） | kernel 13.4、proc 10.1、llm-kernel 13.3、ext/as-kernel 3.0 | kernel 領域爲kernel；llm-kernel 第 1 行「llm 領域的 kernel」；as-kernel「X這一級的kernel領域，不算agent的擴充」 |
| agent（12 份，約 104 KB） | agent 42.4、agent-src 3.6、timer 5.9、mail 11.0、eca 8.8、wca 13.3、ext 六份（goal、compact、tools-call、llm-self、aos-mcp、eca-a2a）19.4 | agent 領域爲agent；timer「agent 的子領域」；eca、wca「承繼 agent 規範」；ext README「agent 的擴充」 |
| 其他（3 份，約 25 KB） | home 1.8、aos-cmd 11.3、webchat 12.4 | home「不是基礎操作或請求上的規範」；aos-cmd「是工具，不是基礎操作本身」；webchat 領域自成一個，被 wca 用 |

### 2.2 實作（`agent-1207` 與周邊，用檔頭第一句判斷，一群檔）〔推論〕

| 領域 | 這群檔 | 規模 |
|---|---|---|
| kernel | `kernel`、`kernlib.py`、`kerncalls.py`、`kernold.py`、`proclib.py`、`llm-kernel`、`llmk{base,conf,send}.py`、`layout-check` | 15 檔 97 KB |
| 通用 | `aos{lib,caller,serve,data,log,path,args}.py`（呼叫兩端、log）、`oailib.py`（llm 介面）、`prochook.py`（hook）、`llm`、`fake-llm`；`proto9/py`＋`iface`（iface-check） | 約 25 檔 124 KB |
| agent 核心 | `agent.py`、`agent{base,calls,round,ctl,hist,talk,src,tools,hook,usage,media}.py`、`agenttimer.py`＋`timerproc`＋`timercmds.py`、`agentmail.py`＋`mailspool.py`＋`mail-exec` | 約 20 檔 |
| agent 擴充 | `extdom.py`、`agentext.py`、`agentgoal.py`、`agentcompact.py`、`aos-mcp` | 5 檔 |
| eca | `eca.sh`、`eca-{llm,attach,usage}`、`eca-a2a-hook`、`agenteca.py`、`eca{lib,usage,a2a,media}.py`、`defs/eca` | 約 14 檔 |
| wca／webchat | `webchat`、`webchat-llm`、`wc{base,conf,conv,page}.py`、`wcllm*.py`、`agentwca.py`、`defs/*-fake`、`maigpt-1209/` | 約 25 檔 |
| 測試 | `tests/` 54 檔（01～40 號，名字有 kern、webchat、wca、ext、mail 的可歸；`14-round9`～`22-round17`、`lib.sh`、`fixtures.sh` 按「輪」命名、混多領域）、`run.sh`、`real.sh` | 504 KB |
| 其他 | `proto9/aos`、`install`、`tool` | 77 檔 |

proto8 的 `py/cpp/templates/frontend` 沒有照這四類分過（內部分類沒查）。

### 2.3 thinking 與原話的領域分布（抽樣）〔推論〕

**thinking/2026-12/01～11**，數日夾底下每個主題（檔或夾，不含 README、_index）共 94 項，照名字判斷：

| 日 | 項數 | 通用 | kernel | agent | 其他 | 跨／混 |
|---|---|---|---|---|---|---|
| 12-01～06 | 46 | 29 | 9 | 6 | 0 | 2 |
| 12-07 | 20 | 8 | 1 | 8 | 1 | 2 |
| 12-08 | 10 | 1 | 0 | 0 | 3 | 6 |
| 12-09 | 16 | 4 | 1 | 1 | 5 | 5 |
| 12-10～11 | 2 | 1 | 0 | 0 | 0 | 閒聊 1 |
| 合計 | 94 | 43（46%） | 11（12%） | 15（16%） | 9（10%） | 15（16%）＋閒聊 1 |

「跨／混」多是「洞N起－第N輪」（每輪把規範與實作一起推進）、原型拆檔、整夾整理。12-07 的 `…調查-1207/` 夾一夾一個主題（eca、mail、timer、hook、llm-kernel、tools-call、用量與compact）。

**原話第 380～443 段**（64 段，讀每段說明與引言）：agent 20（eca、wca、mail、ext、給圖、compact）、通用 11（請求、tooldef、metatable、aoslua）、kernel 2（root kernel 熱更新、namespace）、其他 5（aos 指令、刪檔、home、27.6）、非領域的流程／帽子／公司 22（第 384、390～393、403、410、419、428～440、443）、閒聊 4（第 424～427）。產品領域 42 段中，我讀得出同時碰兩個以上領域的約 11 段（約 26%）：380、381、394、396、399、405、412、413、418、421、422。關鍵字機器數（四組字面命中）64 段裡 28 段命中 2 個以上，但「agent」太常見、偏高，不採信。

## 3. 分不乾淨的地方

1. **eca**：`spec/aos/eca.md` 領域爲eca、「承繼 agent 規範」，但 llm 是接 CLI 的轉接器（`agent-1207/eca-llm`），檔頭需要 llm介面，另帶 5 個擴充；`ext/eca-a2a.md` 是 eca 的擴充、不在 agent 擴充清單（`aos/README.md` 擴充一節）；原話第 380 段「eca 應該從 llm 這塊就和 agent 分割」。
2. **llm kernel**：`llm-kernel.md` 領域爲llm，第 1 行「llm 領域的 kernel」，檔頭需要 kernel、hook、llm介面；程式 `llm-kernel`、`llmk*.py` 靠 `proclib.py`（kernel）、`prochook.py`（hook）、`oailib.py`（llm 介面）。`ext/llm-self.md`（agent 擴充）檔頭需要 kernel。
3. **mail**：`mail.md` 檔頭需要 agent、kernel、proc（「由 agent 第 56～60 條接上」）；原話第 397～398 段「寄信不屬於請求也不屬於執行，是獨立規範」；程式 `agentmail.py`、`mailspool.py`、`mail-exec`、`proto9/tool/base/mail_{send,ls,show}`。
4. **hook**：`hook.md` 通用，被 agent（`agenthook.py`）、llm kernel、webchat（`prochook.py`）共用；agent.md、timer.md 檔頭都需要它。
5. **ext／as-kernel**：`ext-common.md` 通用；`ext/` 7 份中 `as-kernel.md` 自稱不算 agent 擴充（kernel 領域卻放 ext 夾）；`map/agent.md` 把 goal、compact、tools-call、as-kernel 的出處併一檔；`extdom.py` 檔頭「ext on its own, apart from agents」；原話第 420～421 段（timer 叫子領域卻寫死在 agent 主線）。
6. **tooldef**：`tooldef.md` 通用，agent.md 第 17、18 條講 agent 的工具，`proto9/tool/` 工具包、`proto9/iface/tooldef/`；原話第 381～383 段。
7. **install／home**：`home.md`（其他）需要 kernel、tooldef；`install/README.md` 開頭「把 `agent-1207` 加上 `proto9/py` 的檢查器複製成 `$AOS_HOME`」，一次碰 kernel、agent、通用。
8. **aos 指令**：`aos-cmd.md` 歸其他，實作 base 的七個基礎操作與請求規範（`proto9/aos/aosreq.py`、`aoswire.py`），install 裝成 `bin/aos`。
9. **測試腳本**：`agent-1207/run.sh`（78 行）依序 source `tests/NN-*.sh` 共 54 檔，一次測 kernel、proc、agent、hook、llm、timer、mail、ext、webchat、wca、eca；`install/test*.sh`、`tool/test.sh`、`py/test.sh` 各測自己那塊。
10. **webchat／wca**：webchat 領域自成一個，wca 承繼 agent；程式混在 `agent-1207` 根目錄（`wc*.py`、`agentwca.py`、`webchat`），網頁端在 `maigpt-1209/`。
11. **原話檔**：`第423段起.md`（25 KB）內第 423 段熱更新（kernel）、424～427 閒聊、428～443 公司與帽子與部門；`user-advice/20261207-aos呼叫格式.md` 411 KB 一檔含 UA 全部。
12. **規範內部**：`proc.md` 檔頭同時需要 kernel 與 agent・原始碼、領域沒標；`base/` 夾內「01-概念」「02-操作」「03-版本號」，概念與規範同在一份。

## 4. 近期 12 條工作線碰到的種類與領域

**挑法**：`git log --since=2026-12-08` 共 606 commit；有「線 xxx」的 commit 數：eca-aos-1209 156、eca-aos-1211 57、eca-aos-1210 47、call-format-1207 35、proto9-daily-1208 30、eca-aos-1212 30、p9-shell-spec-1209 24、p9-wca-1210 22、base-art9-1209 13、main-main-1212 11、p9-root-1211 9（`git log … --format=%B | grep -oE '線 [A-Za-z0-9._-]+' | sort | uniq -c | sort -rn`）。`eca-aos-*` 是窗口記帳線（`eca-aos-1209` 156 個 commit 只碰 27 檔，18 檔原話、9 檔 wf），不入表。

**抓法**：每條線 `git log -E --grep="^<線名>[ :]" --grep="線 <線名>([^0-9A-Za-z-]|$)" --format=%H`，再逐 commit `git show --name-only --no-renames --format=`，檔名取聯集；`p9-media`、`p9-extrm` 各併設計線與實作線；call-format-1207 不限日期。

**歸類規則**：種類——`thinking/`（含舊 `proto8/thinking/`）→ thinking；`proto8/docs/CONCEPTS*` → 概念；`proto9/spec/`、`proto8/docs/NORMS*、CONVENTION*` → 規範；`proto9/{experiments,install,tool,aos,py,iface}`、`proto8/{py,cpp…}`、`impl_cpp` 的程式與測試 → 實作；`docs/`、README.md、`proto8/knowledge`、`experiments/*/docs` → 文檔；`wf/` 另計不入；原話與 `proto9/archive` → 歸不了類。領域——規範照 2.1 表（`map/`、`ext/` 用同名）；實作照 2.2（`install/tool/aos` 歸其他、`py/iface` 歸通用）；測試照檔名關鍵字（kern、proc→kernel；webchat→其他；wca、eca、timer、mail、ext→agent；`NN-roundNN`、lib.sh、run.sh、real.sh→歸不了類）；thinking 照路徑關鍵字；README、archive、原話、knowledge→歸不了類。

| 線 | commit | 檔 | wf 檔 | 種類數 | 領域數 | 歸不了類 | 領域檔數 通用／kernel／agent／其他 | 單 commit 平均 種類／領域 |
|---|---|---|---|---|---|---|---|---|
| p9-impl-1211 | 18 | 208 | 7 | 3（規範、實作、文檔） | 4 | 34＋原話 1 | 43／21／63／39 | 1.06／1.22 |
| p9-root-1211（設計） | 9 | 19 | 18 | 0 | 0 | 原話 1 | 0 | 0／0 |
| p9-media | 9 | 55 | 6 | 3 | 4 | 7 | 4／6／28／4 | 0.89／1.44 |
| p9-extrm | 4 | 29 | 3 | 3 | 4 | 6 | 2／3／13／2 | 0.75／1.50 |
| p9-wca-1210 | 22 | 78 | 17 | 2（實作、文檔） | 4 | 4 | 4／4／19／30 | 0.86／0.86 |
| call-format-1207 | 235 | 456 | 33 | 4（含 thinking） | 4 | 174＋原話 3 | 100／24／115／7 | 1.14／0.94 |
| proto9-daily-1208 | 30 | 6 | 2 | 1（thinking） | 0 | 3＋原話 1 | 0 | 0.60／0 |
| p9-shell-spec-1209 | 24 | 38 | 1 | 2（規範、thinking） | 4 | 3 | 9／10／10／5 | 1.08／1.75 |
| base-art9-1209 | 13 | 32 | 0 | 1（規範） | 4 | 3 | 5／7／13／4 | 1.00／1.85 |
| alt-fix-1212 | 2 | 9 | 2 | 2 | 1（其他） | 2 | 0／0／0／5 | 1.00／0.50 |
| main-main-1212 | 11 | 27 | 21 | 2 | 1（其他） | 2＋原話 1 | 0／0／0／3 | 0.64／0.09 |
| p9-iface-redo-1210 | 4 | 68 | 3 | 4 | 4 | 33 | 24／1／2／5 | 1.75／1.75 |

（p9-impl-1211、call-format-1207、p9-iface-redo-1210 的歸不了類主要是測試腳本、舊路徑與 `proto9/archive` 的搬動。）

**平均與中位數（12 條）**：

| | 平均 | 中位數 |
|---|---|---|
| 切法甲，種類數（原話歸不了類） | 2.25 | 2 |
| 切法甲，種類數（原話算規範） | 2.50 | 2.5 |
| 切法乙，領域數 | 2.83 | 4 |
| 切法乙，只算檔數 ≥ 3 的領域 | 2.50 | 3 |
| 切法乙，只算檔數占 ≥ 10% 的領域 | 2.17 | 2 |

補充：(1) 領域數 4 的有 8 條、1 的 2 條、0 的 2 條（p9-root-1211、proto9-daily-1208 只改 wf／thinking）；碰 4 個領域的多是整批規範掃過（base-art9-1209、p9-shell-spec-1209、call-format-1207）或一個功能從規範做到實作（p9-media、p9-extrm、p9-impl-1211、p9-wca-1210）。(2) 主領域占比：p9-media 67%（agent）、p9-extrm 65%（agent）、p9-wca-1210 53%（其他，我把 webchat 歸其他）、p9-iface-redo-1210 75%（通用）、base-art9-1209 45%、p9-shell-spec-1209 29%。(3) 以單一 commit 算：12-08 起碰到產品檔的 228 個 commit，種類 1 個 148、2 個 64、3 個 15、5 個 1；領域 0 個 49、1 個 93、2 個 45、3 個 34、4 個 7。(4) 缺陷：歸類規則是我定的；歸不了類的量不小；檔聯集算「碰到」，不等於需要跨部門詢問；`wf/ws/` 的往來不在表內。

## 5. 現有先例

**wf/org 的位子**（`wf/org/README.md` 位子表；使用者 11-23 照推薦答七題）：照 **proto8 的資料夾**切，一位子管一夾：kb＝`proto8/knowledge/`、templates＝`proto8/templates/`、core＝`proto8/py/`＋`proto8/cpp/`（第 3 題董事長把推薦的「不開」改成「開」）、frontend＝`proto8/frontend/`；另有 lead（eca-aos，窗口）、chore（打雜工，agent-fsm 身 gpt 腦）。成員都是 eca claude、有活才掛；沒有部長，commit 在範圍內先交後報、跨範圍問 eca-aos；寫入範圍「只是約定，沒有強制力」（`wf/org/places.md`）。不照 thinking／規範／實作的種類切。proto9 這代改成「帽子」（`wf/company/hats/`，第 438 段 Q1 選「B 帽子」）。

**董事長談「部門」的原話**（`grep -rl 部門 thinking` 共 77 檔：11-14 有 54 檔、11-22 與 11-23 各 8 檔）：
- 11-14 view-1114：「讓我掌握全景這塊，我這邊還有個餿主意：就像是管理公司一樣，要讓我這個董事長掌握狀況，所以就是分部門這樣」（`thinking/2026-11/14/view-1114.md` 第 11 行）。
- 11-14 llmk2-1114：「同樣用公司部門這塊來切入，llm呼叫是一種資源，每個部門有其優先級，也會有需求和額度分配，所以這個下個層級的llm kernel搞不好...或許算是電力部門，畢竟LLM算是agent公司的基礎設施了」（`thinking/2026-11/14/llmk2-1114.md` 第 7 行）。
- 11-14：「我可以指定要擴充啥部門，還有要增派人員時候的HR部門等。」（`thinking/2026-11/14/llmk2-1114/01c-sol3原文-全景部門與原話.md` 第 135 行）。
- 11-23：「公司體制這塊放著，我就是拿來看看，當參考。」（`wf/org/README.md` 第 31 行附近的七題答覆；同檔第 16 行說他另一專案是「一隻 eca 加五個 agent-fsm 部門」，那是 AI 的註解不是原話）。
- 12-12 第 443 段：「可以各有各的部門，每個部門的agent只需要掌握自己那塊就好。」（`proto9/spec/aos-原話/第423段起.md` 第 44 行）。

**沒查到**：(1) proto8 `py/`、`cpp/` 內部有沒有照 kernel／agent 分的清單（只查頂層夾）；(2) `wf/company/README.md` 第 5 節「部門副本，428」的內容；(3) `wf/ws/` 下 12-10 後的報告沒納入 2.3 抽樣；(4) 11 月 thinking 沒抽樣；(5) 11-23 那句答覆在 `wf/org/README.md` 的準確行號。
