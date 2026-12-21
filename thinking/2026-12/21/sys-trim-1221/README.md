系統提示減字：system.md 239→199 words、eca-claude-system.md 106→100，合計 299（04 的上限 200／100／300），意思一條不少，1ff934c05 那句（照請求或信加 kernel 領域、在底下起 agent 是平常的工作、不用誰同意）原意保留。

# sys-trim-1221：兩份系統提示減到上限內

窗口 alt 派的小工作（依據：新人第三輪的尾巴 newcomer-r3-1221）。字數照 `wc -w` 算（04 與以前的交件都這樣算）。

## 從 wca 的草稿起手，改掉的地方

wca 交的草稿（system 162、eca 74）短很多，但下面幾處意思掉了或變了，定稿沒照用：

| 處 | 草稿 | 掉了／變了什麼 |
|---|---|---|
| system，起 agent 那句 | adding the domain and starting agents is normal work | 少了 under you：變成在哪起 agent 都不用同意 |
| system，Other agents | never file writes | 少了 its files：讀起來像什麼檔都不准寫 |
| system，Discover | `aos help` lists calls | calls 是另一個指令 `aos call` 的字；也丟了「不確定時」這個時機 |
| system，最後一段 | `$AOS_HOME/iface/readme.md` | 沒說這裡是規範（specs） |
| system，整體 | `root = …`、`ls/cat`、`CLI/aos` | 換成符號寫法，不是現在的句子樣子 |
| eca，第一句 | Your tools use MCP server "aos" | 原文是 aos 的工具在那；草稿變成所有工具都在那 |
| eca，信的那句 | 刪了 as this agent、not a stranger's request | 這是要 CLI 別把 aos 放進畫面的字當成陌生人的話，最要緊的一句 |
| eca，最後 | CLI/aos responsibilities | 「CLI 自己做的、aos 替你做的」分界變模糊 |

草稿說 04「入口以外的檔名不放」與 `kernel-agent.md`、`eca/claude/readme.md` 衝突：屬實，但早就在了，這次只減字、沒動。

## 定稿怎麼減

照原句一處一處壓：`In aos`、`then`、`a`、`your` 這類重複字；`ask it to do things with a request` 併進 `Ask:` 那條；`Not sure` → `Unsure`；`the steps are in` → `steps in`；`no one's approval` → `no approval`；eca 拿掉 `both`、`for you`，`They were not typed by the person at the screen` 改主動句。eca 仍是六句（install-copy 註解那樣寫）。

## 驗

- `git archive HEAD` 加這兩檔，在 `~/aos/scratch/sys-trim-1221/` 裝，裝出的 `src/eca-claude/agent/system.md` 299 words；`proto9/test/run` 全跑（結果寫在交件訊息）。
- 沒有測試或抄本跟這兩份綁（04 只綁 system-noshell.md 與範例）；`proto9/example/agy/agent/system.md` 有 eca 那段的舊句，不是 04 綁的抄本，沒動。
