這份是 p9-wca-1214 第一站・丙：eca、普通 agent、human 怎麼把「一段一直開著的對話」接上 say／listen／ask／寄信，只記事實。

規範路徑省略 `proto9/spec/aos/`；程式省略 `proto9/experiments/agent-1207/`。現行版：agent 0.12.0、eca 0.20.0、eca-a2a 0.4.0、wca 0.3.0、iface-check 0.4.0。

## 重點
1. eca 沒有自己的 say／ask／listen／收信：全是 agent 本體的，eca 只換 llm 那條路（eca.md:6、第5條；eca-llm 一輪被叫一次）。
2. 畫面開著時，那一輪的話一句一則寫進 CLI 的收件 socket，答案靠 CLI 的 hook 寫 `X/eca/a2a/events.jsonl`、aos 輪詢取回（eca-a2a 第1、5條；ecaa2a.py:231-263）。
3. 畫面上「Message from @…」不是 aos 畫的：aos 送 `<cross-session-message from-name=…>`，CLI 自己顯示；名字是 from，沒有就 aos-notify（eca-a2a 第2條；ecaa2a.py:169-183）。
4. 同一段對話靠 `X/eca/session.json`（`{"cli","session"}`）；畫面與無畫面兩條路共用，同時只准一邊（eca 第1、6條；ecalib.py:46-64）。
5. history 在 aos 這邊照記；CLI 那段對話自己記前文，eca-llm 只送這一輪的話不送 history（ecamedia.py:62）。CLI 自己壓、`/clear` 不反映到 history（eca 第7條）。
6. 信進 eca：`mail_notify` hook 對自己 `agent say --from <寄件人根基>`，信就當一句話走上面那條路（builtin/mail_notify:54；agent 第59條）。寄信出去是 `agent mail send`（mail.md:3-6）。
7. human 是普通 agent，llm 換成 human-llm；user.md 已拿掉專區條文（user.md:3-4）。
8. 沒有人定過「最小集」；02b 那份是從條文推的，且 eca／iface-check 版號已升（見第四節）。

## 一、eca
- **say／ask／listen／排隊**：照 agent 規範（eca.md:6）。同時來兩句：預設下次問模型前併進同一輪、共用一個回答；`--queue` 才一句一答（agent/01:20-21）。畫面開著時 CLI 正在答也照樣馬上投，CLI 在下一步工具做完時讀到、併成一輪（eca-a2a 第4條）。
- **畫面關著**：eca-llm 另起一次 CLI（`claude --resume <sid>`，帶 `--session-id` 起新的），只送這輪的話，回 `{"text"}` 不帶 calls（eca-llm:132-185；eca 第5條）。
- **畫面開著且帶 eca-a2a**：投進收件 socket；CLI 的 SessionStart／UserPromptSubmit／Stop hook 寫 events.jsonl，UserPromptSubmit 帶回執 id；全部回執到齊、那輪 Stop 時，回覆＝CLI 最後的回答（多輪按順序接）（ecaa2a.py:231-263；eca-a2a 第3、5條）。閒著 T 秒（預設 30）沒收進去算投不進去，回非0（eca-a2a 第3、7條）。以「/」開頭的句子不投（第8條）。沒帶 eca-a2a 或投不進：llm 回非0、話留著，畫面關了自動重跑（eca 第2、6條；eca-a2a 第7條）。
- **重起後接續**：agent 重起接原 history（agent 第26條）；CLI 那段靠 session.json，畫面開時也寫同一個 id（agenteca.py:227-244）。再起不自動開畫面（eca 第10條）。
- **太長**：compact 是 agent 的擴充 compact（eca 的 meta 列了：defs/eca/agent/meta.json），問自己的 llm 寫摘要、history summarize（compact 第3、4條）。CLI 自己壓不管（eca 第7條）。`--fresh` 每輪新對話、不壓（eca 第14條）。
- **寄信**：進信走 mail 的 new_mail hook 轉成 say（見重點6）；出信是 `agent mail send`。eca 的 CLI 經 aos-mcp 叫 aos 工具（eca 第5條）；mail send 在不在那份工具清單裡，這次沒查。
- **原話**：第 189 段（12-08，UA 呼叫格式.md:1897）「簡單來說，就是我們這第一版eca規範，他就是純純把他當LLM接口再用，其他東西管不著」。你轉述的「agent 的事都在 aos 這邊做，對方只出一輪字」不是這段原句，是 map/wca.md:17 與 02b 對它的歸納。第 228 段（12-08）「最好是指定一個chrome instance，然後開分頁面、選session」。第 344 段（12-10）「他需要符合agent規範，但又不是eca，我要的是針對這種聊天頁面的方式的...wca吧」。第 347 段「對」（同一段對話、每次只送新的一句、前文留在頁面）。

## 二、普通 agent（agent.md 分件）
- say：收下就回、stdout 末行是 id（01 第1條）。ask：等回答，`-t` 預設 600 秒，逾時看有沒有收進這一輪，收進了回 3（第2、5條）。listen：標「可選」，拿 say 的回答（第3條）。
- history 在本體裡，ls／append／rm／set／summarize（第13條）；每輪 llm stdin 是 system、history、tools、`round`（有 id、text、from）（04 第29條；02 第14條）。from 記在 history 那則（04 第37條）。
- 沒問成：這輪停下、話留著，ask 回 3（02 第14條）；不自動重試（第16條）。停了再起接原 history，擱著的也留（04 第26、34條）。

## 三、human
- `src/human`：`agent/llm` 內容是 `…/human-llm --mode ack`，meta 的 ext 只有 llm-self，沒有 new_mail hook，所以信不起一輪（install/test-human.sh:4-5、22-23）。
- 收信寄信：`agent mail ls`、`mail show --keep`、`mail send --re`、`--to`（test-human.sh:14-28）。ask 的預設回一句固定英文（說這是人、回覆走信），返回 0（:29-31）；`hu mode park` 後 ask 回 3，人用 `hu answer` 才答出（:32-40）。
- 可以不做的呼叫：規範沒寫；實際上 human 跑同一份 agent 本體，沒有砍掉的呼叫，改的只有 llm。

## 四、最小集與版號
- 02b：規範沒有「最小集」；從檔頭「需要」與「可選」「有…子領域」推。疑點：listen 標可選但 ask 逾時要用它；timer、mail 檔頭列需要、條文寫「有…子領域」（02b 第二節；01b 第8節1、2）。
- 已變：01b 寫 eca 0.14.2、eca-a2a 0.3.1、iface-check 0.2.1，現為 0.20.0、0.4.0、0.4.0；agent 檔頭現列 mail ≥ 0.5.0。01b 疑點7「沒有條文寫對話存在網頁」已過時：wca.md 0.3.0 寫了，lib 裡已有 agentwca.py。使用者專區（01b 提到的 user 那一系）已拿掉。
- iface-check kind 現有五種：agent、eca、kernel、wca、webchat（map/iface-check.md:66）。agent 只問 `agent status` 第一行是 idle／busy／paused／stopping；wca 先看登記，否則叫 `wca ext ls`（安裝的 `lib/checkers/kinds/agent.json`、`wca.json`）。

## 五、對照表（格內：做法＋條號；空白＝沒寫）
| | 普通 agent | eca | human | wca（只填 wca.md） |
|---|---|---|---|---|
| say | 收下回 id（01:1） | 同左（eca:6）；開畫面時投進收件口（a2a:1） | 同左 | 承繼（wca:6） |
| ask | 等回答，逾時 3（01:2） | 同左 | 預設固定句，park 回 3（test:29-35） | 承繼；太長時先回 3（wca:10） |
| listen | 可選（01:3） | 同左 | park 後可取（test:40） | 承繼 |
| 收信 | new_mail hook→say（05:59） | 同左，畫面顯示 Message from（a2a:2） | 無 hook，自己 mail ls（test:7.7） | |
| 寄信 | mail send（mail:3） | 同左 | mail send（test:7.8） | |
| history | 本體存，每輪送全份（01:13；04:29） | 本體存，CLI 只收這輪（eca:5） | 空，llm 不用 | aos 存，只送新的（wca:4） |
| compact | 擴充 compact | 同左，CLI 自壓不管（eca:7） | | 強制壓（wca:10） |
| 重起接續 | 原 history（04:26） | 加 session.json | 同普通 | `X/wca/` 記對話（wca:4） |

## 還查到但沒寫進來的
eca-a2a 的 events 事件細節與 busy 標記；eca-llm 的 usage.jsonl；codex／pi 沒收件口（ecalib.py:233）；wca-fake、webchat-maigpt 實作沒讀。
