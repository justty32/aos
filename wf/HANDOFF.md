# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../proto8/thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-07 上午～中午（公司 WSL，eca-aos，Opus 5.5）——agent 介面談完，接著用原型逼出規範的洞、一題一題問完（原話到第 66 段）；背景兩條子 agent 在跑（iface.md 改寫、原型第五輪）

**狀態（12:56，第三次 compact 前）**：原話記到第 66 段（[agent介面-1207](../proto8/thinking/2026-12/07/agent介面-1207.md)；「定了的」表有每條出處），定了的都同步在 `proto9/user-advice/20261207-aos呼叫格式.md` 正文，AI 自己定的小細節在檔尾「AI 自己加的或改的」。第 30～66 段定的大項：goal 改 v0.1.7（`-n` 預設 3、純語法糖、只掛一個 done hook `goal remind --tools K`）；新 v0.1.6 emit（名字不保留，「這叫做feature」）；hook 事件 JSON 帶 `"agent"`、env 帶 `AOS_HOOK_EVENT`、notify hook 照事件順序排成一列、done 帶 `"tools"`、`before_` 保留；工具 env 帶 `AOS_AGENT_SELF`；kernel exec 直接執行 target、env 帶 `AOS_PROC_SELF`；ask `-t` 預設 600 秒、逾時自動退回沒收進去的、llm 壞時馬上 error（`-k`/`--keep-waiting` 改成照等）；cancel 拿掉整輪、llm 失敗留句；記路徑的指令只收絕對路徑；`.sock` 不傳返回碼 → 失敗時 stdout 第一行 `error: …`；呼叫格式第 4 條查找只往下從淺開始（`.aosm` 可設）、叫不動的普通檔＝印出內容；`X agent ctl`／`X agent status` 跟 proc 的各管各的；`tools add --desc`；題單頁問掉 A1 A2 A4 B1 B2 B3 B4 B5 C1（剩 A3 A5 A6，等 iface.md 改完），`iface-way2-1206` 整夾刪了（quad-1206 README 註明 run.sh 暫時跑不完）。原型 `proto9/experiments/agent-1207/` 交到第四輪（run.sh 416、real.sh 經本機 LiteLLM 真模型 11 全過）。**背景兩條子 agent（Claude Code Agent，compact 後照樣收得到通知）**：(1) 改 `proto9/spec/iface.md`＋`tool.md`（他「允許直接動我的原文」），回來抽查改動表、交件、把【擬・12-07】一題一題問，再看 A3 A5 A6；(2) 原型第五輪（hook 順序、AOS_HOOK_EVENT、error: 第一行、只往下找＋可讀檔、ctl／status 分家、AI 定的小洞），回來重跑 run.sh 與 real.sh、看殘留、交件，**再派補第 64～66 段**（ask 碰 llm 失敗馬上 error、`-k`）。本機領先 origin 七十幾個 commit，16:50 例行 push（16:45～17:00 不交件）。細節在 [wf/ws/eca-aos/notes.md](ws/eca-aos/notes.md)。

**session 內授權**：照舊——他講的話逐字記進 thinking（agent 介面記在 [agent介面-1207](../proto8/thinking/2026-12/07/agent介面-1207.md)，到第 66 段；之後續記第 67 段起）；**大題一次一題**，每題甲乙表＋推薦＋選法；他選完就記、交件、接下一題；**小細節不要拿來問**，AI 擬預設、標「AI 取的」，他會說要不要處理（第 7 段「小細節這塊馬上就來做處理」那次是他主動要的）；KISS。Argon 叫法見 notes（cwd 要在 /mnt/c 那側）。

**今天定的（全部在 [proto9/user-advice/20261207-aos呼叫格式.md](../proto9/user-advice/20261207-aos呼叫格式.md) 正文；檔尾有結論、AI 自己加的、逐字原話）**
- 呼叫格式 v0.0.8＋kernel v0.1.0～0.1.2＋proc v0.1.0（compact 前定的，原話 [呼叫格式-1207](../proto8/thinking/2026-12/07/呼叫格式-1207.md) 第 1～7 段；第 7 段是「函數怎麼接上呼叫格式」的設計原則：參數弄成 json 當 stdin、頂層可當 argv、argv 照 argparse 顧人體工學）。
- agent 規範分**原始碼**與**執行中的本體**兩份，領域爲 agent（`X agent say …`）。原始碼 v0.1.0 只管起得來（`kernel exec S`，src 指回 S）、v0.1.1 `S agent ask`（定義本身就是工具）。執行中的本體 v0.1.0 say／ask／listen（插話預設同一輪共用回答，`--queue` 排隊）、v0.1.1 history（照 proto8，加 append，工具呼叫預設濃縮）、v0.1.2 llm（可呼叫的東西，`llm set <路徑> [參數]`，自己的最小 JSON 格式）、v0.1.3 tools（工具＝函數，`tools add <target>`）。
- tooldef 介面 v0.1.0：資料夾 `X/tooldef.json`、檔案 `X tooldef`；內容 name／description／inputSchema；參數 JSON 走 stdin。不要旁邊一份 `NAME.json`。

**下一步（compact 後已接上）**：
1. 11:0x 第 14 段（compact 後）定了版本位置：現在只談**執行期**規範，原始碼之後再回來；chat 補進 v0.1.0（連續 say／listen，不管插話）；v0.1.1 status／ctl、v0.1.2 history＋system、v0.1.3 llm、v0.1.4 tools、v0.1.5 hook、v0.1.6 goal；open／close／watch（＋AI 推薦的 peek）另開「eca agent規範」。user-advice 正文已重排。
2. 11:08 第 15 段選甲：v0.1.1 ctl 加 pause／resume／cancel（碰 kernel 的後續），status 第一行 idle／busy／paused／stopping。
3. 11:10 第 16 段：hook 先甲（v0.1.6 只通知），再加一版做乙（v0.1.7 能擋，內容未談）；goal 挪到 hook 前（v0.1.5）。
4. 11:12 第 17 段：goal 挪回 hook 兩版之後——v0.1.5 hook 只通知、v0.1.6 hook 能擋、v0.1.7 goal（基於 hook 做甲：自己停下來時提醒）。
5. 11:14 第 18 段：v0.1.6 hook 能擋選甲（非 0 一律擋，當掉、逾時也算擋）；goal「先放一邊，他可能要hook+tool配合」（版本仍在 v0.1.7，AI 擬的做法留在 thinking「還沒談的」）。
6. 11:17 第 19 段：兩個 hook 版本合成 v0.1.5（`hook <event> add [--blockable] <target>`，ls 列出擋不擋；事件沒有預設、是英數底線 - 的 id）；goal 變 v0.1.6（仍先放）。
7. 11:20 第 20 段：旗標叫 `--blockable`；`hook ls` 預設只列事件與個數，`-a`／`--all` 列全部；其餘 OK。eca「晚點再來說」（open 那題甲印出怎麼接／乙直接接上終端還沒答）。
8. 執行期除了 goal（先放）與 eca（晚點）都談完；下一步提議回原始碼規範。原話從第 30 段續記。
13. 11:41 第 28、29 段：peek 不能的指令返回碼非 0、叫人改用 say（context 以後另開版本）；goal 選甲＝子指令、hook＋tool 的語法糖（v0.1.6 寫完）。**agent 介面談完**。他說「然後可以開工了，想做啥就做啥。」
14. 開工：派了兩條背景子 agent（opus，不 commit）——原型 `proto9/experiments/agent-1207/`（全套規範、eca 跳過、run.sh）、篩題單頁 12 題（結果在 scratchpad `decide-1206-篩.md`）。回來先驗再交件。
12. 第 25 段：呼叫用 -b、靜態用資料夾，「可以」。第 26、27 段 eca v0.1.0：open 只開畫面、stdout 最後一行是 tmux 名字（`-a`／`--attach` 直接接上）；close；watch 隨時可退出不影響；`peek xxxx` 自動補 `/`。剩 goal（先放）。
9. 11:2x 第 21 段加 -b、-t；第 22 段原始碼選甲：v0.1.2 用同一組名字唯讀查預設（`S agent llm`／`system`／`tools ls`／`hook ls`），資料夾擺法另用一版 v0.1.3（骨架 AI 擬、內容未談）。
10. 11:3x 第 23 段：v0.1.3 擺 `S/agent/` 底下；system 任意副檔名，順序 system > .json > .md > .txt > 其他，.json 自動識別 role 格式，模式可套用到類似的。
11. 第 24 段：資料夾裡的 hook 分 `hooks/<事件>/notify/` 與 `blockable/`，逾時一律 60 秒。剩：eca（晚點）、goal（先放）。

**先放著的**：題單頁 12 題（`proto9/docs/pages/decide-1206/`，前提可能被今天改掉）；`quad-1206` 照新規範改（「先不用派工改」；quad 第 3 刀對到原始碼 v0.1.1）；`proto9/spec/tool.md` 的 `NAME.json` 要改成 tooldef（沒動）；proto8 安裝與公司五項（「別管proto8了」）。

**還開著（承前）**：頂層規範五題等 v0.2；新 fsm agent 要不要取代 `py/agent`；`ctl_split` 測試偶爾失敗。
