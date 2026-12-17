llm kernel：一個 proc 管一份模型名單，排隊、記帳、把一次呼叫交給真的模型。

# lib/llm/kernel

← [lib](../../README.md)｜規範：[spec/llm/kernel](../../../spec/llm/kernel/readme.md)

## 入口

- `llm-kernel`：原始碼夾 S 的 `.exec`（出廠的 `src/llm` 連到它），由 `kernel exec` 不帶參數、`AOS_PROC_SELF=L` 起。模型與預設讀 `S/llm/conf.json`（每次起時讀）；服務 `L/.sock` 與 `L/llm/.sock`：proc 的呼叫與 `llm models|presets|status|call|queue|tokens|hook|help`。裝好在 `bin/llm-kernel`。

## 模組

- `llmkbase.py`：幾個部分共用的：旗標、上限與逾時、用法與 help 的字、`Bad`（退 2 的錯）。
- `llmkconf.py`：`S/llm/conf.json` 的模型與預設，`llm models`、`llm presets`，`llm call` 的參數怎麼讀。
- `llmksend.py`：把一次呼叫交給模型：另一支 llm（它的 2、3、5 照傳回），或 L 自己經 `lib/llm/oaicli.py` 問 OpenAI 格式的網址；帳本與 `llm tokens`。
