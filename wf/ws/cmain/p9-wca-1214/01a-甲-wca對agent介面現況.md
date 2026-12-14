這份是 12-14 蒐集：wca（webchat agent）現在離「符合 agent 介面」多遠，只列事實、不含建議。

## 重點
1. agent 介面的對話呼叫 say/listen/ask/chat、history、compact、信（mail）wca.md 都寫「照舊」（wca.md:6；04b 對照表）。所以規範上 wca 就是 agent，沒有要補的條文缺口。
2. 程式上 wca 不是另一套：agentwca.py（92 行）只加 `wca conv/new`、警告、返回碼 6 壓縮重跑；say/ask/listen/history/mail 全是共用的 agent.py。
3. 測試只在假頁面：run-webchat.sh 對 tests/fake-page。40-wca.sh 測了 ask、listen、tool、compact；沒有任何一項測 say、chat、mail。
4. 真頁面驗過的只到頁面與 W 層（V0～V4、R1、R2、送句、刪段）。R8～R11（真的起一隻 wca 去 ask、換段、工具、壓縮）從沒在真頁面跑（05-實作.md:266、276、287；R 表 04c:378 R10 等未見紀錄）。
5. 「每次開一個新 session」：規範設計是接著同一段（wca.md:26 第4條）。但下列情況會換段：history/system/tools 變動、沒有 AOS_AGENT_SELF、compact 那一趟、wca new（第5、9條）。
6. 今天沒有現成可起真 wca 的原始碼夾：`~/aos9/home/src/wca-fake` 沒有 `agent/llm` 檔（測試才寫）。要自己在 agent/llm 寫 `webchat-llm <W 絕對路徑>`（agent-1207/README.md:36）。
7. 沒有人起過：`~/aos9/run/root/kernel/procs` 只有 webchat-maigpt、eca-claude、guanyu、repo-aos，沒有 wca。
8. 活樹上 W（webchat-maigpt）在跑（pgrep 看到），本次沒碰。

## 1. agent 介面的呼叫表
| 呼叫 | 出處 | 做什麼 |
|---|---|---|
| say | agent 第1條（agent/01:6） | 交一句，收下就回，印話的 id |
| ask | 第2條 | 同 say 但等回答；-t 逾時，已收進的回 3 |
| listen <id> | 第3條（可選） | 拿 say 那句的回答，沒有就等 |
| chat | 第4、6條 | 連續 say+listen 循環 |
| ctl pause/resume/cancel [id] | 第7、9～11條 | 停住、續、丟掉這一輪或停著的話 |
| status | 第8條 | idle/busy/paused/stopping，警告在第二行後 |
| history ls/append/rm/set/summarize；system | 第13條 | 對話與系統提示，改了下次問模型生效 |
| llm、tools、hook、emit | 第14～25條 | 腦、工具、事件 |
| ctl retry、擱著 | 第30～32條 | 沒問成重跑 |
| --from | 第35～37條 | 發話者 |
| tokens | 第38～42條 | 用量 |
| mail send/ls/show/rm | agent 第56條；mail 第7、8條（mail/02:8） | 寄、列、讀信，對方停著也收得到 |
| new_mail 事件、mail_notify hook | mail 第9條；agent 第59條 | 新信通知（預設 hook 對自己 say） |
| compact | 擴充 compact（ext/） | 壓 history；wca 第10條用它 |
| iface-check 種類 | py/kinds/wca.json | 看 `.aosm` 的 ext 有 wca，否則叫 `wca ext ls` |
iface.md 與 iface-check 條文本身沒提 wca。

## 2. wca 規範怎麼說（wca.md 0.3.0；task 寫 0.1.0，現行是 0.3.0）
- 承繼：「agent規範每一條在wca上照舊」，只有第10條是第16條（不自動重試）的例外（wca.md:6）。
- 對照表（04b；map/wca.md「逐條對照」）：1～6 say/ask/listen/chat、7/9～11 ctl、8/12 status、13 history 皆「照字面」。mail 51～60「照字面」，註明「信的通知 hook 對自己 say，就是再送一句進頁面」。compact「照字面」，寫摘要另開一段。
- 明寫不做（wca.md:72～82 第13、14條）：用量（tokens 永遠不知道）、畫面（無 open/watch/peek）、撈回送進去沒拿到的答案、aos-mcp、圖片（第1條）；人在頁面上自己打的字、站上自己的工具不管。
- 改了的：llm 是 webchat-llm（第1條）；工具走文字約定、頁面照不照約定「這版不保證」（第3條，洞 284）；回 6 時 wca 自己 compact 再 retry（第10條）。
- 新加：`X wca conv [-j]`、`X wca new`（第4、7條）、`X wca ext ls/add/rm`（第17條）。
- 沒提：wca 專屬的 say/ask 行為、mail 在 wca 上有沒有要特別注意（只在對照表一句）。
- 開著的洞：275（對不上判得太勤）、276、277、278、279、283、284、285、286、287、288（map/wca.md「還開著的」）。

## 3. 原型做到哪（agent-1207）
| 呼叫 | 程式 | 測試（全在 tests/fake-page） |
|---|---|---|
| ask | 共用 agent.py；wca 差在 webchat-llm | 40-wca.sh:34、:36（同段兩問）、:49（工具來回）、:72（圖回 3）〔第二站更正：原寫只 :49、:72〕 |
| listen | 共用 | 40-wca.sh:89、:97（壓縮後 listen 拿答案） |
| say、chat | 共用 | 40-wca.sh 無；grep 無 |
| history/system | 共用；改了換段（wcllmconv.py） | 40-wca.sh:44（system set 換段）；history rm/set 沒測 |
| mail、new_mail hook | 共用；defs/wca-fake 沒掛 hook | 40-wca.sh 與 35～39 grep 無 mail |
| compact | 共用 + agentwca.py:80 | 40-wca.sh:88～98 |
| wca conv/new | agentwca.py:30～52 | 40-wca.sh:38～40 |
| 警告、返回碼 6 | agentwca.py:60～92 | 40-wca.sh:91、:95 |
| tokens | 不做 | 無 |
05-實作.md 進度表（:5～33）：步 1～9 交了，run-webchat.sh 288／0。注意 agentwca.py 檔頭仍寫 wca 0.1.0。

R 實機驗證（05-實作.md）：
- 驗過（頁面與 W 層，用 `webchat send` 與 hl.mjs，不是 wca agent）：R0、R1、R2（:273）；V0～V2、V4、背景 6 分鐘、按停（:72～101、:191～226）。第七回 `v34.sh --go --long` 全過，但 B 那段沒真刪（:72～101）。Tampermonkey 0.3.4 12-14 重貼，log 有 `up in this tab`（wf/HANDOFF.md:18）。
- 沒驗過：R3、R6～R12，含 R8（wca 兩次 ask 同一段）、R9（wca new）、R10（真模型照不照工具約定）、R11（強制壓）。05-實作.md:266、287 明寫沒做；之後紀錄沒找到補跑。
- 未解：答完頁面丟 AxiosError 400 沒查（HANDOFF.md:18）。

## 4. 今天怎麼起真的 wca
- 沒有真頁面專用的 wca 原始碼夾：`~/aos9/home/src` 只有 wca-fake（.exec → lib/agent-1207/agent-src；meta ext = agent、wca；agent/meta ext = compact、tools-call、llm-self；有 echo 工具；無 agent/llm、無 hooks）。install/README.md:49 說 wca-fake 是測試夾。
- 真頁面 W 是 `src/webchat-maigpt`（install/install:168～174；conf：埠 41319、limit 300000、max_sends null）；12-14 在 root 底下跑著。
- 04b、agent-1207/README.md:36、maigpt-1209/README.md:59 的做法：複製一份 wca-fake，`agent/llm` 寫「webchat-llm 絕對路徑 + W 的絕對路徑 [--model M]」，用 `aos req $K kernel exec <夾>` 起。kernel exec 現在有 `--name`、`--env`（agent-1207/README.md:80、86）。
- 查 `~/aos9/run/root/kernel/procs` 與 registry.json：沒有 wca；`pgrep` 也沒有 webchat-llm。其他 run 夾不存在（只有 root）。
- `~/aos9/home/bin/` 有 webchat、webchat-llm；wca 本身沒有獨立執行檔，是 agent-src 加 mixin。

## 5. 使用者要的基礎項
| 項 | 現在 | 證據 |
|---|---|---|
| say | 有（共用，無專測）；規範 wca.md:6 照舊 | agent/01:6；40-wca.sh 無 say |
| listen | 有，但只在假頁面測 | 40-wca.sh:89、:97 |
| ask | 有，只在假頁面測；真頁面沒用 wca agent ask 過 | 40-wca.sh:49、05-實作:266 |
| 寄信／收信 | 有（共用 mail），沒測過在 wca 上；wca-fake 沒掛 new_mail hook | mail.md；defs/wca-fake 無 hooks；40-wca.sh 無 mail |
| 不開太多 session | 設計有（續同一段、第4條）；假頁面測過只送新的與接同段，真頁面沒驗 | wca.md:26；40-wca.sh:38、:67 |

## 還查到但沒寫進來的
- 「接著同一段」在真頁面對話編號缺失時（address 模式）的問題：答完網址沒編號，W 當作沒上過頁面（05-實作.md:72～101）。
- 第5條「對不上」會換段的各種情況與洞 275（goal set 加工具就換段）的細節。
- `webchat` 介面的 send/new/ls/rm 與 limit，及 webchat.md 對 --from 的說法。
- chat 在 wca 上因一輪慢是否有逾時問題（對照表只寫「一輪比較慢」）。
