# proto8 討論紀錄：2026-12-07

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [呼叫格式-1207](呼叫格式-1207.md) | 早（公司）：使用者接著談 kernel 規範 v0.0.8，原話第 1～7 段。**他講的方向**：`.aosm` 保持至高、只當入口指路，`kernel/meta` 留著但現在不需要；統一的呼叫格式＝根基＋argv（子領域、子指令、參數與修正）＋stdin→stdout/err，自己執行或交給對方執行（第一行寫 argv），根基可以先提供子領域。**裁定**：返回碼只說「原則上0就是一切正常」；stderr、空白參數、env、cwd、`.in` 結束一律自己處理；sock 帶點；參數與修正以 argparse 為準。第 7 段補設計原則（函數參數弄成 json 當 stdin、頂層可當 argv；argv 顧人體工學），「隨意說說」。 |
| [規範草稿-v008-1207](規範草稿-v008-1207.md) | 早（公司）：照原話擬的草稿——呼叫格式 v0.0.8 八條，kernel v0.1.0～0.1.2、proc v0.1.0 疊在上面重寫；Argon 潤色（只改措辭）並指出八處歧義；列了跟使用者手寫原稿不一樣的七處（procs 位置、add 回 id、ls 一行一個、state 直接讀…）。**是草稿**，定稿由使用者自己整理進 user-advice。 |
| [agent介面-1207](agent介面-1207.md) | 上午（公司，compact 後）：談 agent 介面，原話第 1～70 段。**定了**：agent 規範分原始碼與執行中的本體兩份、領域爲 agent；先談執行期，原始碼之後再回來。原始碼 v0.1.0 只管起得來（kernel exec S）、v0.1.1 `S agent ask`（定義本身就是工具）、v0.1.2 用同一組名字唯讀查預設、v0.1.3 資料夾擺法（`S/agent/` 底下，任意副檔名有順序）；執行中的本體 v0.1.0 say／ask／listen／chat（插話預設同一輪共用回答，`--queue` 排隊）、v0.1.1 ctl pause／resume／cancel＋status 第一行四種狀態、v0.1.2 history＋system、v0.1.3 llm（可呼叫的東西，自己的最小 JSON 格式）、v0.1.4 tools（工具＝函數，target 合 tooldef 介面 v0.1.0）、v0.1.5 hook（`hook <event> add [--blockable] <target>`，擋不擋在 add 時指定，ls 預設只列事件與個數）、v0.1.6 emit（外面也能發事件，hook 可掛任何事件 id）、v0.1.7 goal（hook＋tool＋emit 的語法糖，連續沒進展預設 3 次就暫停、`-n` 可調）；eca agent 規範 v0.1.0：open（stdout 最後一行是 tmux 名字，`-a` 直接接上）、close、watch（隨時可退出）、peek（自動補 `/`，不能 peek 的叫人改用 say）。 中午用原型逼出的洞一題一題問完（第 32～66 段）：hook 帶 "agent"／AOS_HOOK_EVENT、notify 有順序、工具 AOS_AGENT_SELF、kernel AOS_PROC_SELF、ask -t 600 秒與逾時退回、-k、失敗時 stdout 第一行 error:、查找只往下、可讀檔＝印內容、ctl／status 各管各的、只收絕對路徑等；題單頁問掉 9 題。 第三次 compact 後：`proto9/spec/iface.md`、`tool.md` 照呼叫格式改寫（答案走 stdout、入口拿掉 `.aos/`、tool.md 指向 tooldef；【擬・12-07】19 條待問）。 第 69 段：`llm.sock` 這類名字看檔案種類（甲）。 第 70 段：tooldef 只認 `tooldef.json`（甲）。 |
| [題單篩-1207](題單篩-1207.md) | 12-06 晚題單頁 12 題照今天的規範篩：已答掉 1（A1）、前提變了 8（附改寫問法）、仍開著 3（A3、A6、B2）；另列今天規範裡 9 處沒說清楚或互相矛盾的地方（`.aos/` 那層、返回碼傳不回來、`N.sock` 跟找檔規則撞名等）。子 agent 篩、eca-aos 抽查；沒定任何東西。 |
| [agent-1207](../../../../proto9/experiments/agent-1207/README.md) | 原型（子 agent 做、eca-aos 重跑驗過）：照 12-07 規範做的能跑原型（kernel exec 直接執行＋`AOS_PROC_SELF`、只收絕對路徑、cancel／llm 失敗的 history、警告進 status、ask 逾時、emit、goal、`--desc`、`AOS_AGENT_SELF`），`run.sh` 416 項全過、約 89 秒、不留行程；另有 `llm/litellm`（最小格式 ↔ OpenAI，經本機 LiteLLM）與 `real.sh` 真模型冒煙 11 項全過（chatgpt-gpt-6-sol 叫 add 工具算出大數相加）。README 末節列 55 處規範的洞（多處已標已解）。還沒跟上第 52 段之後的（hook 順序、AOS_HOOK_EVENT、error: 第一行、只往下找、可讀檔、ctl／status 分家）。eca 沒做。 |
