這份是 agent 的擴充 image 的規範：帶了它的 agent 才收圖，人在 say、ask 附的圖，與模型回的圖。

# image：擴充 image

← [agent](../readme.md)

image 只當 agent 的擴充存在。帶了它，say、ask 可以用 `--image` 附圖：agent 抄一份進本體，記在 history 那一則的 `"media"`，問模型時一起交給 llm；llm 的回覆帶圖時也收下。沒帶的 agent 是純文字的：`--image` 在門口就退回，history 裡不會有圖。

模型看不看得懂圖、會不會畫圖，看配的是哪個 llm。image 只管 agent 這一側收不收。

要給 agent 看圖、要拿模型畫的圖的人，與做 agent 的人要讀。

## 由來

只做文字的 agent 不必為圖多擔一份東西；它配的 llm 不收圖時，圖收下了也只會在問模型時被打回。所以收圖是一個擴充：要的才帶，沒帶的在門口就說不收。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 當擴充（誰能帶、帶上與拿掉、拿掉時清掉圖、東西在哪、停與再起、沒帶時）、附圖、圖記在哪、存與清、history 碰到圖、llm 不收圖時 |
| 支線 | [image-gen.md](image-gen.md) | 模型回的圖：收下、印在回答後面、收不下時、只有本體這一份、沒有本體時、沒帶 image 時；細項在檔尾 |
| 實作 | [impl.md](impl.md) | 規範不要求：每張多大、一句幾張的上限，抄的圖放哪 |

會跑的：沒有。
