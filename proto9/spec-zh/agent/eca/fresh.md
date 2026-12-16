這份是 eca 規範的支線「每一輪一段新對話」：畫面關著時，每一輪都另起一段新的對話，不接上一輪。

# eca：每一輪一段新對話

← [eca](readme.md)

history、`X agent llm` 見 aos規範/agent；`X agent compact`、「換掉哪一段」「compact 接著做」見 aos規範/agent/compact。CLI 轉接、「同一個對話」「畫面開著時擋掉」見主線。

## 每一輪一段新對話

CLI 轉接可以設成「每一輪一段新對話」（例如 eca-llm 自己的 `--fresh`）：畫面關著時，每一輪都另起一段新的對話，不接上一輪。

- 新的那段的識別照樣記下來（同主線「同一個對話」）：之後開畫面，畫面接的是最後一輪那一段。
- 畫面開著時，照主線「畫面開著時擋掉」（或照 eca 的擴充，把話接進畫面裡那一段），這個設定不管。
- agent 這邊照舊：history 照記，llm 的介面不變。它記得什麼只看 CLI 那一段，所以要跨輪記的東西由 agent 自己寫進檔（例如工位的 notes.md）。
- 怎麼設（轉接自己的旗標或別的）、設了以後 `X agent llm` 印出來長什麼樣，是實作。

### 每一輪一段新對話的不壓

帶 `--fresh` 的 eca 不壓縮：`X agent compact` 不問模型、不改 history，返回碼 0，stdout 一行 `nothing to compact` 開頭、說明這一隻每輪是新對話。這是 aos規範/agent/compact 的「換掉哪一段」裡不做的那一種：不發事件，照「compact 接著做」接著做。
