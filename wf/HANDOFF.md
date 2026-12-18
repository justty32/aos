# HANDOFF — compact 交接

← [AGENTS.md](../AGENTS.md)｜規矩見 [common/user § compact 前先寫交接](workflows/common/user.md#compact-前先寫交接2026-10-15-定)

使用者說要 compact 前，頂層把交接寫在這裡；compact 後 Claude Code 的 SessionStart hook（[`wf/tools/compact_reload.sh`](tools/compact_reload.sh)，設定在 repo 根 `.claude/settings.json`）會把**第一個二級標題那一條**連同 [user.md](workflows/common/user.md) 一起讀回上下文。

**寫法**：本檔**只留一條**（使用者 11-13 晚裁「HANDOFF 只留最新一條」，[wf-into-aos-plan Q12](../thinking/2026-11/13/wf-into-aos-plan/05-待裁與衝突.md#使用者裁定11-13-晚頂層轉逐字)）：寫新的就把舊的整條換掉，標題用二級標題加日期時間，舊的看 git 歷史。每條寫：

1. **session 內授權**：push（是否「隨便 push」）、在家／出門、子 agent 模型分配、其他當場給的許可。
2. **正在討論的設計**：題目、已定的、未定的（附 thinking／NORMS 位置）。
3. **當晚新定的規範條目編號**（C-幾、N-幾）與還在跑的子 agent。

本檔沒有條目時，hook 改印 [progress.json](progress.json) 的 open 條目。

## 2026-12-18 23:15（家機）——main（窗口）第三次 compact 前（他接著睡）

寫的人：家機的 main。回覆繁中，白話、短。他在家（12-19、12-20 也在家）。

### 授權與額度
- Claude 這週額度剩約一成，12-19 16:00 重置；重置前只做他點名的小事，省著用、派 sonnet。美國高峰時段不做正事，改做理解／裁決／深聊。
- 23:00 的例行推送已做（7fc855b10，19 筆，沒衝突）；之後交的幾筆（why-unix-plan9、這份交接）沒推，下次例行時一起推。老規矩：事情交給 agent，窗口跟他說話。

### compact 前做完的
- **progress 拆檔**：`wf/progress.json` 是骨架，`categories` 用 `$ref` 指 `wf/progress/` 十一個分類檔（doing-eca／llm／spec／code、user-decide／do／talk、chores、paused、later、frozen）。commit-request 的 progress op 順著 `$ref`，新鍵要給 `category`；新增類別可以整檔交（窄口：新分類檔＋骨架只多那一類，他選的，8e33a96f8）。拆的那一次用暫存夾的工具副本繞過檢查、並 `release --force` 了 11-23 起卡著的舊占用（archive-links-1123c），都跟他說過。
- 照他選的清了：public-private-repo 併入 aos-public、刪 experiments-tidy／progress-split／home-ref-1215、after-promote-fixes 與 doc-drift-1212 縮成剩下的。
- **不同步的事**：llm-proxy-shape 其實程式公司 16:12 已裝，卡在沒對 llm-proxy 跑設定、`llm-setup` 沒進安裝（install 只抄 tool/base、demo）。他問「怎麽會出現這種不同步的狀況？」「乾，這太扯了」。記成進度 `install-sync`（doing-code）：甲 進度能標卡在換版、重裝後逐條改；乙 安裝後檢查 proto9/tool 每套裝了或明寫不裝；丙 窗口報進度前先對 git log（我自己照做）。他同意明天順便**全部 open 進度逐條對 git log 與安裝**清過時的。
- 他裁的：wca 一定在公司做；idle-agent 是很後面的優化階段；llm-proxy-shape 等明天。p9-talk-later 今晚全裁完，明天結掉。
- **深聊**（記在 `thinking/2026-12/18/decl-version-1218.md`，10.8 KB 超過 8 KB，等他想完拆成夾；進度 `decl-as-header` 在 user-talk）：誠信不用多談；.h／.a 對不上的 C、C++、Go 處理法；他提 .decl 擔 exec／req／interface，像 .h 的函數／變數／型別／巨集；巨集不要 ifdef、或 directive `$lua`；最底 read／write／exec，req 是疊上去的第一個慣例、慣例本身帶 .decl；規範可大幅精簡納進 .decl；.h／.c／readme 三個分開。他說「先記下來，我等等統一思考」，都沒裁。

### 第二次 compact 後的深聊（22:30～23:15，都沒裁、沒派工）
- **portable／updatable**（`thinking/2026-12/18/portable-updatable-1218.md`）：12-17 已裁的不重談。今晚拿前人的坑對照：連結的問題就是 ELF 的 rpath，home 外一律寫 `$AOS_HOME/…`，`.exec` 改成讀它的小程式；跟上新預設就像 Debian 的 conffile，留一份當初的樣子做三方比對。這兩點他認了方向（「前人早就幫我們踩過坑了」）；zlib 版本握手跟 .decl 一起談。又對照了 systemd unit、Docker VOLUME、Erlang code_change、NixOS 世代，他說「這些都應該做成界面，也就是想遵守的可以自己遵守」。未決：做成一個大介面，還是拆成幾個小的。他說「我慢慢想」。
- **proc-river**（`proc-river-1218.md`）：接 722 段。aos 的終極用途是組 RSI 網路，把 LLM 蒸餾成人懂、可控、便宜的程式；公開時講五個賣點，最後一句「一切取決於你」；展示範本可能做 python 元程式設計框架。無始無終的 proc 用視角取視窗，狀態差當梯度。窗口對照了 TD 學習、時間抽象、版本標記、分叉重跑。722 段的「另一個是」他想不起來了。
- **why-unix-plan9**（`why-unix-plan9-1218.md`）：用 unix＋plan9 是工程取捨、為了求快，三條理由（LLM 熟、最大公約數與現成工具、人和笨模型好懂），第 2、3 條以後會變。

### 明天（額度重置後）的順序
0. **.decl 深聊**：他說「decl那塊等明天再來深聊，那個需要用fable，我自己也需要沉澱」。portable／updatable 大介面還是小介面這題順帶談。
1. B 段初裁跟他再審一次（`thinking/2026-12/18/eca-override-1218/STATUS.md` 末尾）。
2. 修 A/D/C 必改 → astra 審 → 縮小版 B 段。
3. install-sync 甲乙＋全部 open 進度對一遍（派 sonnet／opus）。
4. llm-proxy-shape：他在座跑設定（next 寫了步驟）；兩小題（通知要不要新對話、施工定的檔名返回碼）。
5. 插話 haiku 實測、cost 跟著改；fable 規劃 eca-kernel；tooldef 規範那句改成 X tooldef 優先。

### 家機的樹
repo-aos 底下 main、argon（agy，neon）、astra（fsm，preset review）、fsm-claude（preset claude-chore）；頂層有 llm kernel `llm-proxy`；LiteLLM 背景跑（log `~/aos/litellm.log`）。fsm 起時要 `--env AOS_LLM_KERNEL=$HOME/aos/run/kernel/procs/llm-proxy`。源夾在 `~/repo/aos-private/`。
