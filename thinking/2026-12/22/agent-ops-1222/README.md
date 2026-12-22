agent-ops-1222：agent 總覽（top）、看門狗、agent 複製（fork）三件一起調查，三方收斂成一份設計（三個各自獨立的一次性指令，kernel 只多幾個事實與旗標）與八步實作計畫，他 12-22 裁了三題（先寄窗口、只顧服務、名字照推薦）；當天交了 top、看門狗、fork 的 fsm 部分（eca 的 7b 在做），上線步驟在 work/live-steps.md。

# agent-ops-1222

← [12-22](../README.md)｜進度條目 `agent-top`、`watchdog`、`agent-fork`

## 結論

- **三個獨立的小指令，不加常駐 daemon**（照 Unix：`ps` 讀 `/proc`、init/systemd 的重起規則、`fork(2)`）：`aos-top` 只看不改；`aos-watch` 跑一次就結束，由主機的排程每分鐘叫；`aos-fork` 先預覽、加 `--apply` 才做。三個互不依賴，kernel 不放任何政策。
- **大家共用的事實**：先讀檔（卡住的 proc 也看得到），只在必要時發請求。要補的只有三樣：`kernel ls -j` 多寫「什麼時候、為什麼停的」（`since`、`exit`、`by`：自己停的還是被叫停的）；agent 的狀態檔多一行 `round:`（現在在叫模型還是跑哪個工具、從幾點開始、期限到幾點）；kernel 的 `start`／`kill` 多一個 `--if-since`，只動「剛剛看到的那一次執行」，不會誤殺別人剛重起的。
- **top 一列看得到**：在跑沒、做到哪（目標、這一輪在做什麼）、在等什麼（模型、名額、你的回覆）、手上壓著誰的訊息、花了多少（原始 token 數；要換成錢走成本框架的換算，換不了就寫「缺」，不當 0）。「誰在等誰」只寫看得到的事實，不靠訊息上可有可無的寄件人去猜。
- **看門狗只顧清單上的**（沒列的一律不碰，像 systemd 一個服務一個設定）：自己掛掉的就重起；不回應的，確認它不是在一輪付了錢的模型呼叫中間，才殺掉重起；超過期限、卡在模型錯誤、停車中的只通知不動手（不為了「太久」重花錢）。十分鐘內重起三次還不行就放棄、通知一次，等有人處理才解除（同 systemd、supervisord）。開機照舊由主機叫 `aos-boot`。
- **fork 帶走學到的**：系統提示、整段對話（含 compact 的摘要）、自己加的工具與 hook、對話裡的圖片都複製；信箱、目標、用量、排隊中的訊息歸零；新 agent 每次呼叫模型時會被提醒「你是從誰分出來的，它的信不是你的」。只在母體閒著時能分（有工作在跑就叫你等它或先讓它睡）。Claude、agy 這類 eca agent 不能接續同一個 CLI 對話，改成給一份摘要開新對話。
- **照前例定、沒問你的**：指令放在 `aos-boot` 旁邊、不進 kernel；kernel 只加事實和旗標；狀態檔與政策檔都是小 JSON；放棄後鎖住到有人手動起（不自動解除）；fork 預設帶整段對話（你說「連同它學到的」）。

## 他裁的（12-22，在 alt 畫面）

- U1 選「先寄給窗口」（不是推薦的那個）：看門狗修不好先寄信給窗口，窗口試著修，修不好才問他；design §4、§8 已改。
- U2 選只顧大家靠它的服務；U3 選 `aos-top`、`aos-watch`、`aos-fork`。

### 當時的選項

**U1. 看門狗修不好時，先告訴誰**
- **直接告訴你（推薦，三位設計者都推）**：在你的注意力那邊開一則待辦，修好了會自己收掉，你回了就不再吵；壞處是窗口原本能自己修的事也會先找上你。
- 先寄信給窗口：窗口再試著修，修不好才問你；壞處是窗口自己掛了或沒在看時，沒有人知道。

**U2. 看門狗先顧哪些（公司那棵樹）**
- **只顧大家靠它的服務（推薦）**：llm-proxy、llm-local、eca-kernel、peer 港口、chores、user 這類；sol、fable 這些做事的 agent 不顧，派工的人自己看。
- 服務加上常用的 agent（fable、astra、argon、sol 們）：掛了也會自己起來；壞處是做一次性工作的 agent 停了也被拉起來。
- 先都不列，只跑「報告模式」看一陣子再決定：最保守，但掛了照樣要人發現。

**U3. 三個指令的名字**（你會看到的新名字）
- **`aos-top`、`aos-watch`、`aos-fork`（推薦）**：跟 `aos-boot`、`aos-shutdown` 同一排，一看就知道是 aos 的。
- `aos-ps`、`aos-watchdog`、`aos-clone`：意思一樣，字不同。

## 實作進度（12-22）

- 第 1 步 aos-top 414ce0c6f（已在活樹安裝）；第 2 步 kernel 停止事實與 `--if-since` f74c4b420；第 3 步 `round:` 行 474e60c45；第 4、5 步 aos-watch 9669505b5；第 6 步不回應重起 8a640ddda；第 7a 步 kernel `exec --stopped --like --staging` 724f14464、aos-fork（fsm）0a636c1cd。
- 還沒做：top 的 `--watch` 欄、lib/README 的兩列（等 iface-spec 交了再加）。各步的任務書在 `work/step*-sheet.md`；上線步驟 [work/live-steps.md](work/live-steps.md)。

## 他的話

- 12-21 晚（窗口提 agent 的 top）：「喔這太重要了，記下來，真的很值得做，CP值很高，納入待辦。」
- 12-21 晚，第 767 段：「2/3.這兩個都是CP值很高的值得做的組件，放入待辦。」（2＝看門狗和開機，3＝fork）
- 12-22：選了「agent 總覽畫面（top）」「看門狗」「agent 複製（fork）」；又說「都走正規調查與實作流程」。
- 全文與相關的話（第 763～765 段、12-20 的教訓）：[work/quotes.md](work/quotes.md)。

## 檔

- [design.md](design.md)：合稿（英文，給 agent 讀）；fork 那節在 [design-fork.md](design-fork.md)（太長拆出）。
- [plan.md](plan.md)：八步實作計畫，每步單獨有用；第 1 步只讀、不改任何現有行為；fork 的兩步在 [plan-fork.md](plan-fork.md)。
- [adoption.md](adoption.md)：每個分歧怎麼定、每個審查點收不收。
- `work/`：簡報 [brief](work/brief.md)、活樹唯讀快照 [live-snapshot](work/live-snapshot.md)、收料 [facts-kernel](work/facts-kernel.md)（sol4）、[facts-agent](work/facts-agent.md)（sol5）、[facts-fork](work/facts-fork.md)（sol6）、各輪簡報與 `drafts/`（三人 r1、r2、檢查、Argon 審計畫）。

## 流程紀錄

1. 收料（09:58～10:06）：opus 先抓一份活樹唯讀快照（`kernel ls -l`、`agent status`、`tokens -j`、檔案形狀、save.json 只列欄位不抄內容）；sol4 查 kernel 與開機、sol5 查 agent 對外露出的狀態、sol6 查 agent 由什麼組成。發現：kernel 已能重起（`start`、`wake`）但沒有自動重起；當機和被叫停在帳上都只寫 `stopped`；沒有任何複製 agent 的指令。
2. 設計（10:06～10:45）：三人各寫草稿，方向幾乎一致；分歧 10 點逐點互回，opus 計票定 13 條（他的原話「卡住或掛掉的自動偵測、重起」決定了不回應要重起，但不殺付費中的一輪），fable 寫合稿。
3. 檢查（10:45～10:55）：astra 8 點、argon 8 點（都對照程式碼），16 點全收；fable 的異議（期限內不殺）也收。修改由 opus 自己的 fable 子 agent 做（活樹上的 fable 寫合稿時一再重寫、花了近 40 分鐘）。
4. 計畫（10:55～11:04）：opus 細化成八步；Argon 審 8 點加提案 4 點，全收（安裝清單、測試放法、函式名、fork 的暫存改成 kernel 通用的 `--staging`、eca 的摘要另放一個檔）。
5. 花費（各 agent 自己的計數）：fable 輸入 431 萬（其中快取 359 萬）、輸出 32 萬，另 opus 的 fable 子 agent 約 9 萬；argon 輸入 264 萬、快取讀 1367 萬、輸出 32 萬；astra 輸入最多 367 萬、輸出 3 萬（量的時候已有別條線 user-web-1222 開始用 astra，這數字含它的）。
