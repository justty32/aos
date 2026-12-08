# 12-08 從 wf/progress.json 收掉的 28 條 proto8 時期尾巴（原文逐字）與 wf/progress/ 的 6 份長內文，要回 proto8 時從這裡挑回來

收進新條 `proto8-tails`；每節標題＝原鍵，內容是該條整段 JSON（`json.dumps(ensure_ascii=False, indent=2)`）。使用者 12-08「都按照推薦。」

## norms-text

```json
{
  "title": "條文",
  "status": "等使用者",
  "flow": "",
  "what": "分檔已拆到約 8 KB、33 題裁定已落；使用者 11-17「條文這東西以後我會大修，現在不用這麼急」——新冒出 17 題、N-63 `AOS_HOME` 那格、條文裡 `py/`／`kernel/` 舊路徑字樣、三處沒精簡的內文都放著；回答配對交件待決第 4 點的三句還寫「回答是最新那則」（`docs/CONVENTION/05-不管落實待決.md:21`、`docs/NORMS/08-待定/01-待定之一.md:5`、`templates/docs/02-agent-fsm.md:59`），一起等大修",
  "next": "",
  "see": [
    "[新的待裁](workflows/tidy/reports/2026-11-17-分檔精簡與裁定落實/02-新的待裁.md)"
  ],
  "since": "2026-11-17"
}
```

## wrapup-1115

```json
{
  "title": "11-15 收尾剩的",
  "status": "暫停",
  "flow": "",
  "what": "guard（`py/tools/agent/guard`）README 仍標「under review」、沒接進任何定義，接線前實測四件沒做——要不要做下去，使用者 11-18 晚選項框裁「先擱著」，暫停。回答配對交件.md（家機 `wf/temp/ok-pilot/reply-match/交件.md`，`wf/temp/` 不進 git）待決五點：第 1～3、5 點是 agent 自定處置，照通則關；第 4 點三句舊說法併進 norms-text；`test_two_machines.py` 的孤兒 `body_a.py` 11-18 已修（`96ae93b81`）",
  "next": "",
  "see": [
    "[留底 37](../proto8/thinking/2026-11/17/session-log-瘦身留底/04-第35到38條.md#t37)",
    "[回答配對交件](temp/ok-pilot/reply-match/交件.md)"
  ],
  "since": "2026-11-17"
}
```

## overview-page

```json
{
  "title": "前端大修（全景頁剩的；併 later-1115 前端那半、拆 aos-frontend）",
  "status": "open",
  "flow": "",
  "what": {
    "$ref": "progress/overview-page.md"
  },
  "next": "",
  "see": [
    "[留底 41](../proto8/thinking/2026-11/17/session-log-瘦身留底/05-第39到42條.md#t41)",
    "[43](../proto8/thinking/2026-11/17/session-log-瘦身留底/06-第43到48條.md#t43)",
    "[frontend-備妥-1121](../proto8/thinking/2026-11/21/frontend-備妥-1121.md)",
    "[知識庫-使用感想-1121](../proto8/thinking/2026-11/21/知識庫-使用感想-1121.md)",
    "[留底 39](../proto8/thinking/2026-11/17/session-log-瘦身留底/05-第39到42條.md#t39)",
    "[40](../proto8/thinking/2026-11/17/session-log-瘦身留底/05-第39到42條.md#t40)",
    "[部門來源提案-1122](ws/eca-aos/aos-eca-frontend/部門來源-提案-1122.md)"
  ],
  "since": "2026-11-17"
}
```

### overview-page.md 內文（$ref）

````markdown
# 前端大修：全景頁剩的、later-1115 的前端那半、拆 aos-frontend 併成一條；11-22 上層改成只信紀錄、拿掉寫死路徑（f3e2581d7），aos-eca-frontend 改不改名、大修要不要整個交給它還沒答

← [progress.json](../progress.json)｜[progress 整理-1122](../../proto8/thinking/2026-11/22/progress整理-1122/README.md)

## 11-22 傍晚的現況（線 progress-1122-sweep 對 commit 補的）

- 已做：全景頁的上層只信紀錄（daemon 的 subagent 紀錄＋隊長的 `aide.json`），設定檔 `parents`、名字前綴、`parent_rules` 三種猜法拿掉，沒紀錄的平鋪在最上層；寫死的 `repo-aos`（init 預設規則、下令預設收件人）拿掉；`VIEW_TOOLS` 寫死 `~/aos-home/ws/tools` 拿掉，`aos-user` 改成 `VIEW_TOOLS` 或 PATH 上找（`f3e2581d7`，線 aos-eca-frontend-1122-parents-b，使用者 11-22「我人還在外面玩，總之先按推薦做」）。`aos-frontend.service` 的 `AOS_DAEMON` 改指 `_stack`（`a7d3e1442`）。
- 下面原文裡因此過時的兩句：「`frontend/bin/aos-frontend` 仍寫死 `~/aos-home/ws/tools`（`VIEW_TOOLS`），改讀設定沒做」已做；三個小毛病裡的「前端去活樹找 aos-user」改成照 PATH 找，但家機 PATH 上還沒有 `aos-user`（11-22 `which aos-user` 找不到；`e27106c40` 也記「家機沒有 aos-user」），所以頁上「要決定」那欄、回專區信照舊不能用。**11-22 搬好**：aos-user 放進 `proto8/frontend/aos-user/`，`proto8/frontend/bin/aos-user` 連過去，`source env.sh` 就在 PATH 上（線 aos-user-home-1122-build，跟這句同一個 commit；乾淨複本上假題目 `/api/asks` 讀得到）；「前端去活樹找 aos-user」「『要決定』那欄是空的」這兩句，**重起全景頁後生效**（新殼先 `command -v aos-user`）。
- 活的全景頁（pid 9460）還是舊程式，使用者重開 `aos-frontend serve` 才用上新版（HANDOFF，`847b38c28`）。
- 還沒做：`run_json` 丟掉子程式 stderr（`f3e2581d7` 沒碰）；其餘照下面原文。
- `aos-eca-frontend` 11-22 已領過一件真工作（上面那件）；改不改名成 `eca-aos-frontend`、前端大修要不要整個交給它，使用者還沒答。

## 全景頁剩的（overview-page 原文，逐字）

地圖方向鍵、Ctrl+K 原始碼已做（`06cf02300`）；P5 文字、按鈕字「（排隊中）」核不到：網頁 `dist/` 11-17 起不進 git，要有 Node 的機器重建一次看（原始碼 `ui/v2/src/inspector/ReadButtons.tsx` 仍有「（排隊中）」那格）；沒驗 /context 真畫面、Firefox、手機單欄等（要活樹與使用者）；`frontend/bin/aos-frontend` 仍寫死 `~/aos-home/ws/tools`（`VIEW_TOOLS`），改讀設定沒做，跟前端大修一起；前端三個小毛病（`8e0cf5caa` 回報：起前端要自設 AOS_DAEMON 否則錯誤訊息不清、前端去活樹找 aos-user、首頁 / 轉到已刪 v1 的路徑）使用者 11-18 晚：「前端的三個小毛病這塊都還好，，先留着。」→ 先留著不修；11-21 線 top-1121-frontend 乾淨複本試跑全過（hook 新格式沒弄壞前端；修寄信給沒信箱的 agent 失敗），網頁 dist/ 已 build 在工作樹 ui/v2/dist/（P5 那格字在 build 裡有，畫面沒核）；活樹 ~/aos-home 已沒有 ws/，頁上「要決定」那欄是空的、回專區信不能用；大修盤點 14 項在 frontend-備妥-1121；11-21 夜 eca-aos 讀 frontend/bin/aos-frontend 看到：run_json 丟掉子程式的 stderr，失敗只剩「aos-agent ctl ls --json failed」看不出原因（使用者「兩個都記下來」）

## 併進來的（11-22 整理，照 progress 整理報告組 2）

- later-1115「11-15 意見裡「之後再說」的」原文（逐字）：stack 遷移、aos-frontend 大修（使用者 11-17：之後整個大修大重構；環境變數名、`API.md` 還沒跟著改名——11-18 查仍是 `VIEW_*`、`view-api/0`）、systemd 規則、全景頁為何常掛
  - 其中「stack 遷移」已被 11-22 的 `_stack` 規劃與線 1～6、9 蓋過；其餘（aos-frontend 大修、`VIEW_*` 改名、systemd 規則、全景頁為何常掛）歸這條。
- refactor-tidy-inventory 剩的「拆 aos-frontend（前端先不動，等大修）」。
- 整理報告：搬家後 `~/aos-home` 只剩 llm，`VIEW_TOOLS` 寫死 `~/aos-home/ws/tools` 會更不對；`aos-eca-frontend` 掛著沒事，名字與職責還沒答。
- 同一件、沒併的：waiting-1121 第 7 項（大修盤點 14 項，在 frontend-備妥-1121），那條屬等使用者回答，不動。
````

## eca-rest

```json
{
  "title": "eca 剩的（含子 agent codex 身）",
  "status": "open",
  "flow": "",
  "what": "a2a 的 codex 身沒接、三項實測（帳號端關掉跨 session 傳訊、父對子說話的署名、確認框等人時訊息擠進來）沒做；codex 身回合中收信的研究沒開（11-16 起沒有相關 commit）；live_mail 回合中併信、`context_wrap` 的 `config.window`（從沒跑過 -p 的 agent 要設）隨重建後再驗；fsm「先更新交接檔再壓」待定（要先決定思考中途收不收一般信）；daemon 子行程增減 11-18 晚作廢（現象已沒了）；codex 身沒做的幾項（a2a 實測、回合中收信研究、子 agent 用 codex 身）使用者 11-18 晚選項框「先留著」；併 design-tails-1113 的 eca 子 agent codex 身（使用者 11-13「以後再想辦法處理，不急。」）",
  "next": "",
  "see": [
    "[留底 19](../proto8/thinking/2026-11/17/session-log-瘦身留底/02-第12到20條.md#t19)",
    "[52](../proto8/thinking/2026-11/17/session-log-瘦身留底/07-第49到54條與重建.md#t52)",
    "[53](../proto8/thinking/2026-11/17/session-log-瘦身留底/07-第49到54條與重建.md#t53)",
    "[留底 12](../proto8/thinking/2026-11/17/session-log-瘦身留底/02-第12到20條.md#t12)"
  ],
  "since": "2026-11-17"
}
```

## design-tails-1113

```json
{
  "title": "11-13 前開的設計尾巴（剩四件小的）",
  "status": "open",
  "flow": "",
  "what": "外部 MCP 三項 11-18 晚已驗、compact_reload 11-15 起多次 compact 都照常讀回（整理報告推測已驗），了結；eca 子 agent codex 身併進 eca-rest。剩：P1 `--envs` 改成指 env 檔沒做（文件那半已寫在 `aos-agent ctl add --help`）；team-model 跟 skyrim 那份同步（原本核不到、要家機的 `~/repo/moddings`，現在就在家機）；index 三題（同一節點多處 index 聽誰的、過時、專屬工具長怎樣）等使用者，index_check 11-21 整支重寫（`6c769595d`）後題目要重看；ops-agent：yes/no 時由 hook 接住寄信（使用者說之後再做）",
  "next": "",
  "see": [
    "[改寫前逐字](progress/改寫前-design-tails-1113.md)",
    "[留底 12](../proto8/thinking/2026-11/17/session-log-瘦身留底/02-第12到20條.md#t12)",
    "[留底 01](../proto8/thinking/2026-11/17/session-log-瘦身留底/01-第1到11條.md)",
    "[03](../proto8/thinking/2026-11/17/session-log-瘦身留底/03-第21到34條.md#t21)",
    "[verify-night-1118](../proto8/thinking/2026-11/18/verify-night-1118.md#件-2外部-mcp-沒驗的三項)"
  ],
  "since": "2026-11-17"
}
```

### 改寫前-design-tails-1113.md

````markdown
# design-tails-1113 改寫前的逐字（11-13 前開的設計尾巴），11-22 整理時大半關掉、codex 身併進 eca-rest

← [progress.json](../progress.json)｜[progress 整理-1122](../../proto8/thinking/2026-11/22/progress整理-1122/README.md)

## design-tails-1113：11-13 前開的設計尾巴

（open，since 2026-11-17）

**what**：外部 MCP：CLI 自己接的 server 起來後才壞 aos 看不到（P3）、三項 11-18 晚驗過（verify-night-1118，真 claude haiku＋假 server）：`except`→`--disallowedTools` 有效（那支整支不在清單）、CLI 自接的一起來就退＝stack `stderr.txt` 一行 warning、回合照走，中途死＝腦拿到 `Connection closed`、claude 自己重起 server、aos 看不到，經 aos 的卡住不回＝60 秒收掉行程群、腦照走下一步；P1 `--envs` 改成指 env 檔沒做（文件那半已寫在 `aos-agent ctl add --help`）；ops-agent：yes/no 時由 hook 接住寄信（使用者說之後再做）；index 三題（同一節點多處 index 聽誰的、過時、專屬工具長怎樣；`index_view` 已有）等使用者；eca 子 agent codex 身（使用者 11-13「以後再想辦法處理，不急。」）；team-model 跟 skyrim 那份同步，核不到：要家機的 `~/repo/moddings`；compact_reload 補驗，核不到：要真 Claude Code compact 一次（驗完才補 user/02 那句）（11-18 晚作廢：Codex 兩隻 `gpt-price`／`gpt-soap` 跟盤點對不對得上、ops-agent 索引檢查出廠工具，原本都要公司活樹核，那棵已清掉）
````

## arcagi

```json
{
  "title": "arcagi",
  "status": "暫停",
  "flow": "",
  "what": "等 aos 大修完",
  "next": "",
  "see": [
    "[留底 33](../proto8/thinking/2026-11/17/session-log-瘦身留底/03-第21到34條.md#t33)"
  ],
  "since": "2026-11-17"
}
```

## aos-compile

```json
{
  "title": "編譯與 Python 庫：等使用者親手試（併 aos-pylib、aos-compile-base、aos-gdb-1120）",
  "status": "等使用者",
  "flow": "",
  "what": {
    "$ref": "progress/aos-compile.md"
  },
  "next": "",
  "see": [
    "[第一刀施工紀錄](../proto8/thinking/2026-11/19/aos-compile-庚-第一刀.md)",
    "[第一刀範圍說明](../proto8/thinking/2026-11/19/aos-compile-庚/08-範圍切法.md)",
    "[庚設計稿 README](../proto8/thinking/2026-11/19/aos-compile-庚/README.md)",
    "[11-19 六題裁定](../proto8/thinking/2026-11/19/aos-compile-庚/10-使用者裁定.md)",
    "[11-18 使用者裁定](../proto8/thinking/2026-11/18/aos-compile-1118/07-使用者裁定.md)",
    "[ag 改叫 defs、換成編譯用語、drop／extern、tool.py 旗標](../proto8/thinking/2026-11/19/aos-pylib-1119/07-使用者裁定.md)",
    "[施工紀錄](../proto8/thinking/2026-11/19/aos-pylib-施工.md)",
    "[aos-pylib-1119](../proto8/thinking/2026-11/19/aos-pylib-1119/README.md)",
    "[使用者裁定](../proto8/thinking/2026-11/19/aos-pylib-1119/07-使用者裁定.md)",
    "[README](../proto8/thinking/2026-11/20/aos-compile-base-1120/README.md)",
    "[待裁題](../proto8/thinking/2026-11/20/aos-compile-base-1120/09-C-待裁題.md)",
    "[使用者裁定](../proto8/thinking/2026-11/20/aos-compile-base-1120/10-使用者裁定.md)",
    "[規劃稿 README](../proto8/thinking/2026-11/20/aos-pylib-plan-1120/README.md)",
    "[要帶給使用者的衝突](../proto8/thinking/2026-11/20/aos-pylib-plan-1120/06-對照與衝突.md)",
    "[規劃稿的待裁題](../proto8/thinking/2026-11/20/aos-pylib-plan-1120/08-待裁題.md)",
    "[使用者已答四題](../proto8/thinking/2026-11/20/aos-pylib-plan-1120/12-使用者已答.md)",
    "[第 0 刀紀錄](../proto8/thinking/2026-11/20/aos-pylib-k0-1120.md)",
    "[第 1 刀紀錄](../proto8/thinking/2026-11/20/aos-pylib-k1-1120.md)",
    "[第 2 刀紀錄](../proto8/thinking/2026-11/20/aos-pylib-k2-1120.md)",
    "[第 3 刀紀錄](../proto8/thinking/2026-11/20/aos-pylib-k3-1120.md)",
    "[第 4 刀紀錄](../proto8/thinking/2026-11/20/aos-pylib-k4-1120.md)",
    "[第 5 刀紀錄](../proto8/thinking/2026-11/20/aos-pylib-k5-1120.md)",
    "[kernel 入口紀錄](../proto8/thinking/2026-11/21/aos-pylib-kernel入口-1121.md)",
    "[aos-gdb-問答-1120](../proto8/thinking/2026-11/20/aos-gdb-問答-1120.md)",
    "[aos-gdb-wait-1120](../proto8/thinking/2026-11/20/aos-gdb-wait-1120.md)",
    "[aos-gdb-small-1120](../proto8/thinking/2026-11/20/aos-gdb-small-1120.md)"
  ],
  "since": "2026-11-18"
}
```

### aos-compile.md 內文（$ref）

````markdown
# 編譯與 Python 庫：aos-compile、aos-pylib、aos-compile-base、aos-gdb-1120 四條併成一條，install.py 已跑，只剩使用者親手試與幾個未答的題

← [progress.json](../progress.json)｜[progress 整理-1122](../../proto8/thinking/2026-11/22/progress整理-1122/README.md)

## 11-22 合併後剩的

- 四條的下一步原本都是「使用者點頭跑 install.py 後親手試」；install.py 11-21 起已跑多次（11-22 又跑），前提已滿足，只剩使用者照各紀錄試：編譯（複製骨架、改 agent.py、`python3 agent.py --compile`、ctl add）、Python 庫入口 aos.py 與 a.bp／a.look、gdb 的 wait=／Pending／斷點物件（已經掛著舊名 gdb_1 的 agent 先 `aos-agent hook rm` 再重下）。
- 「工具包靜態／動態連結做成編譯選項」已做（`--compile --static|--dynamic`）。
- 還沒答的：std 留不留在入口頂層、建斷點參數名 `id=`／`tool=`（brain_failed 是 code）、`skip`／`wait_stopped` 名字（aos-pylib）；kernel 入口替使用者做的九個選擇；loop.json 其餘可開放的鍵（max、on_timeout_ms）；C-87 加註那句等點頭（整理報告歸組 4 條文大修）（aos-compile-base）。
- 小尾巴：py/README.md、templates/README.md、py/docs/04 等共用文件要補的字，列在 aos-compile-base 各刀紀錄。
- 同組沒併的：aos-inherit、aos-ns（整理報告第 4 類大方向發想，不動）。

## 併進來的四條（逐字）

### aos-compile：用 Python 寫、編譯成 aos 夾

（等使用者，since 2026-11-18）

**what**：使用者 11-18 晚裁定：庚（一支 agent.py 宣告 SYSTEM／TOOLS／LLM／FSM 編譯成定義夾的 json）先做、己（一頁總覽）後做；除錯以 loop 那層為主。11-19 設計稿與六題裁定（定調「C 與 .o」：重新編譯直接蓋、不記指紋、產出後的 json 照常能改）。11-19 第一刀施工完（線 compile-geng-s1-1119）：py/aos/agent_spec.py、templates/agents/agent-python（agent.py＋編譯產物＋英文 README）、py/tests/test_agent_spec.py，七條驗收在乾淨複本全過；沒動 agent_def、知識庫、現有範本。11-19 寫定義的名字 ag 改叫 defs（線 aos-defs-rename-1119，使用者「就 aos.py.agent.defs 吧」）：agent.py 開頭 from aos.py.agent import defs、其後 defs.main／defs.tool／defs.load…。11-19 換成編譯用語（線 aos-defs-rename2-1119，使用者「要，可以參考那些程式語言的類似的功能的名字」「然後以後也用編譯、重新編譯來說，不要再用生、重生這樣」）：指令 --compile／--dry-run、Python defs.compile／defs.write；編譯產物一字不變。11-19 下午兩個名字照使用者改（線 aos-defs-rename3-1119，選項框「改 defs.drop」「留 defs.load」「改 defs.extern」）：defs.no→defs.drop、defs.by_hand→defs.extern；工具骨架 tool.py 旗標對齊（「開一刀對齊 (Recommended)」）：--compile [位置]／--dry-run、Python tool_spec.write，--tooldef／--metainfo 留著（aos-tools 協定）；編譯產物一字不變。

**next**：使用者：點頭後在 ~/repo/aos/proto8 跑 install.py（會換掉使用中的 bin/lib），照紀錄「使用者怎麼試」複製骨架、改 agent.py、python3 agent.py --compile、ctl add 試用。之後：工具包靜態／動態連結做成編譯選項（線 aos-defs-rename2-1119 第二筆）；第二刀（agent_def check 順手重新編譯）使用者 11-19 劃掉、不做；知識庫最後

### aos-pylib：整套 Python 庫版面（aos.py 入口＋通用代理＋把手）

（等使用者，since 2026-11-19）

**what**：三刀已交（3c4cc4c52 install.py 抄完刪孤兒、ee96fd190 入口 aos.py＋通用代理＋把手、1b1e108cc a.bp／a.look 接上與 a.bp.add.<種類>(...)）。寫定義的叫 defs、在 aos.py.agent.defs（使用者 11-19「就 aos.py.agent.defs 吧」），入口不轉出 ag；std 暫放入口頂層（頂層暫定）。

**next**：等使用者：std 留不留在入口頂層、建斷點參數名 id=／tool=（brain_failed 是 code）、skip／wait_stopped 名字；在要用的那份 proto8 跑 install.py（換活樹）要使用者說。py/README.md 補一段 aos.py 等 aos-defs-rename-1119 交完再做；骨架與測試的 ag.→defs. 歸那條改名線。

### aos-compile-base：編譯的通用底座與 Python 函數直接當工具／hook

（等使用者，since 2026-11-20）

**what**：調查與發想已寫好（只查只寫，沒改程式）：底座五個形狀、函數當工具／hook 四個形狀與一個 repo 外原型；八題待裁。使用者 11-20 選項框答四題：底座做到哪一步「整套是一個程式庫」；函數變成工具或 hook 後產物要不要跟 agent.py 脫鉤「抽出來」；說明與參數從哪來「兩種都收，明寫的贏」；先做哪個「一起，同一套寫法」。11-20 規劃稿已交（線 aos-pylib-plan-1120，只出稿）：程式庫長相（defs.Agent 物件、.dry_run()／.compile(夾)、fn 模組的 @fn.tool／@fn.hook、defs.extern 連結版）、跟已定的逐條對照、施工六刀、Argon 審一次。11-20 使用者選項框答規劃稿待裁四題：第 4 題「新名字 fn」、第 1 題「先不定」、第 6 題「接受，寫進「別濫用」」、第 5 題「先不定」（先照全部報錯）；第 2、3 題只告知、未明確裁；問開工答「兩邊都開工」。第 0 刀已交（線 aos-pylib-k0-1120）：新檔 py/aos/spec_base.py（例外、推名字、旗標殼、寫檔後端含程式檔與連結），agent_spec、tool_spec、tools_def 改用它，兩個骨架的產物與輸出逐 byte 不變。第 1 刀已交（線 aos-pylib-k1-1120）：新模組 fn（py/aos/py/fn.py 只轉出，本體 fn_mark、fn_run）：@fn.tool、@fn.hook、fn.param、fn.fail、fn.block、fn.main；說明取 docstring、型別取註記、參數說明取 Args:，也收明寫的、明寫的贏；工具骨架換成 @fn.tool def add(a: float, b: float)＋fn.main(add)，tools_def 跟著，舊寫法不留、tool_spec 留作內部零件；骨架產物與四個旗標、直接執行的輸出逐 byte 不變；@fn.hook 的回話（None／dict／fn.block 退 10）已能用。11-20 使用者選項框再答：第 2 題「.compile(夾) 寫檔、.dry_run() 只算」、第 3 題「小寫」、開哪幾刀「第 1、2 刀都開」。第 2 刀已交（線 aos-pylib-k2-1120）：defs.Agent(說明, system=, tools=, llm=, fsm=, hooks=…) 物件與 .dry_run()／.compile(夾)、defs.main(物件)、defs.fsm 回的能單獨編譯 fsm.json、defs.load 回物件（欄位小寫、base.pack(...)）；defs.compile／defs.write 拿掉；agent 骨架、教學 04～08、骨架 README 改新寫法；骨架與八隻例子重新編譯的產物與各旗標輸出逐 byte 不變（--help 除外）。11-20 使用者說「開工吧」，第 3 刀已交（線 aos-pylib-k3-1120）：agent.py 裡 @fn.tool／@fn.hook 的函數放進 tools=[…]／hooks=[…]，編譯時抽成定義夾的 fn/<名>.py、寫進 tools.json／hooks.json（新 aos/fn_spec.py、hook 那塊拆成 aos/agent_spec_hooks.py）；函數只能用內建、自己的變數、fn、最上層 import 的模組，其餘 SpecBad（第 5 題「先不定」照設計）；相對路徑從 fn/ 算（第 7 題）；沒用函數的骨架與八隻例子產物逐 byte 不變；假腦實掛：腦叫 add 拿到 5、含 secret 的 ws_write 被攔。第 4 刀第一筆已交（線 aos-pylib-k4-1120）：defs.extern(目標) 換意思＝那一欄編成連結（照字面存、只重做連結、不碰目標）；fsm 只能連同一夾（實測：連到夾外格程式讀錯夾）；defs.load 的底連到夾外照樣交出、夾內接不上；agent_def check 報斷鏈；說明寫明別濫用與會被指令寫穿（第 6 題「接受」）；沒用 extern 的產物逐 byte 不變。第 4 刀第二筆已交：defs.Agent(..., loop=defs.loop(every_ms=N)) 定 loop.json 的 interval_ms（第 8 題「加一個宣告」；只開 every_ms），不給＝300、產物逐 byte 不變；實掛量到間隔約 1000 毫秒。第 5 刀已交（線 aos-pylib-k5-1120）：教學 01～08 照新寫法在乾淨複本＋暫存教學夾、真 daemon、假腦從頭打兩遍，程式沒錯；改了教學五處字（06-1 兩處舊詞 SYSTEM／TOOLS、aos-llm ls 挪到問過腦之後、06-2「衍生還能做的」兩個例子補前提）；C-87 加註字擬好在紀錄裡、沒交進條文檔。11-21 kernel 入口已交（線 top-1121-kdefs，使用者「編譯的kernel入口那塊可以派」、待裁第 9 題「from aos.py.kernel import defs」）：defs.Kernel(說明, knobs=, hooks=, program="kernel"／"kernel_llm", body=defs.loop()／defs.daemon())、defs.main(物件)；編出跟 templates/kernels 手寫夾同樣的 _entry、loop.json／daemon.json、kernel.json、loop_hooks.json、llm 的 interfaces.json；@fn.hook 抽成 fn/<名>.py；骨架 templates/kernels/kernel-python；真站跑一輪、真 daemon 掛一列都驗過

**next**：A2、A3、B4、C1 未問；往程式庫走要先規劃，還沒派線；規劃稿已交、等使用者看衝突六條與待裁十題（只有第 0 刀不依賴任何題；施工另要他點頭）；第 0 刀已交，下一步是第 1 刀（fn，第 4 題已答）與第 2 刀（Agent 物件），都等使用者點頭；第 2 刀前宜再明確問第 2、3 題；活樹要在 repo 跑 install.py 才吃到（要使用者點頭）；第 1 刀已交：第 3 刀（函數進 agent、抽成 fn/<名>.py）等第 2 刀交了才開；py/README.md、templates/README.md、py/docs/04 三份共用文件本線交件時被別線佔著，要加的字在第 1 刀紀錄末節；第 2 刀已交：下一步第 4 刀（extern 連結版）、第 3 刀（函數進 agent，等第 1 刀）；教學 06-1 兩行與 py/docs/04 一列因別線 claim 未改（見第 2 刀紀錄）；活樹要在 repo 跑 install.py 才吃到新寫法（要使用者點頭）；第 3 刀已交：下一步第 4 刀（extern 連結版）；py/docs/01、py/README.md、py/docs/04 要補的字列在第 3 刀紀錄；第 4 刀已交：第二筆 loop= 宣告（第 8 題）同線接著交；之後第 5 刀（教學實跑、條文加註）等使用者；第二筆已交：loop.json 其餘可開放的鍵（max、on_timeout_ms）列在第 4 刀紀錄等使用者看；第 5 刀已交：C-87 加註那句等使用者點頭；hook 兩條線（k2b、k5）交件後教學 06-3、06-1 末節、04 的 loop.json 那幾處要再對一次（列在第 5 刀紀錄）；kernel 入口已交：替使用者做的九個選擇（一個類別用 program= 分兩種、body 預設照 start-api、knobs 不驗等）等使用者看；defs.load／extern／files= 與 endpoint 程式沒做；活樹要 install.py 才吃到

### aos-gdb-1120：aos-gdb：pause 加 wait=、斷點 id 與 add 的回傳（11-20 問答）

（等使用者，since 2026-11-20）

**what**：使用者 11-20 問 a.stop() 是不是阻塞、斷點 id 為什麼是 xxxx_1；只讀快查後選項框答四題：加 wait= 的是「暫停 a.bp.pause()」；不等時「回一個可以查的物件。用is_done()」；id 格式他在 Other 反問「不能純數字，然後搭配id、屬性(hook點種類)嗎？」（頂層的解讀：要純數字 id、種類放屬性，刪了重不重用待確認）；a.bp.add「回物件、帶屬性」。之後又答：resume／step「三個都加」、號碼「不重用」、屬性「每次讀都重新查」、扣在斷點上下 ctl stop「這次不動」。線 aos-gdb-wait-1120 已施工：三個動作 wait=False 回 Pending（is_done()、wait()）；id 純數字不重用；add 回斷點物件；替使用者選了：id="mine" 照留、號碼不能自己挑、觀察者與觸發器同一條數列、Pending 只多 wait()。乾淨複本假腦測試全過。三小題使用者選「Pending 加 cancel(),a.bp.set 也回物件,斷點號碼檔名補零」，線 aos-gdb-small-1120 已施工：cancel() 只是不等、不收回；set 回斷點物件；名字號碼補零到 4 位（gdb_0012）；gdb 測試 66 支全過

**next**：使用者點頭後在要用的 proto8 跑 install.py，照兩份紀錄試；已經掛著舊名 gdb_1 的 agent 先 aos-agent hook rm 再重下
````

## subuid-1119

```json
{
  "title": "子帳號：daemon 認 sub:N（linux-as-hw 乙案）",
  "status": "等使用者",
  "flow": "",
  "what": "daemon 已能把 limits.user 寫 sub:N 的 proc 免 root 換成 subuid（每支一個 user ns、一台 daemon 一個 group、小格 0700＋ACL、清環境、走得到檢查），commit 368719e7a；假 helper 與回歸都過；公司 WSL 的真換身分 11-19 上午已補驗（使用者裝了 uidmap，修了 procs 順序的坑，72bc0c67c），家機沒驗過。",
  "next": "公司 WSL：使用者 11-19 上午已裝 uidmap、家目錄改 751，真機補驗撞到 procs 的坑已修、測試全過（72bc0c67c，紀錄「真機補驗」一節）。家機（11-22 唯讀查）：有 newuidmap、setfacl，家目錄 700、還沒有 g:160000 的 ACL；使用者 11-21 在驗寄件人第 4 題憑直覺選 A `setfacl -m g:160000:x ~`（dcaef7f4d，暫定、要親手跑，頂層不代下）。Q1 正式答案沒有另記。之後的刀：信箱用 aos-share 開、K9 信夾擁有者認寄件人、K18 子 daemon 沿用父 group、清道夫。",
  "see": [
    "[subuid-1119](../proto8/thinking/2026-11/19/subuid-1119.md)",
    "[驗寄件人已答](../proto8/thinking/2026-11/21/驗寄件人-規劃-1121/09-使用者已答.md)"
  ],
  "since": "2026-11-19"
}
```

## aos-ns

```json
{
  "title": "aos 命名空間與標準庫：走 B 資料夾即命名空間",
  "status": "open",
  "flow": "",
  "what": "第一刀做完（線 aos-ns-cut1-1119，11-19）：agent.py 有庫 std（std.pack／std.tool／std.fsm／std.hooks）與 defs.lib(名, 根)；包在編譯時展開成一支支工具寫進 tools.json，別的庫工具帶 庫名_、std 短名，展開後同名又不同、讀不到庫根都報 SpecBad；只改 agent_spec 與骨架、執行期一行沒動、沒搬檔。C-74／C-87 加註已做（線 aos-c74-c87-1119）。11-19 下午補裁：第 6 題明寫路徑（「先明寫，以後有需要再去弄-I。」，-I 不做、不留鉤子）；第 7 題兩種連結都有、做成編譯選項、預設靜態（「或者說，用選項吧，gcc那樣」「預設靜態 (Recommended)」），線 aos-defs-rename2-1119 做完：--compile [--static|--dynamic]、std.pack(名, link=)；要改名的包與 defs.load 的 TOOLS 只能靜態（整支 --dynamic 時 warning、明寫 link=dynamic 時 SpecBad）。",
  "next": "名詞表 std（庫）一列 11-25 已加（kb c31f5ddb1）。std 算 C-74 哪一層仍先留著。之後的刀（std 搬 lib/std 先不搬、agent_def new 收 std/名、defs check 查同名包）沒排。",
  "see": [
    "[第一刀紀錄](../proto8/thinking/2026-11/19/aos-ns-第一刀.md)",
    "[07-使用者裁定](../proto8/thinking/2026-11/19/aos-ns-1119/07-使用者裁定.md)",
    "[設計稿 README](../proto8/thinking/2026-11/19/aos-ns-1119/README.md)"
  ],
  "since": "2026-11-19"
}
```

## aos-inherit

```json
{
  "title": "aos 繼承深挖：定義衍生放哪做",
  "status": "open",
  "flow": "",
  "what": "使用者 11-19 選項框已裁：乙（ag.load，只在 agent.py 重生時衍生）、「繼承」進規範只限生成時（N-70）、長出來的不收回、狀態機每隻一層先不做、出處暫只寫在原始碼。第一刀已交（線 aos-inherit-cut1-1119）：ag.load＋TOOLS／HOOKS／ag.fsm 收底，只動 agent_spec*，執行期沒動；收緊「兩個範本的 hook 組互撞改報錯」待頂層告知使用者。",
  "next": "使用者親手試（紀錄末節步驟）；要不要做讀手寫夾的 ag.from_folder 等使用者說。Argon B4（set-def 後 stack 工具仍疊舊定義）仍是另開的題。 使用者 11-20 問「defs.load，只能指定定義嗎？是否可以指定某個agent的stack？」，頂層答現在只吃另一支 agent.py 後，他說「算了，這個功能之後再說，原始碼的事情就先讓他停在原始碼」→ defs.load 指向 stack 不做、不派線。",
  "see": [
    "[設計稿 README](../proto8/thinking/2026-11/19/aos-inherit-1119/README.md)",
    "[使用者裁定](../proto8/thinking/2026-11/19/aos-inherit-1119/08-使用者裁定.md)",
    "[第一刀紀錄](../proto8/thinking/2026-11/19/aos-inherit-第一刀.md)",
    "[N-70](../proto8/docs/NORMS/10-基礎設施-定義與工作區/12-N-70.md)"
  ],
  "since": "2026-11-19"
}
```

## aos-htop-1119

```json
{
  "title": "aos 版 htop：kernel 的紀錄與分配（發想）",
  "status": "暫停",
  "flow": "",
  "what": "發想做完、已交：現況盤點、兩支 hook 的最小實測、量法與騙法、窗口三方向與原型頁、Argon 審。使用者 11-19 下午選項框答四題：優先管多深「先不定」、自訂 kernel「先不定，讓它自然長」、身分「照舊自報，風險自擔」、耦合度量哪份「由量的人自訂」。",
  "next": "照答案先不往下做，讓它自然長。「排程已經有了＝llm kernel 的排隊」仍是推測，使用者還沒回應，沒有確認。",
  "see": [
    "[README](../proto8/thinking/2026-11/19/aos-htop-1119/README.md)"
  ],
  "since": "2026-11-19"
}
```

## aos-hook-iface

```json
{
  "title": "hook 點的介面：剩看替你做的選擇與 gdb 岔路",
  "status": "open",
  "flow": "",
  "what": "hook 介面各刀、新格式、總文件、gdb 讀宣告都已交；活樹換新格式已做（`62129fe49`），hook_handle.py、hook_flags.py 已刪（`370962554`），fsm-guard 已改 hookeds 格式。使用者 11-21：「剛剛那個hook我覺得OK，畢竟hook體系的唯一約定，就是要在interfaces.json中宣告，有宣告就能用，至於怎麽實作的，就是各家自己的事情。」",
  "next": "使用者 11-25 早（逐字）「11.可以」：02 替使用者做的選擇（能攔的點 hook 失敗＝停、其餘只 warning；after 點退 10 也讓 loop 收工）認可，不用改。剩條文要補的字（05：C-90、N-45、附錄 4…）跟條文大修一起（norms-text），這條等大修時一起收。",
  "see": [
    "[改寫前逐字](progress/改寫前-aos-hook-iface.md)",
    "[README](../proto8/thinking/2026-11/20/aos-hook-iface-1120/README.md)",
    "[待裁題](../proto8/thinking/2026-11/20/aos-hook-iface-1120/08-D-待裁題.md)",
    "[設計與計劃 README](../proto8/thinking/2026-11/20/aos-hook-plan-1120/README.md)",
    "[要帶給使用者的衝突](../proto8/thinking/2026-11/20/aos-hook-plan-1120/07-對照與衝突.md)",
    "[待裁十四題](../proto8/thinking/2026-11/20/aos-hook-plan-1120/10-待裁題.md)",
    "[使用者已答七題](../proto8/thinking/2026-11/20/aos-hook-plan-1120/13-使用者已答.md)",
    "[第 1 刀紀錄](../proto8/thinking/2026-11/20/aos-hook-k1-1120.md)",
    "[第 4 刀紀錄](../proto8/thinking/2026-11/20/aos-hook-k4-1120.md)",
    "[第 8 題紀錄](../proto8/thinking/2026-11/20/aos-hook-drift-1120.md)",
    "[第 2 刀 2a 紀錄](../proto8/thinking/2026-11/20/aos-hook-k2-1120.md)",
    "[第 5 刀 aos-loop 紀錄](../proto8/thinking/2026-11/20/aos-hook-k5-1120.md)",
    "[第 2 刀後半紀錄](../proto8/thinking/2026-11/20/aos-hook-k2b-1120.md)",
    "[第 3 刀紀錄](../proto8/thinking/2026-11/20/aos-hook-k3-1120.md)",
    "[第 5 刀後半紀錄](../proto8/thinking/2026-11/21/aos-hook-k5b-1121.md)",
    "[hook_fire 換 aos-hook fire 紀錄](../proto8/thinking/2026-11/21/aos-hook-fire換-1121.md)",
    "[使用者審宣告格式原話](../proto8/thinking/2026-11/21/hook-points-格式-使用者審-1121.md)",
    "[引入寫法規劃稿](../proto8/thinking/2026-11/21/hook-points-引入寫法-1121/README.md)",
    "[hook 新格式施工紀錄](../proto8/thinking/2026-11/21/hook-新格式施工-1121/README.md)",
    "[hook 總文件紀錄](../proto8/thinking/2026-11/21/hook-總文件-1121.md)",
    "[gdb 參考宣告紀錄](../proto8/thinking/2026-11/21/gdb-參考宣告-1121.md)"
  ],
  "since": "2026-11-20"
}
```

### 改寫前-aos-hook-iface.md

````markdown
# aos-hook-iface 改寫前的逐字（hook 點的介面與耦合，11-20～11-21 各刀施工與使用者原話），11-22 整理時改寫成剩下的事

← [progress.json](../progress.json)｜[progress 整理-1122](../../proto8/thinking/2026-11/22/progress整理-1122/README.md)

## aos-hook-iface：hook 點的介面與耦合

（等使用者，since 2026-11-20）

**what**：調查與發想已寫好（只查只寫，沒改程式）：加一個 hook 點要動的地方、呼叫端與手抄清單的耦合、fsm 與 eca 差異；甲～戊五個形狀；十題待裁；11-20 使用者用選項框答三題：整理到「宣告式＋小函式都做」、管到「任何子程式，含非 Python」、「在 loop 層加通用的點」（他另說「我原本以為你會把hook界面和compile分開來設計」，所以 hook 介面獨立一條線）。設計稿與施工計劃已交（線 aos-hook-plan-1120，只出稿沒改程式）：每個提供者一份 hook_points.json、小庫 aos.hook_point、指令 aos-hook fire、aos-loop 的 before_run／after_run；六條衝突、十四題待裁、施工七刀（第 1、2、4 刀不依賴待裁題）；使用者 11-20 已答七題（方向三題：宣告式＋小函式都做、任何子程式含非 Python、在 loop 層加通用的點；設計四題：能攔、四個點都跟著停、before_run／after_run、不留舊的裝新版時一起重新編譯）。施工第 1 刀已交（線 aos-hook-k1-1120，使用者「兩邊都開工」）：五份宣告檔、小庫 aos.hook_point、兩支測試，只加不改、執行時沒人讀；17 項文件漂移列成已知、沒補。施工第 4 刀已交（線 aos-hook-k4-1120，使用者「先開第 4 刀」）：新指令 aos-hook（fire、points、check），非 Python 的子程式也能發 hook 事件；跑 hook 全交共用引擎、只加不改，沒人叫它、hook_fire 照舊；--agent 只留位置（等第 2 刀）。待裁第 8 題已做（線 aos-hook-drift-1120，使用者選「派線：補文件＋查證」）：17 項文件漂移照程式與宣告補進 06-hook.md、self_hook 說明、知識庫 me/self_hook.json，一致性測試的已知清單清空；eca 等回答時來的 /compact 信實跑確認 before_queue 跑兩次（沒修）。施工第 2 刀的庫那一半（2a）已交（線 aos-hook-k2-1120，使用者「開工吧」）：把手 hook_point.open 與 agent 的 agentlib/agent_hooks.open（take_letter、guard_tool、announce_tools、clock_tick）做好、測好，aos-hook 經把手跑並接上 --agent；呼叫端一支沒換、舊函式留著。第 8 題的 slash 雙過已修（線 aos-hook-drift-1120 第二輪，使用者選「修：只過一次」）：eca 等回答時來的 slash 信先認、不過 hook，留到下一輪過一次；新測試 test_slash_hook_once 守四種情境。施工第 5 刀的 aos-loop 那一半已交（線 aos-hook-k5-1120）：loop.json 多 on_before_run／on_after_run 與兩個 _if 旗標檔（before 退 10＝跳過這一圈）、四個點失敗都收工（使用者「四個點都跟著停」，錯誤行 PointFailed；aos-daemon 起停照舊只 warning）、aos-daemon 不收那四鍵；沒人掛時每圈多花的量不出來。施工第 2 刀的後半已交（線 aos-hook-k2b-1120）：agent-fsm 格程式與 start-api 抄本、aos-eca-turn、aos-mcp、kernel、hook_fire 全部改用 hook 遙控器（包裝與三段重抄拿掉）；apps/hook/lists.py 刪掉（使用者「lists.py可以刪掉」）；agentlib/hooks.py 拆出 hook_clock.py（350→207 行）；全套測試逐夾比對與假腦真 daemon 實跑行為不變（eca 攔信多查 aos-post done 退碼，設計就寫了）。施工第 3 刀已交（線 aos-hook-k3-1120）：agent 的 hook 遙控器與 hooks.fire 改讀定義夾 interfaces.json 的 hook_points（有 hook 沒寫＝HooksBad）；hooks.EVENTS 改由 aos 自己帶的四份宣告算出（只驗事件名與給 gdb，第 6 刀拿掉）；kernel 三個點改讀 kernel/hook_points.json（使用者「一起搬」）；六份有 hooks 的定義與編譯輸出寫 hook_points；掛到不會發的事件照舊不管。施工第 5 刀後半已交（線 top-1121-hook5，11-21 凌晨家機）：範本 loop.json（agent-fsm、agent-python、eca-claude、eca-pi 與兩份抄本）接上 before_run／after_run（aos-hook fire --agent、旗標檔在才跑）；編譯有 hooks 時寫四鍵；旗標由 aos-agent hook add／rm／reset、aos-hook fire after_start、aos-hook check（帶 stack）對（新小庫 aos/hook_flags.py）；procs-kernel 與 perm 抄本接 loop 的四個點，清單在同夾 loop_hooks.json（kernel 程式沒改）；loop_points.json 拿掉 not_fired_yet；hook_fire 照舊沒動。hook_fire 換 aos-hook fire 已交（線 top-1121-hookfire，使用者 11-21「1.可以。2.可以。」）：範本與編譯的 on_start／on_stop 改叫 aos-hook fire -q --agent，py/tools/agent/hook_fire 刪掉；起來就照清單對旗標（k5b 留的那塊自動解決）；舊 loop.json（還指 hook_fire）裝新版後那隻起不來。使用者 11-21 看了 k5b 回報：「剛剛那個hook我覺得OK，畢竟hook體系的唯一約定，就是要在interfaces.json中宣告，有宣告就能用，至於怎麽實作的，就是各家自己的事情。」（逐字記在 hook_fire 換紀錄） 使用者 11-21 審宣告格式（hook-points-格式-使用者審-1121 第 1～5 則）：硬性只要 id 與 input schema、change 改 output schema、其餘鍵想放啥放啥；provider 寫 aos-loop 看不出哪來，要像 #include、兼容指示詞；interfaces.json 的 hook_points 收字串（檔名）、陣列（每項帶 id）、物件（id 當鍵）。引入寫法規劃稿已交（線 top-1121-hpinclude，只出稿沒改程式）：五種候選，建議 $include 鍵、值寫 {"$env": "AOS_HOME", "$path": …}（同 procs-kernel loop.json 與 tools.json $override 的樣子，不改指示詞、不動 C++、動態連結）；查實 block、change、condition、entry_keys 會改變行為，其餘只驗或列給人看，gdb 沒讀宣告；loop 與 agent-fsm 新格式樣本；施工兩刀，排在第 6、7 刀之前；四題待裁、十條衝突（宣告檔不解指示詞是現況就違反 N-45）。 使用者 11-21 定案（新格式、hooks.json／hookeds.json、第四層「庫也極簡」、kernel 甲案）已施工交件（線 top-1121-hooknew）：interfaces.json 最外層 hooks／hookeds（收檔名與指示詞）、宣告只要 input、清單 {名: 格}、handler 工作夾 hookeds/；引擎只叫 handler 交回退出碼與 stdout，攔／改／condition／失敗規矩改由 agent 一家、kernel、compact_hook、gdb_trigger 自己做；intercept／async／on_error、旗標檔、aos-hook points／check、--field*、provider 表拿掉；aos-hook fire 只剩 --list／--def、--stack、--stop-on-nonzero、-q；before_run／after_run 編譯時有人掛才接；kernel_hooks.json／kernel_hookeds.json＋"kernel": {}。 hook 總文件（原第 7 刀）已交（線 top-1121-hookdoc，只動文件與知識庫）：py/aos/apps/hook/docs/ 入口＋七份（一頁看懂、宣告格式、寫 handler、掛 hook、各家的點與規矩、自己發事件、限制與還沒做的）；06-hook、mcp／eca／fork／kernel README、知識庫五頁、docs/zh 教學一頁對齊到程式（queue 點 condition 照收不比、screen_linger 只 warning、mcp／eca 讀的是 hookeds、kernel 的 hook 在 kernel_hookeds.json）。 gdb 從宣告讀（原第 6 刀）照使用者 11-21「4.要做，我覺得可以在gdb啓動時給他選項，跟他說可以參考這份宣告，然後再去做一些事情。」做成啟動選項（線 top-1121-gdbdecl）：aos-gdb --hooks FILE（可重複）／--def-hooks（讀那隻定義 interfaces.json 的 hooks）載入宣告當參考；REPL 裡 hooks 列點與欄位、宣告多的點也能下斷點、主詞照 condition／subject、點名或 py 條件欄位對不上只一行 warning、a.bp.event() 照 input schema 排停下的事件；不給選項照舊；扣住或暫停不從宣告讀（before_run／before_compact 要不要改扣住是岔路，等使用者）。

**next**：使用者：1) 活樹在裝新版前不要起；照 hook-新格式施工-1121/03 的步驟停樹→repo 跑 install.py→換 ann／llm／perm／eca 定義夾的檔→把各 stack 的舊 hooks.json 轉成 hookeds.json、hooks/ 夾改名 hookeds/→hook ls -l 驗過再起；2) 看 02 的替你做的選擇（尤其第 1 條：能攔的點 hook 失敗＝停、其餘只 warning；第 3 條：after 點退 10 也讓 loop 收工）；3) 點頭刪 py/aos/hook_handle.py、hook_flags.py（沒人用）；4) 看條文要補的字（05：C-90、N-45、附錄 4…）；5) 之後：agent-fsm 的壓縮兩點（compact4 施工中）；gdb 讀宣告已做成 aos-gdb --hooks／--def-hooks（要 install.py 才吃到），試用後定岔路：有宣告時 phase before＋block true 的 before_run、before_compact 要不要改成扣住（gdb-參考宣告-1121 第四節）；6) wf/public/tools/fsm-guard 還是舊格式（程式＋README），要不要改
````

## aos-kres

```json
{
  "title": "kernel 的資源基底與排程介面",
  "status": "等使用者",
  "flow": "",
  "what": "發想已寫好（只查只寫，沒改程式）：資源基底九個零件與七處兩種讀法、對照現況、十六條邊緣、repo 外粗化／細化原型、形狀；排程介面核實「骨架本來就有」對一半、先後放進骨架的最小樣子與 llm kernel 搬上去的三個卡點；九題待定。11-20 使用者答了四題：內建給到哪「給位置和格式。當然，這都是可選的，kernel自己可以選擇不給。」、誰判「先不定，各 kernel 自己選」、經驗存哪「先不定」、現在做到哪「把原型接成 hook 試一次」。試跑（線 aos-kres-try-1120，repo 外、假腦）：跑起來了，換規則不用重起，hook 改的優先序這一輪不算數（實測），卡點清單在 09。第 9 題「現在一起搬」已做（線 aos-kllm-round-1120）：骨架 round.py 多一步「誰先」（ordered：驗不過的排最前、其餘交包的 rank），llm kernel 拿掉自己的 order、改給 row／rank；全套逐夾比與假腦真 daemon 實跑排序相同",
  "next": "06-F 九題 11-20 都答完了（d27627766、f23727981；第 4、6 題「先不定」，第 5 題「先不定。但是可以先做寄信問kernel……算是基礎協議吧」，第 8 題「另外一個json吧」，第 9 題「現在一起搬」已做）。還等使用者的：第 5 題的「寄信問 kernel、kernel 框架自動回」要不要派線做（頂層沒確認，不當已點頭）；第 8 題那份 json 叫什麼、放哪（他沒說，沒做）；看理解對不對。「等了多久」骨架不記，見 aos-kllm-round-1120 紀錄",
  "see": [
    "[README](../proto8/thinking/2026-11/20/aos-kres-1120/README.md)",
    "[待定題](../proto8/thinking/2026-11/20/aos-kres-1120/06-F-待定題.md)",
    "[已答](../proto8/thinking/2026-11/20/aos-kres-1120/08-使用者已答.md)",
    "[試跑](../proto8/thinking/2026-11/20/aos-kres-1120/09-接成hook試跑.md)",
    "[aos-htop-1119](../proto8/thinking/2026-11/19/aos-htop-1119/README.md)",
    "[排序搬上骨架](../proto8/thinking/2026-11/20/aos-kllm-round-1120.md)"
  ],
  "since": "2026-11-20"
}
```

## compact-improve

```json
{
  "title": "compact 改進：先清工具輸出、壓完補回走 hook",
  "status": "open",
  "flow": "",
  "what": "第 1 刀（先清舊工具輸出再摘要）、第 4 刀（before_compact／after_compact，調補換都開，規矩在 templates/agent-fsm/compact.py、範本不掛）已交；第 2 刀因照叫不做。11-22 的 compact_reload.sh 指向 notes_path（e5903dc7a）與 eca-claude compact_hook 壓完先讀自己筆記（774fec243）是 subagent 筆記那件，不屬這條的刀",
  "next": "11-25：第 5 刀範例 handler 已交（templates 9178c40793，templates/docs/compact-examples/；知識庫 49d78e025；eca 上兩支 restore 同掛只有排後面那支算數）。剩第 3 刀 aos-agent history clear-tools 派 core（信 01795567755565192304.446829.322025），排在 idle-polling 第 3 刀之後。",
  "see": [
    "[第 4 刀紀錄](../proto8/thinking/2026-11/21/compact-第4刀-1121.md)",
    "[第 1 刀紀錄](../proto8/thinking/2026-11/21/compact-第1刀-1121.md)",
    "[規劃稿 README](../proto8/thinking/2026-11/21/compact-改進規劃-1121/README.md)"
  ],
  "since": "2026-11-20"
}
```

## kb-md-leftovers

```json
{
  "title": "知識庫換 md 後沒跟上的條文",
  "status": "open",
  "flow": "",
  "what": "待改（使用者 11-21 夜「先記下來，之後改」）：N-62、N-69、C-42 續、wf/workflows/tidy/README.md 第 4 條、wf/public/整理與拆檔.md、proto8/docs/ 裡 2 處舊知識庫路徑；都是拿不準沒動的，改之前先對照規劃夾 18、19",
  "next": "",
  "see": [
    "[規劃夾 18](../proto8/thinking/2026-11/21/知識庫-骨架加md-規劃-1121/18-第五段-aos五頁與repo規矩.md)",
    "[規劃夾 19](../proto8/thinking/2026-11/21/知識庫-骨架加md-規劃-1121/19-repo規矩六處-改前改後.md)",
    "[使用者原話 15](../proto8/thinking/2026-11/21/知識庫-骨架加md-規劃-1121/15-使用者原話-續四.md)"
  ],
  "since": "2026-11-21"
}
```

## waiting-1121

```json
{
  "title": "11-21 已念給使用者、還沒答的幾題（從 HANDOFF 搬來，session 關前收工整理）",
  "status": "等使用者",
  "flow": "",
  "what": "HANDOFF 11-21 深夜那條「等他說的」「他還在想的」裡，progress 原本沒有的：1. API agent（agent-fsm）要不要也認 /status、/usage、/exit；2. 新 index_check 他說過「之後要看看」；3. 知識庫換形狀比較醜的頁 wf/source/block-3.md、block-4.md；4. kernel 攔截 daemon 存取（他給了原則「只防走規矩的存取…真的要硬防，那就要多依賴linux的權限體系」，還在想）；5. 驗寄件人規劃：他答 1D、2C、3C、4A，要自己開沙箱試，頂層沒派施工，另五題沒念；6. 權限零件說明頁（桌面 aos-權限零件-1121/）給他看；7. 前端大修盤點 14 項沒念；8. 更早等他的：gpt 包預設走 /v1/responses、self history set 收不收 -n（eca 三包要不要瘦：使用者 11-22「是，就是這個。」，eca-claude 拿掉 events／def／jsonx，a7779de17，已了）。不催",
  "next": "11-25：第 1 題 /status /usage /exit 已做（templates d64aec3c0，/exit＝stop；知識庫 10a3456ec；已裝），start-eca compact_hook 借的已做（0b53cb6315）。第 7 題前端大修「前端大修之後再說」；驗寄件人那批「我現在沒空」。其餘不催。",
  "see": [
    "[HANDOFF](HANDOFF.md)",
    "[api-agent-clear-1121](../proto8/thinking/2026-11/21/api-agent-clear-1121.md)",
    "[10-index_check](../proto8/thinking/2026-11/21/知識庫-骨架加md-規劃-1121/10-index_check.md)",
    "[16-wf庫換形狀](../proto8/thinking/2026-11/21/知識庫-骨架加md-規劃-1121/16-第四段-wf庫換形狀.md)",
    "[kernel-攔截daemon存取-1121](../proto8/thinking/2026-11/21/kernel-攔截daemon存取-1121/README.md)",
    "[驗寄件人-規劃-1121](../proto8/thinking/2026-11/21/驗寄件人-規劃-1121/README.md)",
    "[權限零件說明頁-1121](../proto8/thinking/2026-11/21/權限零件說明頁-1121.md)",
    "[frontend-備妥-1121](../proto8/thinking/2026-11/21/frontend-備妥-1121.md)",
    "[self-history-range-1121](../proto8/thinking/2026-11/21/self-history-range-1121.md)",
    "[eca-reasoning-effort-1121](../proto8/thinking/2026-11/21/eca-reasoning-effort-1121.md)"
  ],
  "since": "2026-11-21"
}
```

## aos-user-home

```json
{
  "title": "aos-user 剩的：重起全景頁、user_send／user_verify 的舊找法與說明、使用者自己試用公告與逐題留言",
  "status": "等使用者",
  "flow": "",
  "what": "11-22 aos-user 已搬進 `proto8/frontend/aos-user/`，`proto8/frontend/bin/aos-user` 連過去（線 aos-user-home-1122-build；使用者四題都選 a：tick 先不裝、systemd 不碰、專區每台一份、不跟 wf/user 對接）。剩這幾件：① 使用者重起全景頁（關掉 pid 9460 那個分頁，開新殼先 `command -v aos-user` 要看到 `~/repo/aos/proto8/frontend/bin/aos-user`，再 `AOS_DAEMON=~/repo/aos/.stack aos-frontend serve`（11-23 起資料夾改名 `.stack`）），重起前「要決定」欄還是空的；② 公司那台 WSL：11-23 建好並走通（`aos-user init`；eca-aos 寄了第一封 decide、使用者用 `aos-user answer` 回、`aos-user verify` 印 `ok: matches`）；tick 的 timer 使用者 11-23 專區答不裝；全景頁在這台沒起；③ `proto8/py/tools/agent/user_send`、`user_verify` 的找法拿掉 `$AOS_WS/tools/aos-user/aos-user` 那條（只留 `$AOS_USER_TOOL`、PATH，註解、usage、測試跟著改），要跑 `install.py`，等下次有人跑時一起做；不做也不影響功能；④ 沒收過信的 agent 寄專區報 `MailboxMissing`：11-23 改好（`1ec57ee19`，`send` 自己建寄件人的 `mailbox/`），知識庫與 `wf/public` 已補；真的 agent 在活樹上還沒驗；⑤ 11-23 加了逐題留言與公告（`d44091256`；`answer` 收 `q3:a:留言`、`q3:一段話`，`aos-user announce`），剩：全景頁 `aos-frontend` 的 `do_answer` 只送 `id:key`、不能逐題留言；專區網頁的留言格與公告卡沒用瀏覽器看過；`proto8/py/tools/agent/user_send/_tooldef.json` 的說明還寫 `answers = [{id, answer, differs}]`、少了 `comment`（跟第 ③ 件一樣要跑 `install.py`，歸核心程式位子）；公司 WSL 真專區的 `door.json` 11-23 已刷新成新樣板（使用者「1.幫我刷新」）；`aos-user --help` 的 `made if your stack has none yet` 措辭不精確（stack 夾不在時不建）；agent 不會自己察覺使用者不在（定時 hook 沒做）",
  "next": "",
  "see": [
    "[aos-user 新家規劃](../proto8/thinking/2026-11/22/aos-user新家-1122/README.md)",
    "[施工步驟 5、8](../proto8/thinking/2026-11/22/aos-user新家-1122/03-推薦與施工步驟.md)"
  ],
  "since": "2026-11-22"
}
```

## sol-high-pack

```json
{
  "title": "端點包 sol-high 對不上：kits 寫 sol-high，llm kernel 範本 11-21 起是 sol 加 reasoning_effort",
  "status": "open",
  "flow": "",
  "what": "公司機 11-23 為了對上配給包 kits，在 ~/aos-home/llm 多加了一包 sol-high，repo 沒改。要嘛 kits 改用 sol、要嘛範本補回 sol-high，還沒人定",
  "next": "",
  "see": [
    "[公司WSL重建與stack改名-1123](../proto8/thinking/2026-11/23/公司WSL重建與stack改名-1123.md)"
  ],
  "since": "2026-11-23"
}
```

## mine-arena-dir-1123

```json
{
  "title": "mine_arena 六題的方向（使用者 11-23 晚定）＋回它一封 DONE",
  "status": "open",
  "flow": "",
  "what": "使用者 11-23 晚在家機跟 main 談：隔離等級「甲，先只防失誤」（不做抗惡意）；main 照這一級推薦六題怎麼排，他答「可以」。定案：⑤ 做——知識庫寫明 aos 只承諾防失誤、不是隔離（歸 kb）；① 做——驗證過的最小定義範本（唯讀分析、限定路徑寫入）加「工具有沒有漏包」的檢查（歸 templates＋core）；③ 只做回報那半——有效限制、peak、OOM 看得到，鎖／排隊等准入先不做（歸 core）；② 做、排在 ①③ 後——工具死掉時 scope 收乾淨才放資源（歸 core）；④ 不由 aos 做——mine_arena 自己的場景，它們跑通可收成範例；⑥ 寄件人驗證與代辦授權先不做（屬抗惡意）、工具版本識別之後再說。排在 templates 三分切換之後。\n要回 mine_arena/main 的 DONE（它在公司那台，回信寄 /home/guanyu/aos-home/.stack/procs/mine_arena/procs/main/mailbox，in_reply_to＝第二封信 01795414583613126499.1008727.2256547）大意：使用者定了 aos 的隔離只承諾防失誤、不做抗惡意；六題：⑤ 知識庫會寫明這一級；① 會做最小定義範本與漏包檢查；③ 先做可觀測（有效限制、peak、OOM），准入（鎖、排隊）暫不做，你們的 flock＋systemd-run 繼續用；② 之後做；④ 不由 aos 做，你們跑通的配置歡迎交回當範例；⑥ 寄件人驗證、代辦授權不做，工具版本識別之後再說。上層約束下屬照你們回顧的結論走（專用最小定義、工具包 sandbox），是防失誤、不是隔離。",
  "next": "DONE 已寄 mine_arena/main（11-24 08:5x，信 01795481183127695991.255847.193426）。三分切換完後派位子：kb 寫 ⑤（cf17b55e2 已改 rules.md、kits.md，看還缺什麼）、templates＋core 做 ①、core 做 ③ 回報半、再 ②",
  "see": [
    "[eca-aos 筆記 mine_arena 兩封信](ws/eca-aos/notes.md)"
  ],
  "since": "2026-11-23"
}
```

## idle-polling

```json
{
  "title": "開發重點：閒置的 agent 照樣每圈起行程、吃 CPU（使用者 11-24 定為接下來一段時間的開發重點）",
  "status": "open",
  "flow": "",
  "what": "使用者 11-24（逐字）：「先記下來，這會是以後一段時間的我們的開發重點。」起因 eca_main 11-24 回報（信 01795484557450263667.853643.518765、補充 01795484607007336637.861953.523507）：8 核 load 16～17、閒置 3%（us 78% sy 18%），每秒約 200 個新 PID，沒有大戶、全是短命 python3；記憶體不緊。現況（11-24 只讀查證）：agent-fsm 每圈（loop.json interval 300ms）起 aos-fsm＋一支 python3，閒著停在 idle 格也照起（templates/agent-fsm/fsm.json）；eca 每圈起一支 aos-eca-turn（知識庫 me/self_hook.md 寫「about three a second, also with an empty queue」）；aos-loop 不接 poke（cpp/aos-daemon/docs/04、cpp/aos-loop/README）、沒有退避、信到不叫醒（mail_notify 每分鐘查）；thinking／docs 沒有常駐 Python 的討論，只有 11-05 edge-round2 記過閒著 82% CPU、當時只寫文件。現成的設定手段：loop.json interval_ms 拉長（重起生效、wait 格跟著慢）、ctl.json interval_ms 執行中改（沒指令包裝）、ctl pause／sleep（不收信或不會被叫醒）。候選方向（方向由使用者定，還沒定）：aos-loop 依回碼退避；aos-loop 接 poke、信寄進 queue 時叫醒收件那隻（cpp/aos-loop/src/engine/loop.cpp 已有 wake 掛鉤）；aos-fsm 格加「資料夾空就不起行程」的前置判斷；常駐 Python 格；aos-agent ctl 加改 interval 的指令；知識庫與 troubleshooting 寫每圈成本。 範圍（使用者 11-24 逐字）：「然後不停起python這件事，除去一些常用通用的aos基礎東西之外，那就是使用者要自己管理的。」＝aos 只負責基礎共用的部分（loop、閒置閘、範本格等）不空起行程；使用者自己加的工具與格起多少行程由使用者管。",
  "next": "11-25：第 0 刀 5e79d6f0b（.pyc；起動 CPU 約減半；常備量法 py/scripts/idle_cost.py）、第 1 刀 c2eb8f3fe（aos-loop／daemon 認 gate；閘壞＝照跑，eca-aos 照第 4 題推薦定）已交已裝；量到閒置總核數沒降（4.70→4.86：一拍變短就拍更勤），要第 3 刀掛閘才降。條文 NORMS/04 與知識庫 9c806049f。core 在做第 2 刀 aos-idle（信 01795571361585507560.1015252.682629），第 3 刀範本掛 gate 前先回 PROGRESS 等 eca-aos 一句；裝後用 idle_cost.py 量 60 秒對比 ~/.aos/scratch/idle-1125/base-0、after-0。**使用者 11-25 下午：做到第 3 刀就停，第 4～6 刀不做**（新介面改在 proto9 做；已寄 core 01795589579494576790.3904103.2492590）。",
  "see": [
    "[eca-aos 筆記](ws/eca-aos/notes.md)"
  ],
  "since": "2026-11-24"
}
```

## ops-feedback-1124

```json
{
  "title": "guanyu/ops 11-24 來信：用 aos 兩天的意見（fsm 腦失敗 cooldown、BLOCKED 信措辭、say 帶來源、收尾忘回信、aos-agent state、WSL_INTEROP、cli.json 的 mcpServers）",
  "status": "open",
  "flow": "",
  "what": "信 01795485983983422703.1049418.653198（留底在 eca-aos stack 的 mailbox/archive/），回信寄 /home/guanyu/aos-home/.stack/procs/guanyu/procs/ops/mailbox；它說讀過就好，採用哪條或覺得第 1、2 條不該改時回 DONE。建議改：① fsm 腦連不上端點時 cooldown 最長 900 秒、端點恢復也不提早接回（11-24 等了 32 分鐘；依據 templates/agent-fsm/wait.py、py/aos/agentlib/cooldown.py）——選項：connect refused／timeout 的上限低一點、cooldown 中便宜地探端點、給上層「立刻重試」動作；目前只有 subagent llm set 會清 cooldown（它沒實測）。② brain_notify 的 BLOCKED 信寫「no action is needed」，端點沒在聽時其實要人處理，建議改措辭並附下次重試時刻。③ say 進對方 history 看不出是誰說的（下屬寫成「依使用者要求」），建議帶「[say from X]」。④ fsm 做完常忘了寄回信，建議範本 system 或狀態機收尾時檢查「有 REQUEST 沒回」提醒一次。⑤ aos-agent 沒有 state 子命令（CommandUnknown）。坑：⑥ WSL_INTEROP（同 eca_main 第 6 點）：值寫進 .env 沒用（殼已 export 的優先），subagent add 用 envs 傳才有效；叫 .exe 卡 10 秒報 UtilAcceptVsock accept4 failed 110；紀錄 /mnt/c/code/guanyu/ops-notes/wf/workflows/common/ssh-and-shell.md。⑦ aos 起的 Claude Code 帶不到 ~/.claude.json 專案層的 mcpServers（因為 --setting-sources？要查），要寫進定義的 cli.json。分享的做法：邏輯寫成 script、再包薄 aos 工具給 fsm，eca 用 Bash 跑同一支（ops-notes/wf/org/tools/）；派遣工的累積放 repo 不放 stack（角色卡、筆記、接班單；ops-notes/wf/org/README.md、mount.md、letters.md）；檢討 ops-notes/ops-artifacts/20261124-org-review/report.md（21 KB，第二、六節）。",
  "next": "全部採用。已做且已 install.py（第八次，11-24 13:4x）：① ctl retry（80d2ee043）；② BLOCKED 措辭＋重試時刻（57baee653）；③ say 帶 [say from 名字]（7ebe15b7e）；⑤ aos-agent state（cfa726273）；⑥ 文件（2d262f921、6f7f32352、cb24a25948）；⑦ claude_mcp（a7f58e07a）；④ 範本 system 文字（e90cd00d6，kb 5ab0b0e8a）。已回 ops DONE 兩封（01795493911376516835.2034324.1389013、01795499188394472285.2799745.1911761）。剩：kb 寫 ②③⑤（已派）；④ 狀態機收尾提醒（設計 wf/ws/eca-aos/eca-aos-templates/reply-check-提案.md）三分切完後派 core。冷卻階梯 30～1800 秒本身沒改，併進 idle-polling 看。",
  "see": [
    "[eca-aos 筆記](ws/eca-aos/notes.md)"
  ],
  "since": "2026-11-24"
}
```

## arena-feedback-1124

```json
{
  "title": "mine_arena/main 11-24 來信：arena_cheater 累積的 aos 使用意見（權限、mem_mb、資源鎖、fsm 看圖、board_set StackMissing、apply_patch、經驗）",
  "status": "open",
  "flow": "",
  "what": "信 01795498128253917265.2624668.1805747，回信寄 /home/guanyu/aos-home/.stack/procs/mine_arena/procs/main/mailbox；全文 /mnt/c/code/mine/arena_cheater/wf/notes/investigations/aos-feedback.md（4.8 KB）。① read 類工具跨 daemon 讀得到別人 stack／信箱；edit／write 不能在定義設允許的路徑前綴（使用者對它們說只需防失誤；隔離等級甲＝防失誤，路徑前綴屬防失誤）。② limits.mem_mb 是 RLIMIT_AS，Node／V8 EAGAIN（subagent 工具說明已寫，另有 mem_total_mb＝cgroup；它們用 systemd scope MemoryMax）。③ 沒有跨 agent 的資源鎖／「等資源、輪到才叫醒」（使用者先前定資源只做可觀測、准入不做；此條是新的叫醒面，與 idle-polling 的叫醒可一起想）。④ agent-fsm 沒有看圖工具（qa 截得到圖看不到）。⑤ subagent 開的下屬 board_set 回 StackMissing（aos-comm 認 $AOS_STACK；可能跟 b914c016f 修的 subagent 無 AOS_DAEMON 回歸同源，待查）。⑥ sol 模型常先找 apply_patch。⑦ 經驗：固定程序做工具、判斷才給 agent；唯讀下屬好用；「低風險照判斷做、回信附理由」減少卡住；階段交界讀信。 11-24 下午使用者問 linux proc 與 aos proc 的差別、aos kernel 能不能管 linux proc（逐字）：「既然都直接就是/proc/aaa了，那它本身就是linux proc了，我會開始想，他和aos proc的差別在哪。就是說，linux proc他自己本身會儲存自己吃了多少cpu/mem嗎？還會儲存哪些東西呢？然後我們aos的kernel...是不是可以直接用來管理linux proc呢？」。我答：/proc/<pid> 是核心現算、行程死就沒、pid 會回收；aos proc＝長期身分底下一串來去的行程，Linux 對應物是 cgroup（cpu.stat、memory.peak、pids.current 跨行程累計）；aos kernel 適合做准入＋代跑（起在 systemd scope、設 memory.max／cpu.max／pids.max）＋記帳＋生命週期，就是資源鎖發想推薦的代跑式資源 kernel。這台 user systemd 委派 cpu memory pids。使用者（逐字）：「先記下來，三分切完再看那五題」。",
  "next": "已回 main DONE（01795498205740864152.2637896.1813496）。使用者 11-24（逐字）：「權限這塊可以先記錄下來，之後可以來做。跨agent的資源鎖這塊，可以往kernel那邊想想。fsm看圖的工具確實要做，排進日程吧。5.這個你可以派fsm去查。6.沒事。」→ ① 權限（edit／write 定義裡設允許的路徑前綴、read 跨 daemon）：記著，之後做，還沒排。③ 資源鎖往 kernel 想：派 fable 寫發想 proto8/thinking/2026-11/24/跨agent資源鎖-kernel-1124/（不 commit，回來我看、日索引 day_upsert）。④ fsm 看圖工具：要做，排在三分切完之後（要動 fsm 腦送圖給 llm kernel 的訊息格式，格程式明早搬家），歸 core。⑤ 已修：打雜工 eca-aos-sol-3 查明（報告 wf/ws/eca-aos/temp/eca-aos-sol-3/report.md：comm own_root 只認 mailbox/ 已建），core 033671bc0 多認 stderr.txt，第九次 install.py，已回 main。③ 發想 28ddf25d3 五題等使用者。⑥ 不做。有結論再回 main。",
  "see": [
    "[eca-aos 筆記](ws/eca-aos/notes.md)"
  ],
  "since": "2026-11-24"
}
```

## fs-tmpfs-1124

```json
{
  "title": "短期目標：樹（.stack）放記憶體（tmpfs），定期同步回硬碟",
  "status": "open",
  "flow": "",
  "what": "使用者 11-24（逐字）：「我原本就打算讓現有的這套樹，放到/tmp上，也就是記憶體內，確保效能，然後可能每隔一段時間，比如關機前，再去把它cp到硬碟內。並且還可以配合git，比如.git就放在硬碟。」後來補：「或許短期目標會是我說的，把東西放/tmp，定期同步到硬碟。」原則（逐字）：「我會希望aos就是依靠檔案系統，那這個檔案系統，不管是硬碟、/tmp，還是fuse，都可以撐著。」事實（11-24 查）：這台 /tmp 已是 tmpfs（2G）；兩棵 .stack 約 34M＋13M；aos 的原子寫入會 fsync（cpp/aos-util/src/files.cpp、cpp/aos-json/src/doc/file.cpp、py/aos/ws.py 等），tmpfs 上 fsync 近乎免費＝寫入有感，讀取 ext4 已有頁快取、差不多；閒置 CPU 是起行程的成本，tmpfs 不解（歸 idle-polling）。要注意：表與 on_clock.json 記絕對路徑——在相對路徑做好之前，tmpfs 要掛在原路徑上（不要 symlink，有程式會解開記真路徑）；只在關機前存會被 wsl --shutdown／更新／當機吃掉，要每幾分鐘 rsync、關機前停樹再存一次；開機先抄回再起 daemon。 11-25 量測（Claude Code 子 agent，報告 wf/ws/eca-aos/temp/bench-tmpfs-1125.md；機器負載 14～26，比例跳動大）：Python 寫＋fsync＋改名 ext4 約 8 ms、tmpfs 約 0.02 ms；aos-json set 中位數 ext4 11～17 ms、tmpfs 1.9～6.7 ms；aos-post send ext4 9.6～19 ms、tmpfs 1.9～7.6 ms；agent 真正走的 aos-mailbox send（先起 Python）ext4 148～158 ms、tmpfs 113～118 ms（1.25～1.4 倍）；唯讀 aos-json get 沒差。結論：tmpfs 省的是每次等 fsync 約 10 ms，不是 CPU；閒置 CPU 在起行程，歸 idle-polling。",
  "next": "數字給使用者看了，要不要掛 tmpfs 等使用者說；掛的話要等相對路徑／proc 介面定（目前要掛在原路徑上）。",
  "see": [
    "[eca-aos 筆記](ws/eca-aos/notes.md)"
  ],
  "since": "2026-11-24"
}
```

## relative-paths-1124

```json
{
  "title": "日程：aos 盡量都用相對路徑（樹搬到哪個檔案系統、哪個路徑都撐得住）",
  "status": "暫停",
  "flow": "",
  "what": "使用者 11-24（逐字）：「路徑這塊，我其實會希望盡量都用相對路徑，這塊紀錄進日程吧」。現況：daemon 的表（procs_state.json 的 def／stack／ws）、各 agent 的 on_clock.json、notes_path 以外的不少設定記的是絕對路徑（三分的盤點裡活樹 13 列的 def 都是 $AOS_HOME/templates/... 或展開後的絕對路徑）；樹一搬（換機、放 tmpfs、改路徑）就要改表。還沒盤點哪些檔、哪些程式寫絕對路徑。 11-25 只讀盤點（打雜工 sol-4，報告 wf/ws/eca-aos/temp/eca-aos-sol-4/report-relpaths.md）：daemon 表的 def／stack／ws／exec 存檔已相對 daemon stack、命令列顯示時才展開；notes_path、CLI 的 ws／stack 標記已相對；還存絕對的有父 daemon 狀態、鐘與事件 hook 的內容、eca 抄下的 env／MCP 設定、部分 exec 的 argv／envs。三方案：1 只補剩的、2 具名錨點（AOS_HOME／AOS_DAEMON／AOS_WS）、3 整棵一個根。使用者 11-25（逐字）：「我希望是用具名錨點，一個最重要最根本的錨點就是離自己最近的頭上的那個daemon的stack。沒有的話那你就是root daemon，你是特殊存在。」＝選方案 2；最根本的錨點是「往上最近的 daemon stack」，找不到的就是 root daemon（特殊）。",
  "next": "施工規劃先不寫。使用者 11-25（逐字）：「先不寫。因為整個aos體系可能會有大改動。就是以昨天講的那些為基礎，現有的aos-loop/daemon等實作都會變成普通實作，我們會規劃一套基於p9介面的aos proc介面，能支援這套的就是aos proc，這套介面昨天是說都用json。不過我可能會稍微改一下，改成部分用json」。等 aos proc 介面（proc-interface-spec、aos-goals-1124）定了，錨點規則跟著那套介面一起定。",
  "see": [
    "[eca-aos 筆記](ws/eca-aos/notes.md)"
  ],
  "since": "2026-11-24"
}
```

## eca-bg-mail-1124

```json
{
  "title": "mine_arena/main 回報：開著 Claude Code 背景 Bash（sleep）時 new_mail 叫不醒 eca",
  "status": "open",
  "flow": "",
  "what": "信 01795507349728125121.4089102.2727893（11-24 16:02，使用者叫它寄的）：13:29 開 background sleep 7000 後回合結束，13:30～13:54 七封信、15:28～15:39 六封信都沒叫醒，直到背景任務結束或被 kill、task-notification 進來才醒，信延遲最多約 2 小時。它的推測（未證實）：有背景任務時 aos-eca-turn 當成忙、new_mail 被延後。建議：背景任務時照送或看得到延後狀態；eca 說明寫別用背景 sleep 排程；原生定時喚醒（已有 clock_register，範本沒帶）。另：kb 收到一次過期的「main 有 2 封新信」通知。我的對照：開 Agent 背景子 agent 時 new_mail 照進（11-24 16:0x 收這封時就是），可能只有 Bash run_in_background 中招（一次觀察）。回了 PROGRESS（01795507401051055371.4095392.2733027）：先用 clock_register、原因三分後查。 使用者補（逐字）：「喔，那是因為我用aos-agent open，開了claude code cli。不然平常沒open的時候都是-p方式跑的。」＝出事的是 open 的互動畫面（新信走 cross-session message 送進畫面）；平常沒 open 是 -p 一輪一支。我也是 open 的互動畫面，開著 Agent 背景時照收得到。",
  "next": "三分切完派 core 查：open 互動畫面下，Claude Code 有背景 Bash 時 cross-session 的新信通知為什麼沒送進來（對照 Agent 背景照收）；-p 模式下背景 Bash 會不會讓 claude -p 不結束、一輪卡住；過期通知。修＋eca 說明（kb）；回 main DONE。",
  "see": [
    "[eca-aos 筆記](ws/eca-aos/notes.md)"
  ],
  "since": "2026-11-24"
}
```

## narr-amber-fb-1124

```json
{
  "title": "narr-amber 11-24 回報的 listen 三件：已修（aos-mcp 同時跑、listen 認信、observed 記 effort），剩真 session 端到端驗",
  "status": "open",
  "flow": "",
  "what": "來信 01795526176029391454.609206.866758（使用者同意轉來；原件在對方 repo 的 wf/project/aos-feedback.md）。① AOS_LLM_KERNEL 錯值：同 repo-vc 那件，家機根 11-24 19:05 重起後已對，不用再帶 envs。② main 對下屬 subagent listen（timeout 280／600 秒）時，同時叫的 subagent state、mailbox_read 都等到 listen 結束才回（被 Claude Code 移到背景）——疑 aos-mcp 一次只處理一個呼叫；另 listen 指定 letter 時，下屬回的 BLOCKED 信（in_reply_to 相同）不算回答，只有最後的純文字才算，約 10 分鐘看不到 BLOCKED。建議：MCP 呼叫不互相排隊；listen 把同 in_reply_to 的信也當回覆或至少報有新信。③ fsm 的 observed／think 記的 model 是 pack 固定名（luna 顯示 chatgpt-gpt-6-luna-low），信封 effort 是 medium、ledger 也記 medium，容易誤讀成沒生效；建議 observed 加記實際 effort。②③ 歸 core。",
  "next": "使用者「做，盡量做」→ 家機 core 交 aa8bd9cef（aos-mcp tools/call 各一條執行緒）、bc8938198（listen／ask --mailbox；subagent 帳加 flock、parallel true）、255d6da30（observed think 記 reasoning_effort）；kb 交 37a101e9a（mcp.md、talk_settings、subagent.md、me.md）、e7a73061f（N-43 續種類表加 listen）。repo 已 install.py。剩：已在跑的 session 要重開才吃新 aos-mcp；下次 main 或位子重開後實地試一次「listen 等著時叫 mailbox_peek」，過了就刪這條。並發 add 搶配額的鎖沒有可靠測試。",
  "see": [],
  "since": "2026-11-24"
}
```

## aos-goals-1124

```json
{
  "title": "聊 aos 的整體目標（使用者 11-24 晚口述六層；聊想法，不是派工）",
  "status": "等使用者",
  "flow": "",
  "what": "使用者口述六層目標，家機 main 派 opus 帶 sonnet 蒐集 repo 現況與差距後給了第一輪反饋。三題等他：① aos proc 的界面要不要先寫成一頁規格 ② 九軸要定稿還是維持隨便填 ③ kernel 要不要拿一個非 LLM 的資源（commit 的隊或 arena 的 Node 鎖）實測一次。他自己留著沒說的：agent 設計的缺點、生長式開發、再更往後。",
  "next": "等使用者回來接著談；方向他定，沒說做之前不開工。",
  "see": [
    "[入口](../proto8/thinking/2026-11/24/aos的目標-1124/README.md)"
  ],
  "since": "2026-11-24"
}
```

## refactor-tidy-inventory

```json
{
  "title": "重構與 tidy 盤點剩的：thinking 11-13 起先提取再精簡（Q1）",
  "status": "open",
  "flow": "tidy",
  "what": "九題與追加三題都已交；code-tidy-1118 做完的已交 `43a07ea85`，它列的七題使用者 11-18 晚已裁、線 wrap-1118 做完。剩：thinking 11-13 起先提取再精簡（Q1）。拆 aos-frontend 併進 overview-page（前端大修）",
  "next": "",
  "see": [
    "[盤點](workflows/tidy/reports/2026-11-17-重構與tidy盤點.md)",
    "[11-18 晚裁定](../proto8/thinking/2026-11/17/cpp-py-改名/08-要裁的題.md#11-18-施工當天的題選項框逐字)"
  ],
  "since": "2026-11-17"
}
```

## 沒有條目的兩份

### prompt-cost-cache.md

````markdown
# prompt-cost-cache：agent-fsm 每輪問模型的輸入成本；aos 這側能修的都修完了，剩 B～E 四個方案等使用者定

← [progress.json](../progress.json)｜[progress 整理-1122](../../proto8/thinking/2026-11/22/progress整理-1122/README.md)

## 11-22 傍晚的現況（線 progress-1122-sweep 對 commit 補的）

- 重量過了（`907ddecc9`，線 prompt-cost-1122）：「九成六是工具說明、快取沒命中」是 11-20 的舊數字。今天 HEAD 的起手 ann 問一句話約 6,225 token（工具 4,199、instructions 2,011、對話 15）；前綴每輪逐字穩定，aos 這側沒有不改行為就能修的快取問題；沒中的大頭是上游偶發整段沒中（約 18% 的後續輪）。
- 選項 A（讓上游拿到快取鍵）實驗過，無效，aos 改動不交、正式 LiteLLM 不用套 patch（`22501d7af`，線 prompt-cache-key-1122）。
- 原本 next 寫的「等別線交了補」兩件，11-21 已做：self_llm 說明含 reasoning_effort、範本文件改成 36 支（`949925842`，線 top-1121-chore）。
- 原本 next 寫的「使用者跑 install.py、把 ann 的 tools.json 與 system.txt 抄到 `~/aos-home/agents/ann`」不用做了：install.py 11-21 起跑過多次；11-22 搬家時舊樹的 ann 照使用者「舊樹的不搬」沒搬進 `_stack`（[工作區與stack-1122](../../proto8/thinking/2026-11/22/工作區與stack-1122/README.md)），`~/aos-home` 往後只裝 llm kernel。範本 `templates/starts/start-api` 的 ann 已是新版，用它起的新樹就吃得到。
- 剩：B（縮短 LiteLLM 自動加的 codex 指示）、C（再縮預設工具）、D（自加的工具排最後，推薦不做）、E（都不做）要使用者定，見 [prompt-cost-1122「要你定的」](../../proto8/thinking/2026-11/22/prompt-cost-1122/README.md#要你定的)。

## 11-21 以前（what 欄原文，逐字）

11-20 晚家機 ~/aos-home 的 ann（sol）：think/request.json 53 KB 裡 tools 50.8 KB，問一句話 prompt_tokens 約 12.6k、cached_tokens 0。11-21 暫存樹實測（線 top-1121-skey）：sol 不加 session_key 4 輪快取都是 0；加 "session_key": "litellm_session_id" 第 2 輪起每輪命中 12,416（約 99%），4 輪沒中快取的 50,314 → 13,066。工具順序、system、對話前綴都穩定，原因就是沒寫這個鍵。續量（線 top-1121-skey2）：luna、terra、astra（chatgpt-gpt-6-astra，暫存樹新加一包）結果跟 sol 一樣；命中停在 12,416 是上游 128 一格、短句長不過下一格，長句會往上長。範本與活樹都沒改。 範本兩份與 ~/aos-home 已加 session_key、新增 astra 包（11-21）；使用者提：公開發佈時怕別人誤以為 aos 依賴 litellm（只記錄）。 工具說明（線 top-1121-tooldesc，11-21）：使用者選「只留一兩句＋指去知識庫」「self 只留兩支」，已施工：39 支說明改短、系統提示寫明知識庫在 $AOS_HOME/knowledge、agent-fsm 範本 self 只開 self_tools 與 self_state（36 支），sol 每輪 12,553 → 5,837 token（−53%）；全套測試沒有新紅。
````

### 改寫前-decisions-1118-night.md

````markdown
# decisions-1118-night 改寫前的逐字（11-18 晚使用者的裁定），11-22 整理時條目改寫成只剩 litellm 那題

← [progress.json](../progress.json)｜[progress 整理-1122](../../proto8/thinking/2026-11/22/progress整理-1122/README.md)

## decisions-1118-night：11-18 晚使用者的裁定（逐字）

（等使用者，since 2026-11-18）

**what**：aos-llm 丁案（Python 函式庫＋同名薄指令）：「順延，這個不是大問題」；家機 pi：「我已經更新了」；家機 proxy master key：「先不加」；litellm 兩台版本：「先不統一，明天再看」；公司 litellm：「我確實想要讓那邊有litellm，那個等一下再說」；家機 `~/aos-home` 重建：「要等一下」；rm-treestart 的 AOS_* 檢查：「不補」（已記進 lines-1118-decide）；選項框四項——eca codex 身沒做的幾項：「先留著」（eca-rest）；guard 要不要做下去：「先擱著」（wrapup-1115）；cooldown 兩個小改：「前綴補回、清單只限 set-def (Recommended)」（lines-1118-decide）；家機 `~/.aos/scratch`（9.1 GB）與 `~/.claude/projects`（2.5 GB）要不要清：「先不清」（home-cleanup）；proto8/impls 舊編譯產物：「刪掉」（先不刪，見 impls-old-builds）。11-19 早使用者定公司用 ~/litellm-proxy 的 1.109.1、自己抄好 codex 登入；線 litellm-up-1119 起起來、三模型非串流與串流都通、aos 整條線真模型回字（公司 litellm 這項了結）。還等的：litellm 兩台版本要不要統一（1.87.5 的釘版理由在 1.109.1 已不成立）、家機重建。~/litellm-proxy 進 llm_proxy：使用者 11-19「好，併進llm_proxy當子夾」，已併進 ~/repo/llm_proxy/pinned_1.109.1/（llm_proxy commit bf9f5ec、432f9a8，沒 push）；同日「排吧」後公司機 proxy 已改從子夾起（pid 33494）。~/litellm-proxy 舊夾：11-19 上午使用者說「刪掉」，頂層已刪除（現行 proxy 照常跑）
````
