# proto8 討論紀錄：2026-12-25

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [lua-plan-1225](lua-plan-1225/README.md) | lua-plan-1225：把 aos 放到 Lua／Python 上的計畫；兩套可以共存，已經試跑過，不必換底層；建議先做兩小步（同一個東西三種做法、用 Lua 直接叫現在的 agent），等他選。 |
| [lua-steps-1225](lua-steps-1225/README.md) | lua-steps-1225：Lua 計畫的第 1、2 步做好了，可以自己試：同一個計數器三種做法，叫的人分不出來；用 Lua 直接叫 agent 與模型也能用，但一段簡單的程式只比 shell 好一點。 |
| [timer-lazy-1225](timer-lazy-1225/README.md) | timer-lazy-1225：沒有計時的 agent 不再起計時器行程；30 隻閒著的 agent 從 811 MB 降到 570 MB，用起來沒有別的不同。 |
| [py-host-1225](py-host-1225/README.md) | py-host-1225：一個 Python 行程裝很多小物件，做出來了、測過；aos 裡沒有一群「小物件」在等它，真正成群又閒著的是 agent，11 個閒置 agent 從 204 MB 降到 32 MB，代價是一起死；建議先停在試作。 |
| [lua-world-1225](lua-world-1225/README.md) | lua-world-1225：常駐的 Lua 世界做好了，可以自己試：一個行程，裡面很多支 Lua 程式同時等很多個 agent；五隻一起問 5 秒答完，十支在等時它多半不到一毫秒就回話，砍掉重起說得出誰在等誰。 |
| [lessons-1225](lessons-1225/README.md) | lessons-1225：每隻 eca 的 CLI 有自己的暫存夾（TMPDIR）；aos-top 不再把沒人報的用量印成 0，並標出不排名額的 eca；手冊、help、mail show 的幾處補齊。 |
| [quota-resume-1225](quota-resume-1225/README.md) | quota-resume-1225：eca 的額度用完時，寄過話給它的 agent 會收到一封信；額度重置後一兩分鐘它自己接著做一次，不用人去叫。 |
| [wf-retired](wf-retired/) | wf-retired：`wf/` 換成 `AGENTS/` 後不再用的 15 個舊索引頁，留著查；現在的入口是 `AGENTS/index.md`。 |
| [ask-cost-1225](ask-cost-1225/README.md) | ask-cost-1225：他口述的想法，原話照記：怎麼減少 agent 問他的成本（自己記規則、都問管家），把「窗口開發 aos」寫成一份可以評估的程式，小團隊是新的資料結構；還沒討論。 |
| [spec-slim-1225](spec-slim-1225/README.md) | spec-slim-1225：把規範改寫成薄的，寫了 25 頁後停掉，舊規範留著；用 agent 真的碰到的問題量，新的沒有比較好，讀的也沒有比較少；兩邊都答不好的六題補進了手冊。 |
| [evening-talk-1225](evening-talk-1225/README.md) | 12-25 晚上的題目閒聊：窗口丟題目，他說意見，先記下來；還沒有一條是要動工的。 |
