這夾（spec-zh）是規範的中文版：規範怎麼分、怎麼擺、怎麼寫見 spec/；base（與它底下的 iface、req、ext、hook、home）、proc（與它底下的 kernel、ns）、llm、webchat、agent 都在這裡。

# spec-zh

← [proto9](../README.md)

版本：0.1.0。整個 spec-new 一個版本，各份規範不寫自己的版號，也不寫需要別份幾版以上。

這夾是中文版；主版是英文的 `proto9/spec-new`，以它為準。

`proto9/iface` 是這些規範舊的那一份，已凍結：只讀、不改。

## 夾裡有什麼

| 檔 | 是什麼 |
|---|---|
| [spec/](spec/readme.md) | 這夾裡的規範怎麼分、怎麼擺、怎麼寫：四塊與先後順序、檔名與大小、用字與版面 |
| [base/](base/readme.md) | 基礎通用規範；底下的子領域依序是 iface、req、ext、hook、home |
| [proc/](proc/readme.md) | proc 規範：跑著的東西共通要答的呼叫；底下的子領域是 kernel、ns |
| [llm/](llm/readme.md) | llm 介面：叫一個 llm 時 stdin、stdout、返回碼怎麼寫；支線有給圖、tooldef，子領域是 llm kernel |
| [webchat/](webchat/readme.md) | webchat 介面：把一個網頁聊天頁面包成一隻可以叫的 proc；`send` 送一句等它答完、對話、排隊與上限、去留；支線有必備與可有可無、hook |
| [agent/](agent/readme.md) | agent 規範：一隻跑著的 agent 怎麼對話、控制、問模型、用工具、掛 hook、停了再起；底下有它的擴充與 timer、mail |
| [impl/](impl/readme.md) | 實作規範：實作 aos 的程式碼怎麼擺、多大、怎麼取名、怎麼檢查；各語言共通的規矩，底下有 py、cpp |
