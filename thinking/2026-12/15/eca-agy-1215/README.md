把 agy（Antigravity CLI，Orchestrator (Argon)）做成一隻 eca 的入口：做得到，暫存區已跑通問答、記得上一句、收信讀信、寄信；線 eca-agy-1215。

# eca-agy-1215：agy 當 eca

## 結論（先看這段）

1. **做得到。** 走 agy 自己的 ACP 伺服器（`agy acp`，條款明列允許的介面），每一輪起一次原版 agy，不碰憑證、不走 proxy。
2. **跑通到哪（暫存區小樹，跟 `~/aos9` 分開）**：`agent ask` 問一句——過；問第二句記得上一句——過；系統提示有送進去——過（它引得出 system.md 第一句）；收信（新信叫醒一輪、用 aos 工具 `mail_show` 讀到信的內文）——過；寄信（用 aos 工具 `mail_send`）——過，但是在探針裡驗的（同一條 ACP＋aos-mcp），沒從 eca 本身再寄一次；開畫面（`eca open`）——沒做、沒試。
3. **agy 缺的**：印出模式（`-p`）沒有「這一次掛哪個 MCP」的旗標、也沒有附加系統提示的旗標——繞法是改走 ACP，兩樣都在 ACP 的 session 參數裡給。代價：eca-llm 多一支約 140 行的 ACP 客戶端。
4. **補丁**：改 2 檔、加 1 檔，205 行（含上下文），基底 `6fa25d4`；放在 `~/.aos/scratch/eca-agy-1215/eca-agy.patch`，沒進 repo。逐檔說明見 [02](02-做法與補丁.md)。
5. **要使用者決定的**：(a) 補丁要不要進 main（沒審過）；(b) agy 執行檔的路徑放哪：我用「原始碼夾的 `agent/llm` 那行帶 `--bin`」；(c) 原始碼夾放 `$AOS_HOME/src/eca-agy`（要改 install）還是放外面（不用動 install）；(d) aos 工具要不要一律放行（現在：aos 的工具自動放行、其他要批准的動作一律拒絕）。
6. Argon 共叫了 9 次（上限 12）。

所有新名字（`eca-agy`、`eca-llm agy`、`--bin`、`ecaagy.py`）都是**提議、未審**。

## 分檔

| 檔 | 內容 |
|----|------|
| [01-對照表](01-對照表.md) | eca 要 CLI 給的每一樣：claude 怎麼給、agy 給不給 |
| [02-做法與補丁](02-做法與補丁.md) | 怎麼查、怎麼做、補丁逐檔說明、驗了什麼 |
| [03-怎麼起一隻](03-怎麼起一隻.md) | 一行一行可照抄的步驟；`$AOS_HOME` 要加什麼 |
| [04-沒驗到的與要決定的](04-沒驗到的與要決定的.md) | 沒驗的、副作用、待決定 |

## 暫存區（明天的人從這接）

`~/.aos/scratch/eca-agy-1215/`：
- `eca-agy.patch`——補丁（基底寫在第一行）；`base-commit`——基底雜湊
- `src-orig/`——`git archive HEAD proto9` 原樣；`src-repo/`——改過的抄本
- `home/`——用改過的抄本裝的 home；`src/eca-agy/`——原始碼夾（在 home 外面）
- `run/root`——小樹（已停）；`probe/acp-probe.py`——一次性的 ACP 探針

## 下一步

1. 有人審補丁（尤其 `ecaagy.py` 的權限放行規則與被打斷時的收尾）。
2. 補 `eca open`（畫面）：`ecalib.screen_argv` 沒有 agy 分支，現在會落到 pi 的分支、起不來。agy 的互動模式有 `--conversation <id>` 可接同一段對話，但 MCP 一樣只能從全域設定或外掛給，畫面裡看不到 aos 工具——要另想。
3. 決定上面 5 的四題後，看要不要改 install 出廠一份 `src/eca-agy`。
