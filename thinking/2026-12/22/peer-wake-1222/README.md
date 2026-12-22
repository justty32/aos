這份記 12-22「港口模型真醒一次」：在暫存樹讓跨機的信叫醒港口的模型、看它做事，查以前為什麼沒醒，改了一處 peer-setup，最後是給窗口在活樹上跑一趟的步驟。

# peer-wake-1222：港口的模型真的醒一次

依據：他的原話（12-22 選「港口模型真醒一次」）。

**結論：港口的模型會醒，也會照提示做事。暫存樹上醒了四次，四次都做對了。活樹上從沒醒過，不是被擋住，是 12-17 以後沒有一班定時的船載過信：模型只在「定時的船、有貨」時才被叫，手動跑的 `sync` 不叫它。**

## 在暫存樹做了什麼

兩棵暫存樹（`comp-wsl`、`manjaro`，各自一份 7ad28d4c9 的安裝），一個本機的空 git repo 當 hub，用 `peer-setup` 架兩個港口，每 2 分鐘一班。
模型用 haiku，帳號跟活樹港口一樣用 `--env CLAUDE_CONFIG_DIR=~/.claude-alt` 指過去（只指路徑，沒抄任何登入檔）。真的 aos-hub 沒碰。

| 試的 | 結果 |
|---|---|
| comp-wsl 的 main 寄一封到 `manjaro/root/main` | 下一班定時的船先叫醒港口的模型，它只看到信封（寄件人、收件人、號碼、大小），回一句「信封正常，不動作」；120 秒後船開，對面下一班收到 |
| 對面回信（`--re 1`） | 對面港口的模型也醒了，一樣回一句不動作；回信回到 comp-wsl，`re` 是 1 |
| 往 hub 推一個壞掉的貨櫃（來的方向） | 卸貨時程式說給模型聽；模型自己跑了 `status`、`ls`，沒 hold，寄一封信給窗口講清楚看到什麼、做了什麼 |
| 殼的那道牆（CLI 2.1.354，照 12-17 那 18 行） | 擋 12 行、跑 6 行（都是准的），`pwn/` 是空的，跟 12-17 在 2.1.351 一樣 |
| 港口放到 eca kernel 底下、用一次性 timer 開船 | 模型照樣醒、照樣回一句；eca kernel 帳本多一行（turn，沒等，4.3 秒） |

花費：每次醒來約 0.002～0.005 美元（haiku）。紀錄在 `~/aos/scratch/peer-wake-1222/evidence/`（兩隻模型的對話、兩邊的 log、帳本、給窗口那封信）與 `t/`（殼的試驗）。

## 以前卡在哪

- **帳號額度**（12-17）：那時港口用根 kernel 的環境，共用的帳號額度用完。現在活樹港口的行程已經帶 `CLAUDE_CONFIG_DIR=~/.claude-alt`，這條已經不是問題。
- **殼的那道牆**（15-上線.md:48）：CLI 換版要再試。今天在 2.1.354 再試，一樣擋得住。
- **真正的原因**：活樹港口的 log 從 12-17 到今天只有 `received 1`（12-17）與 `received 0, sent 0`；12-17 那封測試信是手動 `sync` 送的。模型只在定時的船有貨時被叫，所以一次都沒醒。活樹港口的 `save.json` 裡 `n` 是 0。

## 改了什麼（sol9 寫，opus 審）

活樹每隻 eca 的 llm 行都手動加了 `--eca-kernel`（換版清單第 10 項），港口也有。可是重跑 `peer-setup`（換版筆記建議重跑，把舊連結換成小程式）會照樣板重設 llm 行，把它悄悄拿掉。

- `proto9/tool/peer/peer-setup`：加 `--eca-kernel <K>`，放在 `claude` 後面；重跑沒給這個選項時，沿用正在跑的那隻 llm 行裡的 K，並印一句 `keeping --eca-kernel …`。註明港口的 llm 行不能加 `--dangerously-skip-permissions`（那道牆就是 CLI 的權限檢查）。
- `proto9/tool/peer/docs/01-setup.md`、`02-eca.md`：各加一兩句。
- `proto9/test/base/peer-setup-kernel.sh`（列進 `proto9/test/run`）：不起 kernel，五條：沒給、給了放的位置、沒有跳過權限、從一行讀出 K、相對路徑被拒。

怎麼驗：`proto9/test/run <home> --only peer-setup-kernel peer-link` 10 過 0 敗；在暫存樹用 repo 這支重跑兩次（先給 `--eca-kernel`，再不給），第二次印 keeping、llm 行還在，原始碼夾的 `agent/llm` 也有；end-check 沒有這次的檔。

## 給窗口：活樹上跑一趟

換版窗口過後、樹回來了再做；家機的港口（`~/aos/peer/comp-wsl`）要在跑。用的是真的 aos-hub。

0. （可選）裝了含這次的版本後，重跑一次把舊的 `.exec` 連結換成小程式，應該印 `keeping --eca-kernel …`：
   `AOS_HOME=~/aos/home aos-peer-setup manjaro --self comp-wsl --root ~/aos/run/root --ports ~/aos/peer --repo git@github.com:justty32/aos-hub.git --window ~/aos/run/root/kernel/procs/repo-aos/kernel/procs/alt`
   **裝的還是舊版就不要重跑**，舊版會拿掉 `--eca-kernel`。
1. 先看：`aos req ~/aos/peer/manjaro agent llm` 有 `--eca-kernel`、沒有 `--dangerously-skip-permissions`；`aos exec ~/aos/peer/manjaro/peer status` 沒擋著；記下
   `python3 -c "import json;print(json.load(open('$HOME/aos/run/root/kernel/procs/peer-manjaro/agent/save.json'))['n'])"`（現在是 0）。
2. `aos exec ~/aos/peer/manjaro/peer ls` 挑一個家機上會回信的門牌，寄一封短信過去（內文請它回一行）。
3. 開一班定時的船（**不要手動 `peer sync`，手動的不叫模型**）：
   `aos req ~/aos/peer/manjaro agent timer add --name peer-wake-test --after 1m -t 600 -- '$AOS_HOME/bin/aos' exec /home/guanyu/aos/peer/manjaro/peer sync`
   只跑一次、跑完自己消失；不想加 timer 就等 `peer-clock`（最多 30 分）。
4. 大約 4 分鐘內要看到：
   - `n` 加 1；`save.json` 最後一段是「A ship to manjaro sails in 120 s with 1 letter(s)」與模型回的一句（信封正常、不動作）；
   - 港口的 log（`~/aos/peer/manjaro/peer/log`）約 2 分鐘後有 `sent 1`；
   - `~/aos/run/root/kernel/procs/eca-kernel/eca-kernel/ledger/` 當天的檔多一行，`from` 是 peer-manjaro；
   - 窗口沒收到信是正常的（沒事它不寫）。
   沒醒：看 `aos req ~/aos/peer/manjaro agent status`，用 `peek status` 看名額是不是在排隊，再看有沒有額度的錯誤。船還是會照開（照設計）。
5. 家機那邊：它下一班收到；收件的那隻回信時，家機港口的模型也該醒一次（看家機 `peer-comp-wsl` 的 `save.json`）；回信在這邊下一班（最多 30 分）到。

## 順手看到的

- 活樹的 `~/aos/peer/manjaro/peer/.exec` 還是 12-18 的連結（指進 `~/aos/home`）；照常能用，重跑 peer-setup 會換掉（第 0 步）。
- 活樹港口的系統提示是較舊的版本（信封那句多一個 status），重跑也會換成新的。
