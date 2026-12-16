這份是擴充 image 的支線「模型回的圖」：llm 的回覆帶圖時 agent 怎麼收、記在哪、怎麼印給人看，收不下時、沒有本體時、沒帶 image 時怎樣；細項在檔尾。

# image：模型回的圖

← [image](readme.md)

回覆帶的 `"media"`、「回的圖是 llm 寫的檔」「assistant 那則的圖」見 aos規範/llm 的支線「生圖」。ask、listen、chat、`done` 事件、沒問成、`llm_failed`、用量、一次性的 `agent ask`、log 見 aos規範/agent。「附圖」「圖記在哪」「抄的圖存在本體」「那一則不在了圖就不留」「拿掉 image 時清掉圖」見主線。下面的 X 是一隻 agent 的根基；除了「沒帶 image 時模型回了圖」，講的都是帶了 image 的。

## 收下模型回的圖

llm 的回覆帶 `"media"` 時，agent 收到那一刻就收下：

- 每一張照「附圖」查：path 是絕對路徑、讀得到、看檔頭是那四種圖、不超過上限。
- 都過了才抄進本體（見「抄的圖存在本體」），記在 assistant 那一則的 `"media"`。項裡的 `path` 是本體那一份，不帶 `name`。
- llm 給的那個檔不動（見 aos規範/llm 的「回的圖是 llm 寫的檔」）。
- 下一次問模型，這一則連 `"media"` 一起交給 llm：模型看得到自己畫的，能接著改。
- 回覆同時帶 calls：圖照記在那一則，工具照跑。

要不要畫由模型決定。agent 沒有「要它畫」的旗標：話裡說就好。

## 回答後面印圖

模型回了圖的那一輪，ask、listen、chat 印的回答，字的後面每張圖多一行：種類、大小、本體裡那一份的絕對路徑。

```
[image png 998404B /abs/X/agent/media/9f86d081884c7d65.png]
```

- 一輪裡好幾次回覆都帶圖的，都併在這一輪最後的回答後面。
- `done` 的事件 JSON 多帶 `"media"`：這一輪收下的圖，項同 history 那一則的。

## 模型回的圖收不下

有一張查不過：整個回覆不算數，一張都不抄，照 aos規範/agent 的「沒問成」停下。

- 原因用英文寫第幾張、為什麼、檔在哪。已經畫出來的檔還在 llm 那邊。
- `llm_failed` 的 `"exit"` 是 0。
- 這次的用量照記：圖已經畫了。

## 模型回的圖只有本體這一份

人給的圖，原檔還在人手上。模型畫的圖只有本體這一份：那一則不在了（見「那一則不在了圖就不留」「拿掉 image 時清掉圖」），圖就沒了。

要留的人，照回答後面那一行的路徑自己抄走。抄，不要搬：搬走了，之後每次問模型都交不到那張圖。

## 沒有本體時模型回的圖

沒有本體的（原始碼的一次性 `agent ask`）：模型回的圖照樣查，不抄。回答後面印的是 llm 給的原路徑；那個檔至少留一小時，要留就抄走。

## 沒帶 image 時模型回了圖

做了這個擴充的 agent 沒帶上 image，llm 的回覆卻帶了 `"media"`（例如只把 llm 換成會回圖的）：

- 字與 calls 照常，這一輪不算沒問成。算沒問成的話，下一句來時會重送，再畫一次。
- 圖不抄、不進 history。
- 不偷偷丟：回答後面每張圖多一行，寫種類、大小、llm 給的原路徑，再用英文說沒留、怎麼帶上 image、那個檔至少留一小時。X 的 log 記同一行。

## 細項

### 回答後面印圖

- `history ls` 裡模型回的圖，記號沒有檔名：`[image png 998404B]`。
- 用 say 的，之後 `listen <id>` 印的是同一串。

### 沒帶 image 時模型回了圖

那一行例如：

```
[image png 998404B /tmp/pics/ab12.png not kept: this agent does not carry the extension image ("X agent ext add image" takes it on); the file stays there at least one hour]
```
