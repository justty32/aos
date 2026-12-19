這份是 agent 的子領域 eca 的規範：一隻有畫面的 agent，把畫面裡的 CLI 當 llm 用。

# eca：eca 規範

← [agent](../readme.md)

eca（external coding agent）是一隻有畫面的 agent：畫面是一個一直開著、人可以接上去的終端機，裡面跑著 CLI（例如 Claude Code）。它的 llm 是一支 CLI 轉接，把每一次問模型交給這支 CLI 做完。eca 的領域名是 `eca`，只在 X 收請求（字以 `eca` 開頭）。

agent 規範每一條在 eca 上照舊，不換讀法；只有 `X agent history rm`、`set`、`summarize` 拒絕，因為對話在 CLI 那邊（見主線）。這份只加 eca 自己的。主線是 CLI 轉接與畫面（open、close、watch、peek）；支線有 as-eca、llm 的上限、用量的紀錄、每一輪一段新對話、hook 寫的事件檔、指令 eca-usage。eca 自己的擴充 eca-a2a、claude 是子領域；在一台電腦上給每個 CLI 名額的 eca kernel 也是。

要把 CLI 接成 agent、要開畫面看它做事或接手的人要讀。

## 由來

會寫程式的 CLI 自己會叫工具、改檔，一次做完一整件事。eca 把這支 CLI 當 agent 的模型用，agent 的對話、信、timer、hook 照舊；人也能打開同一段對話的畫面，看它做事或自己接手。

夾裡有什麼見 [index.md](index.md)。
