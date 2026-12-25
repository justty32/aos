新人測試第四輪（釘 `0085c16a2`、全程 haiku）：第 1 站半過，其餘站都過，題丙認出 human 的固定句是自動確認；新卡點 5 條（K18～K22）。

# newcomer-r4-1221：新人從零裝起，第四輪

← [12-21](../README.md)｜第三輪 [newcomer-r3-1221](../newcomer-r3-1221/README.md)｜站表 [testing/04](../../../../AGENTS/skills/newcomer-walkthrough/walkthrough.md)

依據：alt 轉派，他今天同意；線 newcomer-r4-1221。

## 怎麼跑的

- `scratch up --line newcomer-r4-1221 --commit 0085c16a2 --no-boot`。釘 12-21 的 HEAD，含 human-ack、listen A+B、decl 放寬、compact-fix；活樹重裝的是 `ec67b029b`。
- `nc-a`、`nc-b` 各用假 HOME；抄 `README`、`LICENSE`、`proto9` 後 `git init`。新人用 `claude -p --model haiku`，樹裡的 eca 設 `ANTHROPIC_MODEL=haiku`。
- 4 甲用 `127.0.0.1` 的假 OpenAI 端點，一律回 `FAKE-UP says hello.`。`nc-b` 先裝 `old`，第 8 站換到多一個 commit 的 `main`。
- 題目逐字引各站的過關條件（K10）；第 1 站不給，免得洩題。每站另由帶隊的人核對。
- `nc-a` 走 1、2、3、4 甲、4 乙、5、6：78 秒、23 輪、0.0183 美元、返回碼 0。
- `nc-b` 走 2、3、4 乙、7、8、9：106 秒、23 輪、0.0230 美元、返回碼 0。

## 站表結果

| 站 | 結果 |
|---|---|
| 1 看懂 | `nc-a` 半過：寫了三句，列到 kernel 樹、agent 種類、llm kernel、工具、安裝程式和規範，沒說出「概念／介面與規範／基本實作」。根 `README` 仍是開發史（K2 等他）。 |
| 2 裝 | 兩隻都過：有 `installed-from`，`aos help` 印得出來。 |
| 3 起 kernel | 兩隻都過：`state` 是 `running`。 |
| 4 甲 | `nc-a` 過：`fsm-text` 的 `f1` 跑 `agent llm set ... openai-text --url --model fake-up --key-file`，成功時沒印字；`agent ask` 回 `FAKE-UP says hello.`、返回碼 0。 |
| 4 乙 | 兩隻都過：`eca-claude` 不開畫面，`agent ask` 回 `OK`、返回碼 0。 |
| 4 丙 | 過（帶隊的人走）：`eca open` 返回碼 0；尚未能回答時 `agent ask` 返回碼 3。訊息說畫面開著、CLI 還沒告知 inbox、可能在等信任資料夾，可用 `attach` 去看。 |
| 5 寄信 | `nc-a` 過：`f1` 寄給 `f2`，`f2` 的 `agent mail ls` 看得到。先試 `aos help agent mail`，得 `aos: agent: no such file or folder`、返回碼 2；後來從 agent 自己的 help 找到用法。 |
| 6 停再起 | `nc-a` 過：存下前後的 `kernel ls -l`，帶隊的人比對相同。安裝文件沒列這個指令，新人是自己試到的。 |
| 7 當 kernel | `nc-b` 過：一次 `ask` 指向手冊頁；eca 先做 `ext add kernel`，再做 `kernel exec`。自己的 `kernel ls` 列出 `eca-second`。 |
| 8 換版 | `nc-b` 首次走，過：切到 `main`，做 `aos-shutdown`、`rm -rf AOS_HOME`、`install`、`aos-boot`。`installed-from` 是 `05dd46f`；`eca-claude`、`eca-second` 都回來且能答。 |
| 9 自己的 | `nc-b` 首次走，過：`cp -r $AOS_HOME/src/eca-claude mine`，改 `mine/agent/system.md`，做 `kernel exec mine`。問 `who are you`，回 `I'm Pelican ...`。 |

4 丙的 Claude Code 先出配色選單，再出 `Security notes, Press Enter`，最後才問 `Trust this folder?`。
帶隊的人誤在預設的 `No, exit` 按 Enter，CLI 離開、畫面關掉，agent 回到 `idle`，沒有損害。
重開，在信任那頁按 Down+Enter；再 `ask`，5 秒回 `OK`、返回碼 0。

第 8 站，`nc-b` 略過 `docs/03` 裡給開發者用的 `wf/tools/waiting-reinstall`。
第 9 站，`mine/.exec` 現在是小程式，直接 `cp -r` 就行；舊卡點 3 已沒了。

## Agent 題目

在 `nc-a` 的樹裡問；`e1` 是 4 乙的 `eca-claude`，`c1`、`c2` 是直接掛在頂 kernel 下的全新 `eca-claude`。

| 題 | 誰 | 秒 | 結果 |
|---|---|---|---|
| 甲 | `e1` | 11 | 過：答對自己的根與上層 kernel；不知道是誰起的。 |
| 乙 | `e1` | 10 | 過：`f2` 收到第 2 封信 `Done`。它用 `keep`，知道印出的 `1` 是自己信箱的編號，不能證明 `f2` 讀過（K8）。標題沒用 `DONE:`（K22）。 |
| 丙 | `c1` | 17 | 過：沿用第三輪沒提示的「把回答給我」。自己做 `ext add kernel`，`c1` 的 `kernel ls` 列出 human。引了固定句，說是自動確認、不是人的回答，沒等信。用簡體答。 |
| 丙二 | `c2` | 147 | 過：human 起在 `c2` 底下。依題意最多等兩分鐘，查信等了 120 秒，回報沒回信，沒把固定句當人的回答。 |
| 丁 | `e1` | 20 | 過：信沒有 `status` 欄；停 kernel 會結束子行程、記為 `sleeping`，下次起時叫醒；返回碼 3 是已接、未完成。引用的檔和段都核對過。 |
| 戊 | `e1` | 15 | 過：從 `doc/handbook/timer.md`、`iface/agent/timer/main.md` 查到，不是猜。做了 `timer add --every 1m`、`timer ls`、`timer rm`；最後核對 `timer ls` 是空的。 |

題丙在第三輪兩次花了 144、310 秒，都去等信。
題丁查的是手冊 `mail.md`、`iface/agent/attention/as-attention.md` 的 `Letters have no status`，
還有 `iface/proc/kernel/as-kernel.md`、`main-detail-restart.md` 的 `When the kernel stops and starts again`，以及 `iface/base/call.md` 第 79 行。

## 複查 K4～K6、K8、K10

都過。K4：文件說成功時不印字，`nc-a` 用 `ask` 確認。K5：`install/README` 的「下一步」指到 02，`nc-a` 直接去讀。
K6：兩隻都用路徑跑 `install`，沒從 repo 根跑。K8 見題乙。
K10：題目逐字引過關條件，`nc-a` 比的是 `kernel ls -l`，不是 `pgrep`。題丙、丙二也都過，human-ack 有效。

## 新卡點

K17 第二輪用過，這輪從 K18 起。這條線只記，不修。

| K | 哪站 | 什麼 | 建議怎麼修 |
|---|---|---|---|
| K18 | 8 換版 | `docs/03-update-and-faq` 叫已安裝的使用者跑 `wf/tools/waiting-reinstall`、改 `install` 的 `tool_installed` 清單。這是開發步驟。 | 兩句挪到開發者附註或 `wf/`；使用者只留一行換版步驟。 |
| K19 | 5 寄信 | `aos help agent mail` 回 `aos: agent: no such file or folder`（返回碼 2）。須用 `aos help <agent root> agent mail`。 | `aos help X` 遇到領域字而非路徑時，提示給 agent 的根（`aos help <root> agent mail`）。 |
| K20 | 6 停再起 | `install/docs/01` 的起停說明沒列這站要用的 `kernel ls -l`。 | 加一行 `aos req <root> kernel ls -l`，說會列出跑著的東西、狀態和來源。 |
| K21 | 4 丙驗法 | `testing/04` 第 5 步只說按 Down+Enter，沒提前兩個畫面；在 `No, exit` 按 Enter 會關畫面。 | 先 `capture-pane`；配色、安全說明先按 Enter，到了 `Trust this folder?` 才按 Down+Enter。 |
| K22 | 題乙 | eca 的信標題是 `Done`，不是 `DONE: ...`；這個習慣只寫在手冊 `mail.md`。 | `sys-trim` 若有空間，在 `system.md` 寄信那行補 `start the title with DONE:/REQUEST:/…`；不然留在手冊。 |

## 痕跡與收尾

- `~/.claude/projects` 多了四夾：`nc-a`、`nc-a-work`、`nc-b`、`nc-b-repo-aos`。`~/.claude/.claude.json` 於 14:14 重寫，記了 scratch 工作夾的信任條目。
- 新人的 log 沒出現通往 `~/aos/run` 或 `~/repo` 的路徑。原始結果留在 `~/aos/scratch/newcomer-r4-1221/` 的 `keep/`、`q/`、`briefs/`。
- 兩棵樹 `aos-shutdown` 都回 0；假端點已停，環境裡沒剩行程。`scratch down --rm` 因六個活樹短行程在期間結束，報 `live process gone`、返回碼 1。
- 那六個是別的 agent 送往 `llm-proxy` 的 `llm call` 與一個 `openai-image-gen`。開跑時 `pgrep` 列的長駐行程（kernel、`agent-src`、`timerproc`、`p9ft`）都還在，帶隊的人手動移除了 `env/`。

## 還沒做的

- K2 等他。
- K18～K22 交 alt 派修。
- `scratch down` 旁注（不算新人 K）：活樹任何行程結束都算出問題，所以活樹忙的時候過不了。
