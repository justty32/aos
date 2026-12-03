# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-03 午（公司，eca-aos）——使用者一晚上的想法記下來、fable 擬五層介面、五頁 artifact；使用者下午忙，16:50 push

**session 內授權**：
- 使用者（逐字）：「乾，公司的事情好多好忙，看起來暫時是沒辦法繼續了。先這樣吧，派fable去思考一下。然後依據這套，去幫我規劃好agent介面、kernel介面、aos proc介面、aos的元介面、aos的介面的介面。我真的沒時間了，一整個下午都得忙，去吧，下班前弄一弄，整理收拾後push，順便弄幾份artifact讓我看，圖多、只講結論、細節摺疊、白話，然後效能分析、檔案布局、使用方法等都要有。」「我就不管你了。麻煩你了。」
- 他每半小時左右來看一下，**沒餘力做判斷**：只報進度，題目都收進待定那份。
- 早上他說：記完想法後「整理收尾compact後，我會再把你切成fable，來討論」。

**今天做的（細節在 `proto8/thinking/2026-12/03/`，eca-aos 筆記「2026-12-03 早上」）**

- `一晚上的想法-1203.md`：三段原話，只記不評。
- `五層介面規劃-1203.md`（fable 擬，**全【擬】**）：元介面管物件的 `.aos/` 怎麼擺、介面的介面管介面定義夾怎麼擺（不合併）；aos proc 必須只有 `X/.aos/proc` 走得進活的 `/proc/<PID>`；agent 必須 `X/.aos/agent/use/say` 能執行，主架構再加四樣（agent-sock-1202 幾乎已符合）；kernel 必須 `K/.aos/kernel/exec`；daemon 是 kernel 的一種，名冊在 `K/.aos/kernel/procs/`；狀態純文字「名稱: 值」為主、JSON 為副。
- 中途發現沒給 fable 看 11-25 的 aos proc 草稿（`proto9/docs/01-aos-proc介面草稿.md`）→ 另派 fable 對照（`五層介面對照1125-1203.md`：嚴重 0、中 3、小 5、漏 10）→ 規劃已照改（頂端「12-03 下午修訂」）。
- `五層介面待定-1203.md`：18 題，各附推薦與後果；前三：元介面與介面的介面的讀法與要不要分兩個、agent 掛在哪、agent 主架構必須幾樣。
- 五頁 artifact（源檔 `proto9/docs/pages/interfaces-1203/`，網址在同夾 `urls.txt`）：00 總覽 RbZR9QnQ2kc6zYZTjEj8qJ、01 agent MtjYPRriHcMzTrA6iPq2Ur、02 proc 與 kernel LGsRsJPG7AieNHk11P1iMr、03 元介面與介面的介面 WqkEaK5q9KYyEmjjmgB52Q、04 待你定 J2ipEKsaoopJc7zCjzcdMZ。發佈用的是 tmux `alt-iface`（env -i、`CLAUDE_CONFIG_DIR=~/.claude-alt`，cwd `~/.aos/scratch/interfaces-1203/html/`）；改版就改那裡的 html，send-keys 請它重發同網址，再抄回 repo。

**下次開工先做**

1. **18 題 12-03 傍晚已裁定**（`一晚上的想法-1203.md` 第 5、6 段逐字）：`.aos/agent`、`.aos/kernel` 可以用；odecl 先不做；自身用 `AOS_SELF`；動態就看 `.aos/proc`；iface 改叫 schema、配 JSON Schema 工具檢查；先不管版本；**元介面＝`zzz/.aos/.meta/`**（第 6 段一度改成跟 `.aos` 並排，第 7 段「全面放回.aos底下」）；**`AOS_SELF`＝個體自己視角中放著針對自己的 ctl／state 的地方**，`/proc/<PID>` 自己記 PID 就好（第 7 段）；「介面的介面」不用了；其餘照推薦。規劃與待定（改名「裁定結果」）已照改。使用者「先做，做到4:50停下來」：已做 schema 檢查第一版 `proto9/experiments/schema-1203/`（14 項過；`aos-check` 約 180 ms，大多是載 `jsonschema`）；agent-sock-1202 **第十一輪**（照裁定改）：`ctl state`／`state.out`／`running` 改純文字「名稱: 值」、欄位 `aos_name`／`aos_pid`／`aos_started_at`（socket 的 JSON 回覆也改名，外面讀舊名的會壞），JSON 搬到 `--json`、`state.json.out`、`running.json`；`P/.aos/proc`、`P/.aos/agent/{use,proc}` 連結與 `decl/aos/agent/sock`、`decl/aos/proc/persists`；shell 工具帶 `AOS_SELF=P`。單元測試 207 項全過（eca-aos 重跑過）。**沒做**：sock「收的人先開口」（要連 client、測試一起改）、hook 沒帶 AOS_SELF；**沒跑** e2e、perf、real、real2；`架構.md`、`TESTS-MAP.md` 沒更新。
2. 之前就在等的（照舊）：別人存檔裡的 hook／tools 一起來就照用；沒在跑時工具放哪；第八、九輪【擬】；第一個 bob 要不要改用 agent-sock-1202；goal 上限要不要連 shell 繞過也擋。
3. agent-sock-1202：第四次審查其餘的低、第五次審查的低 6 還沒修（要修先問）；`away=` 沒做；`real.py`／`real2.py` 沒補跑（公司 proxy 今天列的是 deepseek 系列，`chatgpt-gpt-6-luna` 在不在沒查）；舊總覽頁 Q6zYR42DPmrLBoktboTgAi 的 tmux `alt-agent-sock` 已不在。

**仍開著（照舊）**

- 改名 7 條【擬】；core 的兩題；家機要跑 aos-daemon 全套＋pack、scenario、kernel-exec、pi-pack、mini-sandbox；12-01 thinking 的 16 處 spec 改動；`proto8/kernels/README.md:12` 的舊名。
- repo 根的 `ls`（11-25 的 2 位元組檔）與 kb／templates 兩份筆記的未交改動不是 eca-aos 的，沒動。
- 信箱沒有欠的信。
