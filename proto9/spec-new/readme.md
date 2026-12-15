這夾（spec-new）是新的規範夾：裡面的規範照 structure.md 擺、照 writing.md 寫；base（與它底下的 iface、req、ext、hook、home）、proc（與它底下的 kernel）已經搬進來，其餘還沒搬。

# spec-new

← [proto9](../README.md)

版本：0.1.0。整個 spec-new 一個版本，各份規範不寫自己的版號。

## 怎麼讀

- 先看 [structure.md](structure.md)：一份規範固定四塊（簡介 → 主線 → 支線 → 細項），誰先誰後，檔名、大小、什麼時候拆檔與變成夾，與入口、標題的規矩。
- 寫或改規範前看 [writing.md](writing.md)：用字、版面、連結、用詞。

還沒搬的規範仍在 `proto9/iface`。

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| [readme.md](readme.md) | 這份入口 |
| [structure.md](structure.md) | 這夾裡的規範怎麼擺 |
| [writing.md](writing.md) | 這夾裡的規範怎麼寫 |
| [base/](base/readme.md) | 基礎通用規範；底下的子領域依序是 iface、req、ext、hook、home |
| [proc/](proc/readme.md) | proc 規範：跑著的東西共通要答的呼叫；底下的子領域是 kernel |
