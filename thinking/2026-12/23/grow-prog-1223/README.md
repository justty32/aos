grow-prog-1223：try.txt 編出來是一個現成格式的 agent source 夾，main() 沒變成程式，變成程式的是 let_user_decise_name 和 any_agent（他裁：挑一隻合適的）；附第一版 compiler.txt；compiler 還有四題要問他、另兩題等他定，都不擋第一步。

# grow-prog-1223

← [12-23](../README.md)｜他的話：「交給fable想想吧，問他這東西compile出來後會長啥樣」「讓fable寫寫看compiler.txt」；any_agent() 他裁「乙」，原話在 compiler.txt｜只設計，沒跑、沒叫模型，proto9 沒動

對象是 22:25 的 try.txt，照抄在 [try-2225.txt](try-2225.txt)。編出來的在 [compiled/](compiled/README.md)，另有 [compiler.txt](compiler.txt)，英文細節在 [notes.md](notes.md)、[pick.md](pick.md)。

## 結論

- **編出來是一個夾**，aos 現成的 agent source 格式，`kernel exec` 它就是 try.txt 在跑。
- **main() 沒有變成程式。** `run()` 就是 agent 自己的主迴圈，它前面那幾行 aos 起 agent 時本來就在做，所以 main 只剩幾個設定檔。
- **變成程式的是兩支**，各七十行：`let_user_decise_name`，和它用的 `any_agent`（挑人）。另一支 `record` 是我加的，記歷史。
- **`let_user_decise_name` 有兩段等待，都不能卡在一次呼叫裡**（工具最多跑 300 秒），見下面。

選「夾」不選「產生一支 Python 程式」：這個檔沒有先後步驟，只有一個迴圈和掛在上面的東西，夾裡每一樣都能邊跑邊換。以後寫了「先叫這隻、再叫那隻」，那幾行才變成程式。

## 編出來的樣子

```
src/
  .exec  meta.json  rev  cost.json     它是 agent；哪一版編的；整支的成本與影響
  agent/
    llm  system.md                     怎麼叫模型；main 那兩句接 rough_plan
    tools/
      read_file  list_dir  write_file  some_tools
      let_user_decise_name/            那個 func：tooldef.json、.exec、cost.json
    hooks/llm、tool/notify/record      每叫一次模型或工具記一行
  lib/any_agent  any_agent.json        any_agent()：挑人的程式和它的設定
kept/  map.json  words.json  asked.json   每段變成什麼；每字怎麼讀；問你的題
```

## try.txt 每一段變成什麼

| 行 | 寫的 | 變成 | 改了何時生效 |
|---|---|---|---|
| 5 | `func main()` | `.exec`、`meta.json`（現成） | 重起 |
| 6-8 | namespace、resources、proc | 沒東西：讀了沒用到 | 重起 |
| 9-12 | `be<agent>`、`"fuck you"` | `meta.json` 寫明是 agent；那句字印不出來，aos 印自己的 | 重起 |
| 13-16 | `system_prompt.append` | `system.md` 前兩行 | 下一次叫模型 |
| 17 | `agent.run()` | `agent/llm`；迴圈是現成的 | 下一次叫模型 |
| 22-29 | `ways.planning` | `system.md` 的 Plan 段（新：compiler 展開成字） | 下一次叫模型 |
| 36 | `after_system_prompt.add` | 不是事件：字接在 system 後面，工具放 `tools/` | 下一次叫 |
| 39-42 | `let_user_decise_name` | `tools/let_user_decise_name/`（新，裡面叫現成的 `user_ask`） | 下一次叫它 |
| 40 | `any_agent()` | `lib/any_agent`（新，讀的都是現成的） | 下一次叫它 |
| 30-33、註解 | `annotate`、`...`、ps | 沒東西；註解不給 AI，只當線索 | |

「重起」對話都留著，沒有改動逼你重跑。

## any_agent() 怎麼挑（照你裁的：挑一隻合適的）

人選是同一個 kernel 底下跑著的其他 agent，先篩、再排：

| 你說的 | 怎麼用 | 現在讀得到嗎 |
|---|---|---|
| 能力夠 | 篩 | 只讀得到它用哪個模型；「能做什麼」沒人記 |
| 工具夠 | 篩 | 讀得到（`agent tools ls`） |
| 有空 | 排第一 | 讀得到（`agent status` 第一行） |
| 對知識的掌握 | 排第二 | 沒人記。最便宜又不騙人的訊號：你指名的檔或字，在它的對話裡出現過幾個（「3 個裡 2 個」，不是分數；compact 後就沒了） |
| kv cache | 排第三 | 走 llm kernel 的讀得到上次叫模型的時間；cache 留多久沒人記，先用一個常數 300 秒；eca 的讀不到 |

另外一定篩掉「背後是人的」，不然會挑到你。沒有一隻過就說沒有、列出原因，誰都不問，不拿差的頂替。挑了誰、為什麼，記在 `grow/picks.jsonl`；要糾正改 `any_agent.json`。

括號是空的，要那隻做什麼由 compiler 填：func 的名字（出幾個名字）加上叫的人給的參數（要取名的東西、它要知道的事）。名字看不出要做什麼才問你。

## 兩段等待

1. **等那隻 agent**：一次呼叫最多等 240 秒。超過就先結束，做到哪記在檔裡；AI 用同一個問題再叫一次，就接著聽同一個答案，不重問。**缺口：這時沒東西叫醒 AI**，要等它下一輪再叫。
2. **等你**：不在呼叫裡等。題目進你的佇列就回來，你的答案用信送回，信會叫醒它。

## 成本與影響（估的；沒量到的寫 null）

- 每叫一次模型固定多送約 170 token（system 加 plan）。這個寫法不佔 eca 名額。
- `let_user_decise_name` 一次：被挑中那隻多跑一輪，由它付，連它整段對話一起送；再加你的注意力（一題、2 到 4 個選項、你多久答）。
- 會改到：工作夾裡的檔、你的佇列、被挑中那隻的對話。
- **被挑中那隻用它自己的工具在跑。** 訊息叫它只回答，但擋不住；這支程式的影響標籤管不到它。

## compiler 問你的題

| 題 | 選項 | 狀態 |
|---|---|---|
| `any_agent()` 找誰 | 同時問幾隻／挑一隻合適的／自己想 | 你答了：挑一隻。我原本猜「自己想」沒問，規則已改 |
| 腦用哪種 | fsm（花 token）／eca（佔一個名額） | 先猜 fsm |
| `let_user_decise_name` 掛哪 | 工具／plan 某一步／回答裡出現某個字 | 先猜工具 |
| `some_tools` 給哪些 | 讀、列、寫／只給讀和列 | 先猜讀、列、寫 |
| `ask_user` 問在哪 | 你的佇列（me）／就在對話裡 | 先猜佇列 |

另有十九個字直接猜的，列在 `kept/words.json`；確認過的是你說過的五句。

## 跑到一半改一行

改 try.txt → 只重編改過的段 → `X src diff` 看 → `X src merge` 收。AI 讀過的舊 plan、做過的事收不回來，換的是下一次。同一樣若在跑著的那隻身上被改過，merge 留它的（印 `conflict`）。工具的程式檔一寫進去就生效，所以先寫在旁邊，你說套用才搬。

## 要你定的兩題（都不擋第一步）

**1. `aos.stdlib` 是什麼？** 第 22 行 import 的東西現在不存在。

- 甲（推薦）：一批「寫法」，compiler 展開成現成的 system、工具、hook；展開不出來的再加機制。
- 乙：aos 真的加 plan、`after_system_prompt`、特殊字事件。要先改規範。

**2. agent 改了 try.txt 之後，可以自己套用到自己身上嗎？**

- 甲（推薦）：成本種類和影響等級沒變高就自己套用；變高了（多一種會改檔的工具、開始去問別隻 agent）停下來給你看。
- 乙：一律等你看過。
- 丙：說了可以就全部自己來。

## 先做哪個最小的

暫存樹裡起 `compiled/src` 和一隻陪跑的 agent，用假模型：講兩輪、叫一次 `let_user_decise_name`、改 plan 一行、`src diff`、`src merge`，看 `ledger.jsonl` 和 `picks.jsonl`。過了再請你用最便宜的模型聊十分鐘。

## 自己選了什麼（沒問你，都能改）

| 點 | 預設 | 在哪改 |
|---|---|---|
| 人選範圍 | 同一個 kernel 底下 | `lib/any_agent` |
| 排的先後、cache 幾秒算熱 | 有空、知識、cache；300 秒 | `any_agent.json` |
| 等 agent 多久 | 240 秒 | 工具的 `.exec` |
| 註解不給 AI；給 AI 的字改成英文 | 連第 1 行的 context 也不給 | compiler.txt |
| 猜了就先跑 | 只有四種情形才問 | compiler.txt `read` |
| 名字 `kept`、`record`、`grow/`、`lib/` | 暫用 | compiled/ |

## 沒驗的

全部沒跑過。`cost.json` 照 claim 規範寫，touches、risks 還沒有程式在讀。「字變成 aos 的樹」像停掉的 aos-C；不同：不定介面、不把樹變回字、不比版本。
