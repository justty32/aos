這份是 eca 規範的支線「每一輪一段新對話」：畫面關著時，每一輪都另起一段新的對話，不接上一輪；以及沒有 `AOS_AGENT_SELF` 時不壓。

# eca：每一輪一段新對話

← [eca](readme.md)

history、`X agent llm`、`before_llm` 見 aos規範/agent；llm-self 見 aos規範/agent/llm-self；`X agent compact`、「換掉哪一段」「compact 接著做」「compact 失敗」見 aos規範/agent/compact。CLI 轉接、「同一個對話」「畫面開著時擋掉」「轉接靠 AOS_AGENT_SELF」見主線。

## 每一輪一段新對話

CLI 轉接可以設成「每一輪一段新對話」：畫面關著時，每一輪都另起一段新的對話，不接上一輪。

- 新的那段的識別照樣記下來（同主線「同一個對話」）：之後開畫面，畫面接的是最後一輪那一段。
- 畫面開著時，照主線「畫面開著時擋掉」（或照 eca 的擴充，把話接進畫面裡那一段），這個設定不管。
- agent 這邊照舊：history 照記，llm 的介面不變。它記得什麼只看 CLI 那一段，所以要跨輪記的東西由 agent 自己寫進檔（例如工位的 notes.md）。
- 怎麼設（轉接自己的旗標或別的）、設了以後 `X agent llm` 印出來長什麼樣，是實作。

### 每一輪一段新對話的不壓

設成每一輪一段新對話的 eca 不壓縮：`X agent compact` 不問模型、不改 history，返回碼 0，stdout 一行 `nothing to compact` 開頭、說明這一隻每輪是新對話。這是 aos規範/agent/compact 的「換掉哪一段」裡不做的那一種：不發事件，照「compact 接著做」接著做。

### 沒有 AOS_AGENT_SELF 的不壓

沒有 `AOS_AGENT_SELF`，CLI 轉接不知道是哪隻 agent（主線「轉接靠 AOS_AGENT_SELF」），手上就沒有這隻 agent 的對話：每一通都是它自己的一段新對話。CLI 會在沒看過要換掉的那幾則的情況下回答寫摘要的要求。

所以 `X agent compact` 寫摘要那一通若會在沒有 `AOS_AGENT_SELF` 的情況下送出（agent 沒帶 llm-self），agent 不叫 llm。這算「compact 失敗」：history 不改，返回碼 1，stdout 用英文說原因，發 `compact_failed`。在那一通送出時才看，在 `before_llm` 之後，所以中間有 hook 拿掉 llm-self 也算。「每一輪一段新對話的不壓」先看。
