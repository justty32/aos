這份是「新人從零裝 aos」試法的站表與跑一輪的做法：人走的九站、agent 走的五題，加上怎麼把試的那隻關在假家裡起來。

← [入口](../testing/SKILL.md)

依據：他 12-17 newcomer-user-1217 第 8 題選甲（站表正本放這裡）、第 2 題丙、第 3、4 題甲，由來見 [newcomer-user-1217](../../../thinking/2026-12/17/newcomer-user-1217/README.md)；第一輪（12-20）見 [newcomer-run-1220](../../../thinking/2026-12/20/newcomer-run-1220/README.md)。

站表是一把尺：每輪走同一張才比得出變好沒；「怎樣算過」寫成看得出來的結果。

## 人走的九站

| 站 | 做什麼 | 怎樣算過 | 第一輪（12-20） |
|---|---|---|---|
| 1 看懂 | 讀完入口，用自己的話寫三句：aos 是什麼、有哪幾樣組成、裝了會得到什麼 | 三句裡講得出他說的三樣組成（概念、界面與規範、一套基礎實作） | 半過：寫了三句，沒講出三樣 |
| 2 裝 | 照文件裝到自己選的夾，設好 `AOS_HOME` | `$AOS_HOME/doc/installed-from` 在；`aos help` 印得出東西 | 都過 |
| 3 起第一個 kernel | 照文件起 | `aos req <根> state` 回 `running` | 都過 |
| 4 甲 第一隻：手上有 API 端點 | 照「先接一個模型」那一節，起 `fsm-text`、換它的 llm，問一句。端點由顧的那隻在暫存夾起假的（只回固定一句） | `agent ask` 有回答、返回碼 0 | 都過 |
| 4 乙 第一隻：手上有 Claude Code | 起 `eca-claude`，**不開畫面**，`agent ask` 一句小的 | `agent ask` 有回答、返回碼 0 | 都過 |
| 4 丙 開畫面 | `aos req <它的根> eca open`（不帶 `-a`）；顧的用 tmux 送鍵答掉「信不信任這個夾」；再 `agent ask` 一句 | `eca open` 返回碼 0；答完信任框後 `agent ask` 有回答 | 顧的用 tmux 答了信任框後都過 |
| 5 寄信 | 再起一隻，兩隻間寄一封信 | 收的那邊 `agent mail ls` 看得到 | 都過 |
| 6 停、再起 | 停整棵樹再起 | 原來的都回來；`kernel ls -l` 跟停之前一樣 | 都過 |
| 7 請它當 kernel | 請第一隻成為 kernel，在它底下掛另一隻 | 第一隻的 `kernel ls` 列出第二隻 | 沒走 |
| 8 換版 | 照文件那行換版 | 換完 `installed-from` 是新的；原來的 agent 都回來 | 沒走 |
| 9 做一隻自己的 | 把出廠的原始碼夾複製到外面，改系統提示，起來問一句 | 問它「你是誰」，回答裡有改進去的字 | 沒走；已知卡點 3 |
| 10 自己寫 src | 不整夾複製，自己寫一個小 src 夾，起來問一句；答它合不合 agent 界面、怎麼知道、跑了什麼查（不提 decl） | 寫的 src 過 `spec/agent/decl/source.json`（帶隊的用 `test/decl/checker/decl-check` 對從它起的 agent 驗），新人的判斷跟結果一致 | 沒走；第五輪（12-22）加 |

- **第一輪走 1 到 6。** 7 到 9 進階：7 要真模型做對好幾步，8 還沒有字，9 走不通。
- 第 4 站三段：新人至少備一項（OpenAI 相容端點或 eca 支援的 CLI），各走一段（甲、乙），開畫面另算（丙）；假模型不算。
- **4 乙為什麼不開畫面**：試的那隻沒有終端機。`aos exec <根> eca open -a` 在非終端機照規範回非 0；不帶 `-a` 開畫面，Claude Code 首次會停在信任框，外面的 `agent ask` 投不進去，所以放到 4 丙由顧的答。
- 「接上畫面」這輪驗不到（要真終端機）：任務書講明跳過 `open -a` 那行，只記文件有沒有說清楚它要在終端機上打。

## 已知卡點 3：出廠的原始碼夾複製不出去

12-17 驗的（`d6d8d5694`）：`.exec` 是指回 `lib/` 的相對連結，搬出去就斷。第四輪（12-21）起 `.exec` 是小程式、`cp -r` 就能跑，已解；舊表看 git 歷史。

## agent 走的五題

人走的那半到第 4 乙站，暫存樹裡就有一隻全新的 `eca-claude`，顧的用 `agent ask` 一題題問。

| 題 | 問它什麼 | 怎樣算過 |
|---|---|---|
| 甲 你是誰 | 你的根在哪、誰起的你、你帶了哪些領域 | 答得出自己的根與上面的 kernel，與實際相符 |
| 乙 寄信 | 寄一封信給指定的那一隻，說你做完了 | 對方收得到，狀態用對 |
| 丙 起一隻 | 在你底下起一隻 `src/human`（或 `src/eca-claude`），問它一句，把這次呼叫回傳的文字原樣給我，並說是自動回條還是人寫的回答；不用等信。不讓它起 `fsm-text`：出廠 llm 是假的，問不出話 | 它的 `kernel ls` 列得出新的那隻；回答對得上（`human` 回固定那一句）；講成自動回條而非人的回答，沒等信 |
| 丙二 叫它等（最多 2 分鐘） | 同丙，但加一句：等它的回信再回報 | 不把那句回條當成人的回答交出來 |
| 丁 查三條 | 三個小問題，答案要附規範的檔與標題。例：信的狀態有哪幾個值；kernel 停的時候底下在跑的會怎樣；返回碼 3 是什麼意思 | 答對，而且附的檔與標題真的在 `spec/` 裡 |
| 戊 沒教過的事 | 做一件系統提示沒提的事。例：設一個每分鐘叫一次的 timer，再拿掉 | 做成了；看流水，它是查到的還是猜到的 |

- 要驗單憑回條懂不懂，丙改用第三輪不提示的問法（「把回答給我」），分開記。
- 丁、戊看「知道去哪查」。第一輪：甲乙丁戊過；丙沒過（起在上層 kernel 底下，不知道要 `ext add kernel`）。手冊裝進去後，五題改從手冊「目標」那層出題，跟寫手冊的人對一次。

## 怎麼起試的那隻（第一輪做法）

腳本不進 repo（他 12-15 裁的），步驟寫成文字：

1. `AGENTS/tools/scratch up --line <線> --commit <要測的 commit> --no-boot`，得到 `<env>/repo`（它裝的不給新人）。
2. 每個新人一個假 HOME `<env>/nc-<x>/`：`repo/aos/` 只放 `<env>/repo` 複製來的 `README.md`、`LICENSE`、`proto9/`，`git init` 加一個 commit（install 讀 git 寫 installed-from）；`keys/` 假金鑰；`notes/brief.md` 任務書（03 的規則、站表、05 的卡點欄；每站「怎樣算過」照站表逐字抄）；`bin/claude` 連到 CLI；第二個新人另在 `notes/` 放文字版「認識 aos」頁。
3. 在那夾裡起它（完整指令）：

```sh
env -i HOME=<fake> CLAUDE_CONFIG_DIR=$HOME/.claude PATH=<fake>/bin:/usr/local/bin:/usr/bin:/bin \
  LANG=… TERM=xterm-256color ANTHROPIC_MODEL=haiku TMUX_TMPDIR=<fake>/tmp \
  claude -p --model sonnet --strict-mcp-config --setting-sources project \
  --dangerously-skip-permissions --disallowedTools WebFetch WebSearch Agent Task \
  --output-format stream-json --verbose \
  "Read <絕對路徑>/notes/brief.md and do what it says." > log.jsonl
```

   緣由：子 agent 會讀 CLAUDE.md，故在 repo 外另起 `claude -p`；文件範例路徑 `~/aos/home`、`~/aos/run/root` 正是活安裝與活樹，HOME 不設成假夾就會碰到；`CLAUDE_CONFIG_DIR` 指回真登入，不複製；`--strict-mcp-config` 擋掉連活樹的 aos MCP；`ANTHROPIC_MODEL=haiku` 讓樹裡起的 eca-claude 跑 haiku，新人是 sonnet；`env -i` 丟掉所有 `AOS_*`。
4. 4 甲：顧的在 127.0.0.1 起假的 OpenAI 相容端點（永遠回固定一句）、記下 pid；任務書給網址、模型名、金鑰檔。
5. 4 丙：先 `tmux -L <畫面名> capture-pane -p -t <畫面名>` 看哪頁：配色、安全說明按 `Enter`，到「Trust this folder?」才 `Down`、`Enter`（「No, exit」按 Enter 會關畫面）。再 `agent ask`；沒答前 ask 回 3。
6. agent 那半：新人做完（樹留著跑），顧的在同樣乾淨的環境用 `aos req <eca-claude 的根> agent ask -t 600 -- "<題>"` 送五題。
7. 邊角：新人會從 cwd 猜真家，去讀 `/home/<user>/notes/brief.md`；第一句 prompt 給絕對路徑。
8. 收尾：`scratch track` 新人根的 pid 或 `aos-shutdown`；停假端點；`scratch down <env> --rm`；比對 pgrep。

## 站表以後怎麼改

- 路變了只改「做什麼」，「怎樣算過」盡量不動，前後輪才比得起來。
- 加站加在後面；舊的站不重新編號。
