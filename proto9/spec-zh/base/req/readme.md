這份是 aos 請求規範：對一個有行程在接的物件（`.sock`、`.in`／`.out`）寫 argv 與 stdin，讀回覆與返回碼。

# req：請求規範

← [base](../readme.md)

一次請求＝根基＋argv＋stdin，得到回覆與返回碼。根基是一個物件，有行程在它的 `.sock`（或 `.in`／`.out`）上接。回覆一框一框送，最後一框是收尾，帶返回碼。

發請求的、收請求的、轉發請求的程式都要讀。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 請求是什麼、發請求的兩種方式、在哪收請求由各領域寫、返回碼與框、請求過去的只有 argv 與 stdin、不替人挑邊、附的程式是包裝 |
| 細項 | [main-detail.md](main-detail.md) | 發請求的兩種方式的邊角：sock 的兩種、第一行的空白與引號、另一種寫法的順序、收拾、連不上 |
| 細項 | [main-detail-frame.md](main-detail-frame.md) | 返回碼與框的邊角：框頭的寫法、轉發、回覆不完整時那行英文 |
| 支線 | [later.md](later.md) | 之後要跑的程式：先登記、之後由收下的那一方每次跑一次的 `<target> [argv...]`；帶 `$` 的字、經請求登記的、寫在檔裡的、登記的一律是跑、叫不起來與跑了失敗、逾時與被取消 |
| 細項 | [later-detail.md](later-detail.md) | later.md 幾條的邊角：用誰的 env 換、列出時怎麼印、殼裡的單引號、哪些算叫不起來 |
| 支線 | [top.md](top.md) | 根基的頂層建議只放哪些名字；檢查的程式 layout-check |
| 實作 | [impl.md](impl.md) | 規範不要求：怎麼連到路徑很長的 unix socket、參數寫成 JSON 字串時非 ASCII 的字 |
| 宣告 | `decl.json` | 這個介面 `aos-spec/base/req` 的宣告：每一級都收的 `req help`。意思看上面各頁。只在英文正本樹 |

會跑的：沒有。發請求的實作在夾外，是 `proto9/lib/base/cmd/` 的 aos 指令；layout-check 在 `proto9/lib/base/req/layout-check`。
