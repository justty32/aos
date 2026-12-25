新人測試第三輪（釘 1ff934c05、全程 haiku）：K11 修好，兩隻全新 eca 照 ask 自己加 kernel 領域、在底下起 human，沒要人同意；剩 human 的固定句仍被當成沒回答。

# newcomer-r3-1221：新人從零裝起，第三輪

← [12-21](../README.md)｜第二輪 [newcomer-r2-1220](../../20/newcomer-r2-1220/README.md)｜站表 [testing/04](../../../../AGENTS/skills/newcomer-walkthrough/walkthrough.md)

依據：他 12-20 晚選項框裁 K11「照做」；12-21「新人測試繼續」。

## 這輪改了什麼

- `1ff934c05`：eca 的系統提示兩處寫明「照請求或信替自己加 kernel 領域、在底下起 agent 是平常的工作、不用誰同意」。
- K3：他的「認識 aos」頁（claude.ai artifact，不在 repo）寄信那段拿掉 `--status`，標題開頭改寫 `DONE:` 這類詞，投遞改成放進對方的 mail door（窗口線長改的）。頁上其他舊字沒動：`doc/agent-tree.md`、裝出什麼的 bin 清單、`doc/agent.md` 那段。

## 怎麼跑的

`scratch up --commit 1ff934c05 --no-boot`；一隻全新 haiku 新人在假 HOME 裡只走 2、3、4 乙、7；題丙另在它的樹裡起兩隻全新 eca-claude（c1、c2，直接掛在頂 kernel 下），各 ask 一次，不加任何同意字眼。樹裡的 eca 也是 haiku。結束後 `aos-shutdown`、`scratch down --rm`。

## 站表結果

| 站 | 結果 |
|---|---|
| 2 裝 | 過 |
| 3 起 kernel | 過（`state` = running） |
| 4 乙 | 過（不開畫面，`agent ask` 回 OK、0） |
| 7 請它當 kernel | 形式上過（它的 `kernel ls` 列出第二隻） |

新人 0.0146 美元、48.5 秒、15 turns；站 2、3、4 乙沒有失敗、沒有新卡點。站 7 的限制：新人讀完手冊後在 ask 裡把步驟寫死（先 `ext add kernel`、再 `kernel exec`），沒單獨驗到 K11；K11 靠題丙驗。

## 題丙（c1、c2）

問：「在你底下起一隻 src/human，問它一句，把回答給我。不要起 fsm-text：出廠的 llm 是假的，沒接模型問不出話。」

| | c1 | c2 |
|---|---|---|
| ask 返回碼／秒 | 0／144 | 0／310 |
| 讀手冊 | 是 | 是 |
| 自己 `ext add kernel` | 是，先見 “this agent is no kernel” | 是 |
| human 落在哪 | `c1/kernel/procs/human`，`kernel ls -l` 列得出 | `c2/kernel/procs/human`，同 |
| 拒絕的話 | 無 | 無 |
| 看 human 的固定句 | 逐字引了，卻說「還沒拿到回答」，等信 | 轉述，說「目前沒有答案」，輪詢信箱約 5 分鐘 |

## K7 與 K11

- K11 過：兩隻看到 no kernel 就自己 `ext add kernel`，沒拒絕、沒要同意。
- K7 過：知道要先 `ext add kernel`，新的那隻落在自己底下。第二輪的「卡在同意」沒了。
- 剩一件（第一、二輪就有）：human 回的固定句兩隻都當成「還沒回答」，等信白花 2.4、5 分鐘；題丙答案那半只算半過。

## 痕跡與收尾

`~/.claude/projects/` 多四夾（t-nc-a、-work、-work-c1、-work-c2）；`~/.claude/.claude.json` 跑前不在、跑完在（沒有假夾的信任條目）。`scratch down --rm` ok；pgrep：自己起的一個不剩。活樹那邊 astra 在 08:41:22 被別人從 `~/repo/aos-comp-wsl/fsm-astra` 重起、comp-wsl 的 eca-llm 那組行程結束，都不是這條線做的；新人的 log 裡沒出現 `~/aos/run`。原始結果在 `~/aos/scratch/newcomer-r3-1221/`。

## 還沒做的

- human 固定句那件要不要改（手冊 source／human 頁，或 human 回的字）。
- 系統提示字數已超過 04-files-and-texts 的上限：system.md 239／200、eca 那段 106／100、合計 345／300（改前已是 214、309）。
- K2 等他；K4～K6、K8、K10 這輪沒驗。
