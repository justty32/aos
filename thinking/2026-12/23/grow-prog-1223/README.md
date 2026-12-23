grow-prog-1223：try.txt 編出來是一個現成格式的 agent source 夾，main() 整段沒變成任何程式，真的變成程式的只有 let_user_decise_name 一支；附第一版 compiler.txt；compiler 會問他四題，另有兩題等他定，都不擋第一步。

# grow-prog-1223

← [12-23](../README.md)｜他的話：「交給fable想想吧，問他這東西compile出來後會長啥樣」「讓fable寫寫看compiler.txt」｜只設計，沒跑、沒叫模型，proto9 沒動

對象是 22:25 的 try.txt，照抄一份在 [try-2225.txt](try-2225.txt)。編出來的東西在 [compiled/](compiled/README.md)，[compiler.txt](compiler.txt) 是第一版，細節在 [notes.md](notes.md)（英文）。

## 結論

- **編出來是一個夾**，就是 aos 現成的 agent source 格式。`kernel exec` 它，就是 try.txt 在跑。
- **main() 沒有變成程式。** `run()` 就是 agent 自己的主迴圈；它前面那幾行，aos 起一隻 agent 時本來就在做。所以 main 只剩幾個設定檔。
- **真的變成程式的只有一支**：`let_user_decise_name`，二十行。另一支 `record` 是我加的，用來記歷史。
- **`ask_user` 的答案不會當場 return。** 工具最多跑 300 秒，等不了人。它把題目放進你的佇列就回來，你的答案之後用信送回給 AI。
- **`return "fuck you"` 印不出來。** 不是 agent 的時候，擋下它的是 aos 自己的程式，印的是 aos 自己那句。

選「夾」不選「產生一支 Python 程式」：這個檔沒有先後步驟，只有一個迴圈和掛在上面的東西；夾裡每一樣都能在跑的時候單獨換（現成的 `src diff`、`src merge`），程式要換就得整支重起。以後 try.txt 真的寫了「先叫這隻、再叫那隻」，那幾行才變成一支程式。

## 編出來的樣子

```
src/
  .exec  meta.json        它是 agent
  rev  cost.json          哪一版編的；整支的成本與影響
  agent/
    llm                   怎麼叫模型（一行）
    system.md             main 那兩句，後面接 rough_plan
    tools/
      read_file  list_dir  write_file      some_tools
      let_user_decise_name/                 那個 func：tooldef.json、.exec、cost.json
    hooks/llm、tool/notify/record           每叫一次模型或工具記一行
kept/
  map.json  words.json  asked.json          每段變成什麼；每個字怎麼讀；要問你的題
```

## try.txt 每一段變成什麼

| 行 | 寫的 | 變成 | 改了何時生效 |
|---|---|---|---|
| 5 | `func main()` | `.exec`、`meta.json`（現成） | 重起 |
| 6-8 | namespace、resources、proc | 沒東西：讀了沒用到。用到時讀 `X/ns/list.json` 和 `AOS_PROC_SELF`（現成） | 重起 |
| 9-12 | `be<agent>`、`"fuck you"` | `meta.json` 寫明是 agent（現成）；那句字用不到 | 重起 |
| 13-16 | `system_prompt.append` | `system.md` 前兩行 | 下一次叫模型 |
| 17 | `agent.run()` | `agent/llm`；迴圈是現成的 | 下一次叫模型 |
| 22-29 | `ways.planning` | `system.md` 的 Plan 那段（新：aos 沒有 plan，compiler 展開成字） | 下一次叫模型 |
| 30-33 | `annotate`、`...` | 沒東西：是空的 | |
| 36 | `after_system_prompt.add` | 不是事件：字接在 system 後面，工具放 `tools/`（現成） | 下一次叫 |
| 39-42 | `let_user_decise_name` | `tools/let_user_decise_name/`（新的小程式，裡面叫現成的 `user_ask`） | 下一次叫它 |
| 1、19-20、34-35、38 | 註解 | 不給 AI，只當線索 | |

「重起」對話都留著。機制上沒有哪種改動逼你重跑；要不要清掉對話重來，你決定。

## 成本與影響（估的；沒量到的寫 null，不編數字）

- 每叫一次模型，固定多送約 170 token（system 加 plan），每次都付。一輪裡用了工具就不只叫一次。
- 這個寫法不佔 eca 名額。改用 eca 的話，名額是「跑著就一直佔著」，不是每輪花一次。
- `let_user_decise_name` 自己不叫模型，花的是你的注意力：一題、2 到 4 個選項，還有你多久才答。
- 會改到的只有它工作夾裡的檔，和你的佇列。沒有收不回來的動作。

## compiler 會問你的四題（不答也能跑，先照我猜的）

| 題 | 選項 | 我先猜 |
|---|---|---|
| 腦用哪種 | fsm（花 token）／eca（佔一個名額） | fsm |
| `let_user_decise_name` 掛哪 | 工具／plan 某一步／回答裡出現某個字 | 工具 |
| `some_tools` 給哪些 | 讀、列、寫／只給讀和列 | 讀、列、寫 |
| `ask_user` 問在哪 | 你的佇列（me）／就在對話裡 | 佇列 |

其他十八個字是直接猜的，沒問，全列在 `kept/words.json` 和 compiler.txt 的字詞表。真的確認過的只有你說過的四句。

## 跑到一半改一行

改 try.txt → 只重編改過的那段 → `X src diff` 印出會換哪幾樣 → `X src merge` 收進去。三件要知道的：

- AI 已經讀過舊的 plan、照舊的做過事，這些收不回來；換的是「下一次」。
- 那一樣如果在跑著的那隻身上被直接改過，merge 會留它的、不收你的（印 `conflict`），要讓你看到。
- 工具的程式檔是照路徑讀的，一寫進去下一次呼叫就是新的，不等 merge。所以重編要先寫在旁邊，你說套用才搬進去。

## 要你定的兩題（都不擋第一步）

**1. `aos.stdlib` 是什麼？** 第 22 行 import 的東西現在不存在。

- 甲（推薦）：一批「寫法」，compiler 展開成現成的 system、工具、hook，再附成本。aos 不加新機制。
- 乙：aos 真的加 plan、`after_system_prompt`、特殊字事件這些機制。要先改規範。

推薦甲：這個檔全部展開得出來。哪天有一個寫法展開不出來，再為它加機制。

**2. agent 改了 try.txt 之後，可以自己套用到自己身上嗎？** 你說過跟它說可以就能改檔；這題問的是改完之後。

- 甲（推薦）：成本種類和影響等級都沒變高，它自己套用；變高了（多一種會改檔的工具、多一個 eca 名額）就停下來給你看。
- 乙：一律等你看過。
- 丙：說了可以就全部自己來。

## 先做哪個最小的

在暫存樹裡起 `compiled/src`，用不花錢的假模型：講兩輪、改 plan 的一行、`src diff`、`src merge`，再講一輪，看 `ledger.jsonl`。這一步只驗「跑到一半換得進去、記得下來」。過了再請你用最便宜的模型真的聊十分鐘，看那份紀錄是不是你想看的東西。

## 自己選了什麼（沒問你，都能改）

| 點 | 預設 | 誰能改 | 在哪 |
|---|---|---|---|
| 註解不給 AI 看 | 連第 1 行的 context 也不給 | 你 | compiler.txt |
| 給 AI 的字 | 改成英文、改錯字、含糊的換成真路徑 | 你 | compiler.txt |
| 猜了就先跑 | 只有四種情形才問 | 你 | compiler.txt `read` |
| 名字 `kept`、`record`、`grow/ledger.jsonl`、`rev` | 暫用 | 你 | compiled/ |
| 效果怎麼記 | 只記事實（哪一版、叫了什麼、花多少），不打分 | 你 | `record` |

## 沒驗的、不確定的

- 全部沒跑過。`cost.json` 的格式照 claim 規範寫的，其中 touches、risks 目前沒有程式在讀。
- 你的注意力有在量（佇列印 `cost {...}`），但沒有成本型別的名字，`cost.json` 裡只能另外掛一欄。
- hook 能不能在 `X/grow/` 底下放自己的檔，規範沒說。
- 「把字變成 aos 的樹」這點像停掉的 aos-C；不同：不定介面、不把樹變回字、不比版本，輸出就是現成的格式。
