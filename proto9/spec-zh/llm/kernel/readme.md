這份是 aos llm kernel：llm 領域的 kernel，擋在模型端點前面排程，管模型名單、preset、call、排隊、返回碼、金鑰、用量與 hook。

# kernel：llm kernel 規範

← [llm](../readme.md)

llm kernel 是一隻 proc，背後接真正的模型端點；它的 `llm call` 就是一個 llm。它只認登記過的模型：名字是它自己取的，可以只講能力，真名只在它這邊；`llm models` 列出有哪些可用、各自收不收圖、回不回圖。可以在模型上套 preset。同時往後面送的有上限，超過的排隊。金鑰只在它這邊，用量只記不擋，`before_call` 的 hook 可以擋下一次呼叫。

做 llm kernel 的人，與要透過它問模型、查用量、掛 hook 的人要讀。

## 由來

大家都直接叫某個 llm 端點，背後那個實際的端點就要承壓。llm kernel 擋在中間當降壓器：請求進到最後的端點之前，先在它這裡排程。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 定位（llm kernel 是什麼、L 是一隻 proc、在哪收請求、llm status、log）、模型名單與 preset、llm call、排隊與停、返回碼 |
| 細項 | [main-detail.md](main-detail.md) | 主線幾條的邊角：L 自己的清單（`L/meta.json`、`L ext`）、舊的 status 檔、名單檔、`llm models -j`、登記成程式與 `$AOS_LLM_KERNEL`、`--from` 的名字、圖與 namespace、返回碼 1 與 2 的原因、stdout 的例子 |
| 支線 | [queue.md](queue.md) | 呼叫的號碼、`llm queue` 的每一行、`hold`、`go`、`drop`、`move_to`、停線跨重起、誰按的；細項在檔尾 |
| 支線 | [key.md](key.md) | 金鑰：只在 L 這邊、不出現在哪、遮掉、接另一個 llm 時；細項在檔尾 |
| 支線 | [tokens.md](tokens.md) | 用量（只記不擋）：回覆的 `"usage"`、流水帳、`llm tokens`；細項在檔尾 |
| 支線 | [hook.md](hook.md) | hook：`before_call`、被擋下的返回碼 5、hook 叫不起來時；細項在檔尾 |
| 支線 | [as-llm.md](as-llm.md) | 在物件自己這一級帶 llm：agent X 也是一個 llm kernel；歸 X 的、停與起、拿掉、X 沒帶 llm；細項在檔尾 |
| 實作 | [impl/](impl/readme.md) | 標準的 llm kernel 自己的選擇，規範不要求：名單的檔與鍵、出廠約定的三個模型名字、上限（`llm limit`、`limit set`、`L/llm/limits.json`）、它的讀數、什麼時候判斷、寫一串模型的 preset、後面回的 5、停線的檔、誰按的怎麼顯示；通知（通知誰、`llm quiet`、寄窗口的信） |

會跑的：沒有。
