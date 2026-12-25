修了新人第一輪的卡點 K1、K3～K8、K10（文件、安裝印的字、系統提示、錯誤訊息；K1 另讓 eca 認出信任框），還沒做的：第二輪（窗口定、用真模型）驗 K1、K7「一次就過」，K2 等他的大審大修。

# newcomer-fix-1220：修新人第一輪的卡點

← [12-20](../README.md)｜卡點的來源 [newcomer-run-1220](../newcomer-run-1220/README.md)（[卡點.json](../newcomer-run-1220/卡點.json)）｜站表 [testing/04](../../../../AGENTS/skills/newcomer-walkthrough/walkthrough.md)

依據：派工「修第一輪找到的卡點，修在文件、手冊、錯誤訊息、安裝」；newcomer-run-1220「照 05：先修」。

## 每列怎麼修

| # | 修在哪 | 做了什麼 |
|---|---|---|
| K1 | `install/docs/01` 起停段；`install/install` 末尾的 note；`lib/agent/eca` | 01 起停段補：`open` 不帶 `-a` 只開不接；第一次開畫面要答信任框，答之前 ask 退 3，指到 03。安裝印的 note 多兩行同樣的話。程式：畫面開著、CLI 還沒報收件口時，eca-llm 看一眼畫面（`tmux capture-pane`，4 秒內），有 Claude Code 的 “Trust this folder?”（舊版 “Do you trust the files in this folder?”）就把擋住的原因換成「在等信任這個夾的問題：接上（attach 那行）答一次」；看不到照舊。只改錯誤字，結束碼不變、沒有新的字、旗標、檔、status 行（照先例：擋住的原因本來就是一句英文說明；規範 `eca-a2a/impl.md` 記一條）。 |
| K3 | 不用改 | mail v2 已拿掉 `--status`。查了現在的 `mail send`：沒收件人說「give --to, "to" in -j, or --re」，沒標題說標題從哪來（三處）、什麼都沒寄；必要鍵裡 `id`、`from`、`at` 是 send 自己填的。 |
| K4 | `install/docs/02` | `agent llm set` 成功不印字，用 `agent ask` 問一句驗。 |
| K5、K6 | `install/README` 怎麼裝；安裝的 note | 用路徑叫安裝程式就行，不必在 repo 根；下一步看 01、02（有 OpenAI 相容端點：fsm-text 再 llm set）。note 的「see」改指 `docs/02-model.md`。 |
| K7 | `install/system.md`；`handbook/readme.md` | 系統提示多一條：要在你底下起一隻，先加 kernel 這個領域，步驟在 `doc/handbook/kernel-agent.md`，根是 `$AOS_AGENT_SELF/kernel/procs/<id>`。手冊目錄多一列 kernel-agent。 |
| K8 | `lib/agent/agenthelpflags.py` | `mail help send` 多 `stdout` 一行：印的是這封信的號碼（寄件這邊信箱的編號，照規範 `mail/main/send.md`）、沒 `--keep` 不留底；`stdin` 那行補「沒給標題字時第一行當標題」。第一輪記的「對方信箱的號碼」不對，兩邊號碼那次碰巧一樣。 |
| K10 | `testing/04` 起試的第 2 步 | 任務書每站「怎樣算過」照站表逐字抄（第 6 站比 `kernel ls -l`）。任務書本身不進 repo。 |

K2（給外人的根 README）不在這次的範圍：排在他的大審大修之後。K9 第一輪已寫進 testing/04。

## 驗了什麼

- K1 真的走一次：scratch 裡在沒信任過的夾起 `eca-claude`，`eca open` 不帶 `-a`，畫面停在 “Trust this folder?”；`agent ask` 退 3，訊息是新的那句（帶 attach 那行）。沒答信任框（`~/.claude.json` 沒記這個夾）。關畫面後那輪在背後重跑了一次 haiku（「Say OK」一句），之後 kill。
- 比對字串的函式：兩種標題、大小寫、斷行都認得，平常的畫面不認；抓不到畫面回 False、不丟例外。
- `proto9/test/run` 全過（數字見 commit 訊息）；`wf/tools/end-check` 本線的檔沒有不過的。

## 還沒做

- 第二輪（換一隻全新的走同一張站表，K1、K7 要一次就過、不靠提示）：窗口定，用真模型；K7 只改了它先讀的字，沒用模型驗。
- 這些都等換版才進活樹（已記進 next-reinstall）。
