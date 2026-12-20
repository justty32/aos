這份是 aos 請求規範：把 argv 和 stdin 寫給一個有 process 接收它們的物件（`.sock`、`.in` / `.out`），再讀回回覆和返回碼。

# req：請求規範

← [base](../readme.md)

一次請求 = 根基 + argv + stdin，得到一個回覆和一個返回碼。根基是一個物件，它有個 process 在 `.sock`（或 `.in` / `.out`）上接收請求。回覆一個 frame 一個 frame 地送；最後一個 frame 是結束 frame，帶著返回碼。

這份規範給送出、接收或轉送請求的程式看。

## 夾裡有什麼

| 組 | 名稱 | 內容 |
|---|---|---|
| 主線 | [main.md](main.md) | 請求是什麼、送請求的兩種方式、每個領域說明在哪裡接收請求、返回碼和 frame、請求只帶 argv 和 stdin、run 和請求之間不互相退回、附帶的程式是包裝 |
| 細項 | [main-detail.md](main-detail.md) | 送請求兩種方式的邊角情況：兩種 sock、第一行的空白和引號、其他寫法的順序、清理、連不上 |
| 細項 | [main-detail-frame.md](main-detail-frame.md) | 返回碼和 frame 的邊角情況：frame 標頭怎麼寫、轉送、回覆不完整時的那行英文 |
| 支線 | [later.md](later.md) | 稍後要跑的程式：先登記的 `<target> [argv...]`，由收下它的一方每次跑一次；帶 `$` 的字、由請求登記、寫在檔裡、登記的程式一定會跑、叫不到與跑了但失敗的差別、逾時和取消 |
| 細項 | [later-detail.md](later-detail.md) | later.md 的邊角情況：用誰的 env、列出時怎麼印、shell 裡的單引號、什麼算「叫不到」 |
| 支線 | [top.md](top.md) | 根基最上層該放哪些名字；檢查程式 layout-check |
| 實作 | [impl.md](impl.md) | 規範不要求的部分：連到路徑很長的 unix socket、JSON 字串參數裡的非 ASCII 字元 |
| 宣告 | `decl.json` | 這個介面的 decl 檔，`aos-spec/base/req`：X 收到請求 `help` 就回答。上面各頁說明它的意思 |

可跑的檔：沒有。送請求的實作在夾外面，在 `proto9/lib/base/cmd/` 裡的 aos 指令；layout-check 在 `proto9/lib/base/req/layout-check`。
