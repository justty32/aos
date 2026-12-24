open-yield-build-1224：人在終端機開畫面（`aos call X eca open -a`）時，忙著的 Claude agent 約 1 秒讓位、那一輪留著、離開畫面後自己接著做；蓋好、真的 haiku 試過，還沒裝進活樹。

# open-yield-build-1224：蓋「人一開畫面 agent 就讓位」第一部分

← [2026-12-24](../README.md)｜計畫：[open-yield-1224](../open-yield-1224/README.md)｜規範：`proto9/spec/agent/eca/yield.md`、`eca/impl/yield.md`

## 他會看到什麼不一樣

- `aos call X eca open -a`：以前 agent 正在忙就拒絕，現在約 1 秒進到同一段對話的畫面。
- 畫面最下面一行、`agent status` 都有一句英文：剪了一輪、幾封在等、什麼時候會跑。
- 他在畫面裡時，排隊的信不會灌進來；在畫面裡打字也不會放它們進來。
- `/exit` 之後，被停的那一輪先自己重跑（附一行提醒：先看做到哪，別重做），再輪到排隊的。
- 不離開也行：沒有動靜滿 10 分鐘，或用原有的 `agent ctl retry`，那一輪會送進畫面裡跑。
- 他在畫面裡按 Escape 停掉那一輪：不丟，等離開畫面再跑。
- `ask -k`、`listen` 的人等得到真的回答；沒加 `-k` 的 `ask` 退 3，印原因與 id。
- 沒有新指令。`--wait`、agent 自己發的 `eca open`、codex、pi、agy 照舊拒絕或等。

## 怎麼做的

- 先確定畫面開得成、名額有著落，才停手；拒絕時什麼都沒動。名額滿時直接接走被停那次呼叫的名額（kernel 的 `adopt … --how screen`）。
- 停手用 SIGTERM，3 秒不走才整棵收掉；等舊的 CLI 全走了才開畫面，免得兩個 CLI 寫同一段對話。
- 留著的那一輪存檔，agent 重起、被 kill -9 都還在。
- 程式：`lib/agent/eca/agentyield.py`；身體那邊只多「外掛可以叫迴圈先別開新的一輪」（`agentround.py`、`agentsave.py`、`agentctl.py`）。

## 冷審與試做抓到、已修的

- 開到一半剛好停 agent，會留下沒人管的畫面（最重的一個）。
- 存檔失敗時會永遠卡住；送不進畫面的那一輪每 10 分鐘重送一次；tmux 被砍後馬上重開可能有兩個 CLI；`ctl cancel` 之後還擋著。
- `/exit` 選「move to background」：背景那份是新的對話 id，它的 hook 卻把 agent 記的 id 蓋掉，下一輪就被拒。現在 hook 不理背景那份。這個洞本來就在，跟讓位無關。

## 驗了什麼

- 假 CLI：`proto9/test/run <home> --only eca-yield eca-yield-more eca-yield-faults eca-adopt-how`（67、91、42、40，全過）；`eca-relay` 等 12 套旁邊的也過（總數見 commit）。
- 真的 haiku（暫存樹，Claude Code 2.1.357），全過、沒有一輪丟掉、步驟沒重做：
  - 整套驗收，沒關盒子與關進盒子（走轉接）各兩次以上：開畫面約 1 秒，`/exit` 後先重跑再排隊，每個人都拿到真的回答。
  - 誤開：5 秒就 `/exit`，整件事 61 秒，沒被打斷的一次 67 秒（重跑不重做做到一半的 `sleep`）；重跑那次 0.002 美元。
  - 10 分鐘沒動靜：真的等滿，600 秒放行，先送被停的那一輪。
  - 名額滿、畫面名額滿（拒絕、不剪）、compact 中、子 agent、背景工作、兩個終端機同時開、Escape、`ctl cancel`、信、看門狗。
  - agent 停掉或 kill -9、開到一半停（四個時間點）、tmux 被砍後馬上重開、`/exit` 選「move to background」（五次）。
- 沒試：codex 只用假的試過拒絕，pi、agy 沒試；haiku 以外的模型；沒掛 eca-a2a 的畫面選「move to background」；畫面裡 `/clear` 之後 hook 跟著換（只有假的測過）。

## 自己選了什麼（沒問他，都能改）

- 打字不算放行：驗收寫「信不會灌進來」，所以只有離開、10 分鐘沒動靜、`ctl retry` 三種會放。
- 10 分鐘是一個常數（`YIELD_QUIET_S`），不做成設定。
- 被停的那一輪單獨先跑，不跟排隊的併在一起。
- 停著時 agent 重起：排隊的也自己跑，不必等下一封信。
- 被人按 Escape、或送不進畫面的，不再算那 10 分鐘。
- 正在 compact 時開畫面：compact 算失敗，歷史不變；要的人看到 `llm failed: cancelled`。

## 沒做、還沒定的

- 被停的那次呼叫沒有用量紀錄（CLI 被停就不印），帳上會少一點；沒動帳本與上限。
- 別的呼叫者要不要也能讓 agent 讓位：沒開。`eca open --yield` 是兩支程式之間的字，不擋人發，但能發的人本來就能 `ctl cancel`。
- 被停時 CLI 底下的子 agent、背景工作會沒；重跑時模型自己看，可能重做一部分。
- 選「move to background」的那份會自己繼續動，可能與重跑的那一輪碰同一批檔。關在盒子裡的跟著盒子結束；沒關的比 agent 活得久，要 `claude stop <id>`。
- 讓位中 `ctl cancel` 掉那一輪，對話裡仍看得到沒做完的事，模型之後可能自己接著做（試兩次都這樣）；沒查一般的 `ctl cancel` 是不是也這樣。
- 有一次在畫面那一輪還在跑時打 `/exit`，畫面沒關，下一封送不進去，停成 `waiting:`；沒重現、沒找到原因。
- 看門狗把讓位中的 agent 看成正常，讓位多久都不會說。
- 第二部分（codex、pi）沒做。
