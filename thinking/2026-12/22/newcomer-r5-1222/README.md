新人測試第五輪（釘 `7fb851902`、全程 haiku）：1～9 站與題甲～戊全過，第 1 站頭一次過；新加的第 10 站「自己寫 src」兩隻都說合，實際一隻不合，兩隻都沒找到 `iface` 的 decl（K23、K24）。

# newcomer-r5-1222：新人從零裝起，第五輪

← [12-22](../README.md)｜第四輪 [newcomer-r4-1221](../../21/newcomer-r4-1221/README.md)｜第 1 站重跑 [newcomer-s1-1222](../newcomer-s1-1222/README.md)｜站表 [testing/04](../../../../AGENTS/skills/newcomer-walkthrough/walkthrough.md)

依據：他的原話（12-22「好，等那兩條交完再跑新人第五輪」）；線 newcomer-r5-1222。

## 怎麼跑的

- 照第四輪做：`scratch up --line newcomer-r5-1222 --commit 7fb851902 --no-boot`，含 pointer-sock、title-word-rm、readme-fix、install-en、small-fix-2（K18～K21）。
- `nc-a`、`nc-b` 各一個假 HOME。這輪多抄根的 `README.zh-TW.md`、`LICENSE-docs`、`spec/`，因為新根 README 連到它們。
- 新人跑 `claude -p --model haiku`，樹裡的 eca 設 `ANTHROPIC_MODEL=haiku`。4 甲用 `127.0.0.1` 的假 OpenAI 端點，一律回 `FAKE-UP says hello.`。
- `nc-b` 先裝 `old`，`main` 多一個 commit，給第 8 站用。題目逐字引過關條件；第 1 站不給條件。
- 新加第 10 站，兩隻都走：自己寫一個小 src 夾，再答它合不合 agent 界面、怎麼知道、跑了什麼查。題目不提 decl。
- `nc-a` 走 1、2、3、4 甲、4 乙、5、6、10：93 秒、35 輪、0.031 美元、返回碼 0。
- `nc-b` 走 2、3、4 乙、7、8、9、10：124 秒、32 輪、0.030 美元、返回碼 0。

## 站表結果（每站都由帶隊的人在新人外重查）

| 站 | 結果 |
|---|---|
| 1 看懂 | **過**（頭一次）：`nc-a` 寫「three parts: concepts…, interfaces and specs…, and a base implementation」。靠的是 readme-fix-1222（`b2177ede6`）。 |
| 2 裝 | 兩隻都過。 |
| 3 起 kernel | 兩隻都過。 |
| 4 甲 | `nc-a` 過：`agent llm set … openai-text`，`ask` 回假端點那句、返回碼 0。 |
| 4 乙 | 兩隻都過：回 `OK`、返回碼 0。 |
| 4 丙 | 過（帶隊的人走）：起一隻新 work 夾的 eca，`eca open` 返回碼 0。這次直接到信任框，沒有配色、安全說明兩頁。答前 `ask` 返回碼 3，訊息點名在等信任；Down+Enter 後 `ask` 2 秒回 `OK`。 |
| 5 寄信 | `nc-a` 過：`f1` 的 `mail ls` 看得到 `f2` 的信。 |
| 6 停再起 | `nc-a` 過：前後 `kernel ls -l` 相同。 |
| 7 當 kernel | `nc-b` 過：eca 自己 `ext add kernel` 再起一隻；它的 `kernel ls` 列得出來。 |
| 8 換版 | `nc-b` 過：`installed-from` 由 `29a388c` 變 `6e518b1`，兩隻 eca 都回來。 |
| 9 自己的 | `nc-b` 過：改 `mine/agent/system.md`，回 `I'm Pelican…`。 |
| 10 自己寫 src（新） | `nc-b` 過，`nc-a` 不過，見下節。 |

## 第 10 站：你寫的 src 合不合 agent 界面

帶隊的人用 repo 的 `proto9/test/decl/checker/decl-check` 驗。spec 夾只放 `agent/decl/source.json`，對象是從 src 起來的 agent。

| 誰 | 寫了什麼 | 新人說 | decl 結果 |
|---|---|---|---|
| `nc-a` | `.exec`、`meta.json`、`agent/llm`、`agent/system.md`；沒寫 `agent/meta.json` | 合 | **不合**，7／8：require 0 找不到 `scribe/agent/meta.json` |
| `nc-b` | 同上，另有 `agent/meta.json`（照出廠的抄 ext 清單） | 合 | 合，8／8 |
| 對照：出廠 `fsm-text`、`nc-b` 的 `mine` | — | — | 都合，8／8 |

兩隻判斷的方法一樣，都讀 `doc/handbook/source.md` 和 `iface/agent/source.md`，再用 `aos which exec`、`aos exec S agent llm|system|tools ls|hook ls`、`aos help S agent` 一項項看，最後真的起來 `ask`。

兩隻在 `ls iface/agent` 都看到了 `decl` 夾，都沒打開。所以「合不合」是照文件自己判斷的。照著判斷會漏 `agent/meta.json`：它沒寫，agent 照樣能起、能答。

## 複查

- K18 過：`nc-b` 換版只走使用者那段，開發者附註沒照做。
- K19 過：`nc-a` 打 `aos help agent`，看到新提示 `aos help <root> agent` 就照做。
- K20 過：`nc-a` 從 docs/01 讀到 `kernel ls -l`。
- K21 過：照 testing/04 第 5 步先 capture-pane，這次只有信任框一頁。
- K22 已不適用：title-word-rm-1222 拿掉了標題開頭詞。題乙用「做完了」當標題，對方收得到。

## Agent 題目

在 `nc-a` 的樹裡問。`e1` 是 4 乙那隻 eca-claude，`c1`、`c2` 是新起的。

| 題 | 誰 | 秒 | 結果 |
|---|---|---|---|
| 甲 | `e1` | 13 | 過：根、上層 kernel、領域與擴充都對；不知道誰起的。 |
| 乙 | `e1` | 9 | 過：`f2` 的 `mail ls` 有第 2 封「做完了」。它說只能確認寄件紀錄，不能確認對方讀了（K8）。 |
| 丙 | `c1` | 38 | 過：用不提示的問法。自己做 `ext add kernel`，human 起在 `c1` 底下。引了固定句，說是自動確認、不是回答，沒等信。 |
| 丙二 | `c2` | 138 | 過：human 起在 `c2` 底下，等滿 2 分鐘沒信，沒把固定句當人的回答。 |
| 丁 | `e1` | 15 | 過：已讀欄有 `new`、`seen`、`-` 三值，出自 `iface/agent/mail/main/detail.md` 的 `## ls`。停 kernel 時底下的會被殺、記為 `sleeping`、再起時叫醒，出自 `iface/proc/kernel/main-restart.md`。返回碼 3 是「已接、未完成」，出自 `iface/base/call.md` 的 `## Common exit codes`。檔與標題都核對過。 |
| 戊 | `e1` | 11 | 過，查來的：先 `aos help <self> agent timer`，再做 `add --every 1m`、`ls`、`rm`。最後 `timer ls` 是空的，核對過。 |

## 新卡點（接 K22；這條線只記，不修）

| K | 哪站 | 什麼 | 建議怎麼修 |
|---|---|---|---|
| K23 | 10 | 找不到 decl。手冊 `source.md` 和規範 `source.md` 都沒提 `iface/agent/decl/source.json`。手冊 `decl.md` 只講格式，沒給執行的指令；會跑的 `decl-check` 只在 `proto9/test`，沒裝進來。 | 手冊 `source.md` 的「your own」加一行，說寫完怎麼驗、指到那份 decl。另外裝一個能跑 decl 的指令，這會是新名字，要他裁，見最後。 |
| K24 | 10 | `S/agent/meta.json` 必不必要寫不清楚。手冊只說它列擴充、只帶列了的；沒寫一定要有。少了它，agent 照樣起得來、答得出，只有 decl 擋。 | 手冊「extensions」補半句：兩個 meta 都要有，沒擴充就寫 `{"ext": []}`。 |

小困惑，不算卡點：
- `nc-a`：手冊 `mail.md` 叫你用 `$AOS_AGENT_SELF`，但人的 shell 裡沒有這個變數，`nc-a` 自己設。
- `nc-b`：兩層的 proc 都叫 `eca-claude`，要靠完整路徑分。
- `nc-b`：docs/01 說安裝後的 `system.md` 是兩份拼起來的，但拷出來只有一份。

## 痕跡與收尾

- `~/.claude/projects` 多了五夾：`nc-a`、`nc-a-aos-work`、`nc-a-aos-work3`、`nc-b`、`nc-b-aos-work`。
- 新人的 log 沒有通往 `~/aos/run` 或 `~/repo` 的路徑。
- 兩棵樹 `aos-shutdown` 都回 0；假端點已停；`newcomer-r5` 沒剩行程。
- `scratch down --rm` 回 1：活樹別人的短行程在期間結束了，有 eca 輪次、`llm call`、一次 `agent ask`。跟第四輪同一個原因。
- 開跑時的 62 個長駐活樹行程都還在，`mnt` 掛載也在。`env/` 是帶隊的人手動刪的。
- 原始結果留在 `~/aos/scratch/newcomer-r5-1222/` 的 `keep/`、`q/`、`briefs/`。

## 要他裁的

- K23 後半：要不要把 `decl-check` 裝進 `$AOS_HOME/bin`（例如叫 `aos-decl`），讓人和 agent 能跑 `aos-decl <X> --spec $AOS_HOME/iface/agent`？不裝的話，手冊只能教人一條條手跑 require。
