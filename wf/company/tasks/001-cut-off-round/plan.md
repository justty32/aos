# 001 規劃頁：被強殺時正在答的那一輪不能丟

← [公司手冊](../../README.md)｜開發組第一件活（董事長 12-12 第 461 段「可以做。」；領域標籤：agent）

這頁是「實際規劃」那一格的產出（main/main 寫），交給實作主導照做。看不懂或做不到的地方寄信問 main/main，不要自己猜。

## 現象（alt/main 12-12 實測，`wf/ws/alt/dept-1212/02-resume.md` 第 6 項與第 36 行）

agent 正在答一句話時整個被 `kill -9`（像斷電），再起來之後：那句話還在 history 裡，但沒有任何一輪算答它——`listen <id>` 永遠等不到，下一輪的 ids 也不含它；eca 走無畫面那條時，那句連 CLI 都沒再收到。fsm、eca 都一樣。

正常停（`aos9-down`、SIGTERM）沒這個問題：`finish()` 在 `self.stopping` 時把那一輪記成「沒走完的」（`keep_group(g, 'stalled'／'parked')`，agent 規範第 26 條），存進 `save.json` 的 `groups`，再起來後跟下一句話併成一輪。

## 原因

`agent.py` 的 `save()` 只把停著的輪（`self.stalled`）、擱著的（`self.parked`）、`self.retryq` 寫進 `groups`；**正在跑的那一輪（`self.round`）沒寫**。正常停時是 `finish()` 先把它變成停著的輪才存；被 `kill -9` 沒機會跑 `finish()`，磁碟上那份 `save.json` 是這一輪開始前（或中途某次別的 `save()`）寫的，沒有它。

## 要的行為（驗收看這段）

被強殺後再起來，**結果要跟「在最後一次存檔的那一刻正常停下」一模一樣**：

1. 那一輪的 ids 在 `restore()` 之後是一個停著的輪（原本是 retry 擱著的那種就還是 parked），`reason` 寫 `the agent was cut off`。
2. 下一句話來時併成一輪去答；答完後對舊 id 的 `listen` 拿得到答案；那一輪的 `done` 事件 ids 含舊的與新的。
3. 不自己重跑、不重跑做到一半的工具（跟正常停一樣；董事長沒要求自動續跑）。
4. fsm 與 eca（無畫面那條）都成立；eca 那條下一輪送給 CLI 的話裡要含被切掉的那句。
5. 沒被切掉的情形（正常停、正常答完）行為不變，`save.json` 讀舊格式不壞（沒有新欄位的舊檔照常 restore）。

## 做法（建議；有更好的做法先來信）

- `save()` 多寫一種 group：`where: 'running'`，內容是 `self.round` 當下的 ids／added／entries（用現成的 `group_out`）。
- 一輪開始（ids 定了、話進了 history）時存一次；輪裡每次 history 有新增（assistant 那則、每個工具結果）之後存一次——這樣磁碟上那份永遠是「最後一步做完」的樣子。`save()` 每次寫整份 history，留意別在鎖裡做重的事、別讓存檔次數隨工具數爆掉以外的成本（量一下：一輪 10 個工具時多幾次寫、多幾毫秒，寫進回報）。
- `restore()` 讀到 `where: 'running'` 的 group：照 `finish()` 在 stopping 時的同一條路處理（`keep_group`／`merge_stalled`，看現有程式哪個對），reason 用上面那句。最後一則 assistant 帶 `calls` 卻沒有工具結果時，照正常停下時 history 的樣子收（先看正常停留下的 history 長什麼樣，照它）。
- 一輪正常結束時 `finish()` 本來就會 `save()`，那時 `self.round` 已清掉，`running` 那筆自然不見。

## 規範與文件

- agent 規範第 34 條（存什麼）補「正在跑的那一輪也存；再起來時當成停著的輪」，第 26 條補一句「被強殺也一樣」；版號升 Z；`proto9/spec/aos/map/` 對應那頁記出處（原話第 461 段、這頁）。先看 `proto9/spec/aos/README.md` 的版號表怎麼記。
- `proto9/experiments/agent-1207/docs/自己定的.md` 記兩個自己定的：reason 的字、什麼時候存。

## 測試

- 在 `proto9/experiments/agent-1207/tests/` 照現有寫法加一節（看 alt/main 實測用的手法：`fake-llm` 的 `slow`、對行程 `kill -9`、再 start）：fsm 一例、eca 無畫面一例、工具做到一半被殺一例、舊格式 `save.json` 一例。
- 八套都要 0 FAIL，數字只增不減。基準以開工當下 HEAD 在乾淨副本跑出來的為準（12-12 14:40 前後是 run.sh 2109、tool 206、aos 108、install 153）。

## 範圍

可以改：`proto9/experiments/agent-1207/agent.py`、`agentround.py`、`tests/` 底下新增或既有的一節、`run.sh`（只為了掛新的一節）、`docs/自己定的.md`、`proto9/spec/aos/` 的 agent 規範檔與 `map/` 對應頁、`README.md` 的版號表那一列。別的檔要動先來信（alt/main 同時在改 mail 與 eca 的檔：`agentmail.py`、`mailspool.py`、`ecaa2a.py`、`eca-llm`、`builtin/mail_notify` 不要碰）。
