這份是 attention 的規範：agent 最上面一級的一個擴充，在使用者前面排一條隊，agent 要使用者看的、要使用者回的都進這條隊。

# attention：attention 規範

← [agent](../readme.md)

使用者讀得慢、一次只回一件；agent 卻隨時想問。attention 是夾在中間的那一層，由使用者坐在後面的那一隻 agent（user 節點，下面叫 U）在 X 這一級帶著。agent 用固定的格式送一筆（item），叫 `U attention ask` 或 `U attention notify`。不合使用者標準的，attention 退回去；合格的，算它讀起來要花多少、照固定的順序排隊、一小批一小批交給使用者。答案用一封信回給問的人，`listen` 也拿得到。

attention 不問模型、不改任何人的字、不替使用者回答。照舊路送到 user 節點的信與當面問的話，也轉進同一條隊，所以沒有東西繞得過去；把它拿掉時也不會掉東西。

主線寫問的一方與使用者這一側的呼叫。支線寫 as-attention（怎麼帶、轉進來的、工具）、標準與上限、執事。

要從 agent 問使用者一件事，或要做一個把隊伍拿給使用者看的東西，讀這份。

## 為什麼

沒有 attention 之前，每隻 agent 各用各的方式、各挑各的時間找使用者。使用者的注意力是整棵樹裡最少的東西，卻沒有人量它。排成一條隊，它就跟 token 一樣是一種成本：每一筆有大小、每個問的人有一本帳，使用者看到的是短短一批，先後不看誰喊得最晚。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 問的一方：一筆、`ask`、`notify`、`check`、`record`、`listen`、`rm`、`get`、`ls`、`status`、返回碼、一筆的狀態 |
| 主線 | [main-user.md](main-user.md) | 使用者這一側：`next`、`answer`、`drop`、`later`、答案怎麼送回去、user-state |
| 支線 | [as-attention.md](as-attention.md) | as-attention：哪個節點帶、東西在哪、信與當面問的話轉進來、怎麼找到 user 節點、工具、停了再起 |
| 支線 | [standard.md](standard.md) | 標準：退什麼、什麼只記成算貴的、語言那一條、順序、一批多大、上限 |
| 支線 | [butler.md](butler.md) | 有執事時：信等它的條子、問題抄給它、它替使用者答的 |
| 實作 | [impl.md](impl.md) | 規範不要求：`X/attention/` 裡的檔、出廠的標準與上限、使用者看到的樣子、定時掃、`me` |

會跑的：沒有。實作在夾外，是 `proto9/lib/agent/attention`。
