這份是「路人第一次試 aos」的走查入口：假設 proto9 轉正，從 GitHub 看到、讀 README、安裝、起第一個 kernel 與第一隻 proc，到請 agent 當 kernel、開始自己做，每一步期待什麼、現在給什麼、差在哪，以及轉正後的樣子與先後（只想，沒施工）。

# 路人試用 aos（12-14 晚）

← [2026-12-14](../README.md)｜線 passerby-1214｜只想：沒動 README、規矩、工具、活樹；日索引那一列沒加

## 他排的路

原話逐字在 [00-原話](00-原話.md)：對窗口說的一段（第 698 段），加上他直接對這條線接著說的六句（窗口還沒錄）。

1. 在 GitHub 看到，讀 `README.md`；知道理念與組成（概念、界面與規範、一套基礎實作），發現這是讓你 DIY 自己 agent 框架的工具包。
2. clone，`tool/install.sh xxx`；xxx 是安裝的地方，把 `AOS_HOME` 設成那裡。
3. `$AOS_HOME/bin/aos-boot yyy` 起最初始的 kernel。
4. `bin/aos req yyy kernel exec $AOS_HOME/src/eca-claude` 起第一隻；README 當場逐字解這句，再講 `--cwd`、`--name`。
5. cd 到 `yyy/kernel/procs/kkk`，`bin/aos req . agent ask "hello how are you"`；第一次先 `aos eca open -a`。
6. 示範跟 agent 說：請它成為 kernel（有限制 namespace 的那種），在它底下掛另一隻 eca。

第 6 點之後他還沒說；再往下（自己做）是我推的。

## 結論

1. **第 2～5 點的零件幾乎都在，缺的是他說的名字與把它們接成一條路的字。** 暫存夾實測：`proto9/install/install xxx` 0.3 秒、3 MB、只寫 xxx；`$AOS_HOME/bin/kernel yyy` 起得了 kernel；`aos req yyy kernel exec …`、cd 進本體 `aos req . agent ask "…"` 都是現行叫法，只設 `AOS_HOME`、用全路徑就行。沒有的：`tool/install.sh` 這個位置、`aos-boot` 這一支；`aos eca open -a` 現在要寫成 `aos exec ./eca open -a`。
2. **第 1 點（看到、看懂）幾乎沒有。** 根 README 是寫給我們自己的現況筆記，還列著已刪的 `docs/`、`impl_cpp/`；三個組成實質都有，卻沒有一頁說成三樣；「讓你 DIY 的工具包」全 repo 沒有一句。
3. **照現在裝完印的下一步走會斷。** 它叫人跑 `aos9-up`；新機器上退 2（沒有 `conf/<名>.env`），而且它要的 `conf/`、`run/` 在 xxx 的上一層。他說的 `aos-boot yyy` 剛好繞開。
4. **第一隻是全開的 eca-claude。** 要 tmux 與登入好的 Claude Code；什麼都不問；系統提示寫著我們自己的筆記路徑；不給 `--cwd` 時工作夾是它自己的本體。不用帳號的假模型 alice 現成能跑，沒被擺在路上。
5. **第 6 點有一半還沒有東西。**「成為 kernel」「掛另一隻 eca」現成，給 agent 讀的 `doc/agent.md` 有寫。「有限制 namespace 的那種 kernel」沒有：原型有的是每個原始碼夾自己帶一份清單（`S/kernel/ns`，靠 bwrap），規範沒有，`agent.md` 沒提。
6. **「自己做」是賣點，卻是最沒路的一段。** 把範例夾複製出來就壞（實測退 126），手改四處才行；第 6 點的 agent 要加 namespace 清單也會撞上這件事。介面檢查程式與測試 12-14 都刪了，照規範自己做一套的人沒有東西可以對。
7. **裝出去與 clone 下來的東西帶著我們自己的痕跡。** 名字（proto9、agent-1207、aos9-up）、46 KB 的開發紀錄當 `doc/README.md`、替某一個網頁聊天站做的原始碼夾；repo 裡 93% 的檔是上一代與開發紀錄；路人用 Claude Code 打開 clone，會被 `CLAUDE.md` 帶去照我們內部的開場規矩走。

## 提案（摘要；名字都只是提案，他說過的字標 ★）

- **根目錄**：`README.md`（門面）、`LICENSE`、`spec/`（概念一頁＋規範）、基礎實作一夾、出廠原始碼夾一夾、`tool/`★（`install.sh`★ 等）；開發用的 `AGENTS.md`、`wf/`、`thinking/` 留著、README 一句帶過；`proto8/` 退場。見 [04](04-轉正後的樣子.md)。
- **README 十一節**：一句話與一棵樹 → 是什麼不是什麼 → 三個組成 → 安裝★ → 第一個 kernel 與第一隻 proc★ → 訪問它★ → 請它當 kernel、掛另一隻★ → 沒有 Claude Code 也能試 → 做你自己的 → 現況與限制 → repo 裡還有什麼。見 [04](04-轉正後的樣子.md)。
- **安裝**：`tool/install.sh xxx`★ 照現在的複製做法，多三件：先查前提、印的下一步換成他那兩句、出廠內容換成給陌生人的。三個夾：xxx（裝的）、yyy（跑的）、你自己的夾（你寫的 agent、工具、金鑰）。見 [05](05-安裝腳本與第一次使用.md)。
- **第一次使用**：照他排的六點走，後面接「複製範例改成自己的」與往下的幾條。`aos-boot` 的邊緣狀況也在 [05](05-安裝腳本與第一次使用.md)。

## 要他拍板的（只問方向；背景在 [06](06-順序與要拍板的.md)）

1. proto9 轉正，是不是照他 11-09 說的「大型的精心審查和大修……結束之後才能轉正」？
2. 「有限制 namespace 的那種 kernel」是哪一種：它底下起的一律關起來，還是照現在各夾自己帶清單？陌生人的第一隻 eca（全開的那隻）要不要也關？
3. 「自己做」要對到哪一層喊話：自己的 agent 與工具，還是到「照規範自己重寫一套」？後者要有東西可以對，而檢查程式與測試今天剛刪。
4. 開發用的東西（`wf/`、`thinking/`、`AGENTS.md`、原話）轉正後留在同一個 repo 嗎？`proto8/` 刪不刪？
5. 門面 README 只寫繁體中文，還是要有英文？
6. 帶版號與日期的名字（proto9、agent-1207、aos9-up 這一家）轉正時換不換；`aos9-up`／`down`／`switch` 與 `conf/` 那套跟 `aos-boot` 是並存還是被取代？

### 他的回答（12-14 晚，逐字）

「1.對。2.底下起的一律關，當然，各家有各家的實作，只是我們這邊的實作就先這樣。3.不用管人家怎麼做。4.都要刪...其實我覺得應該會拆成兩個repo，一個aos，一個aos-private。5.只寫英文，然後可以仿照常見的那種，添加不同語言的連結。6.要換，到時候aos9都會變成aos。」

- 1：照 11-09，大審大修完才轉正。
- 2：namespace kernel 底下起的一律關起來（這是我們這邊的實作）。
- 3：「自己做」不教到「照規範重寫一套」。
- 4：開發用的東西不放在公開 repo，拆成 `aos`、`aos-private` 兩個 repo；`proto8/` 刪掉。
- 5：門面 README 只寫英文，照常見做法放其他語言的連結。
- 6：要換名字，aos9 一律改成 aos。接著他說：「以後應該會用aos-boot和aos-shutdown取代」——`aos9-up`／`down` 那套由 `aos-boot`、`aos-shutdown` 取代。再接：「然後既然以後是直接aos-boot固定起一個root kernel，那conf/xxx.env這套也不需要了。」——`aos-boot` 固定起一個 root kernel，`conf/*.env` 那套跟著拿掉。

## 分檔

| 分檔 | 內容 |
|---|---|
| [00-原話](00-原話.md) | 他的原話逐字、他排的路、引到的舊原話 |
| [01-看到與看懂](01-看到與看懂.md) | 第 1、2 步：GitHub 與 README、理念與三個組成 |
| [02-安裝與第一隻](02-安裝與第一隻.md) | 第 3 步與第 4 步前半：安裝、第一個 kernel、第一隻 proc、訪問它；暫存夾實測 |
| [03-請agent當kernel與自己做](03-請agent當kernel與自己做.md) | 第 4 步後半：請 agent 當有限制 namespace 的 kernel、掛另一隻 eca；開始自己做 |
| [04-轉正後的樣子](04-轉正後的樣子.md) | 根目錄、README 大綱 |
| [05-安裝腳本與第一次使用](05-安裝腳本與第一次使用.md) | 安裝腳本、三個夾、`aos-boot` 的邊緣狀況、第一次使用的路線 |
| [06-順序與要拍板的](06-順序與要拍板的.md) | 先後、六題的背景、跟他說過的話相衝的地方 |
