lib/agent/eca 的每支模組做哪件事，分 eca-llm 那邊與 agent 那邊。

← [入口](../README.md)｜涵蓋：模組｜下一份 [02-choices](02-choices.md)

## 模組

eca-llm 那邊（照它走的路）：

- `ecallmscreen.py`：畫面開著、帶 eca-a2a 時：把這輪的話放進畫面裡的 CLI，放不進就擋；CLI 還沒報收件口時看一眼畫面，停在 Claude Code 的信任資料夾問題上就把原因說明白。
- `ecallmturn.py`：畫面外的一輪：讀對話 id、掛 guard、帶 claude 時的 settings 與回顧，起一次 CLI，讀 codex、pi 的回覆；agy 走 `ecaagy.py`。
- `ecallmclaude.py`：Claude Code 那一次：跑（一輪走 stream-json、compact 與沒有 `AOS_AGENT_SELF` 的照舊一次 json）、`--resume` 找不到對話時換成新的（`ecaclaudellm.lost`）、每個 result 記一行用量、回覆（好幾個 result 用空行接起來、用量加總；compact 時是摘要）。
- `ecallmstream.py`：stream-json 那一次在 `eca-llm` 這一邊：有 CLI 留著、對話相同、現在起也會是同樣起法，就把這通交給它；不然先收掉它（X/log 說哪一樣不同），再起 keeper、交這通、拿回覆。
- `agentkept.py`：agent 這邊看「答完還留著的 CLI」：status 的 `background:` 行（兩通呼叫之間也在）、`eca close` 收掉它、`eca open`／`agent clear`／`agent compact` 拒絕、agent 停與起與一通取消或超時時收掉；把 `X/eca/own/` 的話收進歷史、發 `background_done`。有紀錄才開一條每秒看一次的 thread。
- `ecallmkeep.py`：keeper，一個 CLI 一個行程（`eca-llm` 自己起的，自己一個 session）：stdin 開著，邊跑邊看 `X/eca/interject/` 有沒有新的話、寫進 CLI，收進去了就標記；寫進去的都答了、沒有輪在跑，就說 `closed`、再看一次、回覆。還有背景工作就不關 stdin，CLI 留著接下一通；沒有就關 stdin。沒人問時 CLI 自己跑的一輪：記用量（`own`）、X/log、`X/eca/own/`。留太久（一個 llm 時限）也由它收。`eca-llm` 或 agent 的行程不見了就把 CLI 收掉。
- `ecainterject.py`：`X/eca/interject/` 這個夾的讀寫，兩邊共用。
- `ecallmrun.py`：畫面外起 CLI 的唯一一處（`spawn`；agy 例外，在 `ecaagy.py`）、跑到結束、取輸出的尾巴。
- `ecallmslot.py`：eca kernel 這邊：eca 的 llm 行寫了 K（`eca-llm <cli> --eca-kernel <K> …`，`eca-llm` 存進模組值 `kernel`）時 CLI 前面套 `aos-eca-run --eca-kernel <K> <cli> --`（`wrap`，`ecallmrun.spawn` 與 `ecaagy.py` 用），它自己拒絕（75、125 加一行 `eca-run: `）時說 `no eca slot: …`（`refused`）。llm 行沒寫 K 時也套 `aos-eca-run <cli> --`，不拿名額，只為了給 CLI 記憶體上限（`limited`，只在 Linux；畫面那邊由 `agentecaopen.py` 套）。
- `ecallmusage.py`：記用量的那段（`X/eca/usage.jsonl`、Claude Code 回的 usage 換成我們的欄位）。
- `ecaargv.py`：各 CLI 一次的 argv（一輪的、畫面的）與接上 aos-mcp 的旗標。
- `ecalib.py`：`eca-llm` 與畫面共用：對話 id 的讀寫、`X/eca`、給 CLI 的環境；`ecaopts`、`ecascreen` 的名字也從這裡轉出（`ecalib.split_llm` 等照舊）。
- `ecaopts.py`：`eca-llm` 的旗標（`own_opts`）、agent 自己放的旗標、把 agent 的 llm 那行拆開（`split_llm`、`a2a_of`）。
- `ecatmp.py`：CLI 的暫存夾（`TMPDIR=/tmp/aos-eca-<10 位>`，每隻 eca 一個）：挑哪個、沒有就建、十天沒動的清掉、agent 停時空的拿走。
- `ecaquiet.py`：讓位後的安靜時間（`X/eca/conf.json` 的 `quiet_s`）與顯示的字。
- `ecascreen.py`：畫面的所有 tmux 動作：命名、接上、開啟、設鍵、查還在不在、讀字、送鍵、關閉。
  關閉＝停它自己的 tmux 伺服器，等 CLI 結束（CLI 起的、關的這幾秒裡還是它子孫行程的，連它們這時起的，凍住再一起收掉；CLI 自己先結束、tmux 已經不在也照收；pane 的 pid 連開始時間一起記，不會打到換了人的 pid），再移除留下的 socket。別處不直接叫 tmux，Windows 只換這一檔。
- `ecamedia.py`：把這輪的圖交給 CLI（只有 claude）。
- `claude/ecaclaudemerge.py`：`--merge-settings F`：檢查人的 settings 檔、併在 aos 寫的底下（aos 的贏）。
- `guard/ecaguardrules.py`：護欄的 `conf.json`：規矩名、怎麼讀、哪幾條關了。
- `ecaagy.py`：agy 那條路：經 `agy acp`（JSON-RPC）跑一輪，讓中途說的話也能接進這一輪。
- `ecaagyjoin.py`：透過 `X/eca/interject/` 讀取中途說的話，逐句送進 agy；收進去就標記，最後加總每次回覆的用量。
- `ecasleep.py`：`eca-sleep` 的共用部分。

agent 那邊（`agent.Agent` 的 mixin，`agenteca.PLUG` 列出）：

- `agenteca.py`：`X eca open|close|watch|peek` 的字與 `eca open`（畫面已開、等模型呼叫結束），eca 這個 plug。llm 是 agy 的沒有畫面（`ecalib.NO_SCREEN`），`open` 先拒絕、退 1，不查 PATH。
- `agentecaopen.py`：`eca open` 起什麼：照哪一行 llm 開、對話與它的記號、在畫面的 tmux 裡起 CLI。
- `agentecacall.py`：畫面與畫面外的模型呼叫不同時跑：`llm_begin`／`llm_end` 記下呼叫在跑，`eca open` 只在沒有呼叫時開（`screen_claim`）。
- `agentecapeek.py`：`eca watch` 與 `eca peek status|usage`。
- `agentecaslot.py`：畫面的名額（只在 eca 的 llm 行寫了 `--eca-kernel <K>` 時，K 取自 `open_line` 的 `a2a_of`）：`eca open` 開 tmux 前自己向 K `take … --how screen`、窗格的指令前面套 `aos-eca-run --eca-kernel <K> --adopt`、等 K 以 0 結束這條請求（交棒）、沒等到就還名額關畫面；`peek status` 的 `slot:` 那行（讀 `X/eca/slot`）。對 K 的連線用 `kernel/ecakconn.Conn`。
- `agentinterject.py`：中途插話的 agent 那邊：一輪畫面外問模型時（`llm_begin('round')`）起一條執行緒，把這時說的、可以接的話交到 `X/eca/interject/`，看到 CLI 收進去的標記才把它從收件匣搬進這一輪；問完（`llm_end`）最後看一次再清掉這夾。
- `agentscreen.py`：關畫面交給 `ecascreen.close`；agent 停時也關，畫面不在時重跑被它停下的那輪；一輪取消或逾時就送 Escape，人按 Escape 停了那輪就丟掉（`eca-a2a/ecaa2aesc.py`）。
- `agentreset.py`：額度用完停下的那輪：告訴寄話的人、重置後自己接著做一次。自己一個 plug（不在 `agenteca.PLUG`），掛點 `round_end`、`reply`、`up`。
- `ecareset.py`：純文字的那半：是不是額度用完、幾點重置（各家 CLI 的寫法）、`resume_at_reset` 怎麼讀。
- `agentclaude.py`：agent 那邊（eca 的 `PLUG` 列出的 mixin）：llm 照現在跑的樣子（`llm_seen`，`eca_cli`／`eca_a2a`／claude 的預設都看它）、帶不帶 claude 的唯一判斷 `claude_on`、叫 llm 的 argv 裡 eca-llm 的旗標（`eca_flags`，掛點 `llm_argv`：先拿掉行裡手寫的我們的旗標，再由 agent 自己加；本體的 `agentext.llm_run_argv` 在 agent 的鎖裡讀同一行再交給它）。
- `eca_ext.py`：agent 那邊（eca 的 `PLUG` 列出的 mixin）：帶 eca 對 ext 清單、llm argv 與呼叫的影響：`X ext add eca` 放 `X/eca/`（`eca_take_on`）、起來時放 `X/eca/.exec`（掛點 `ext_loaded`）、`ext rm eca` 與 `agent ext rm llm-self` 的提示、eca-llm 沒有 `AOS_AGENT_SELF` 時拒絕（掛點 `llm_selfless`）、eca-a2a 帶不帶（`a2a_on`、`ext_a2a`）。
