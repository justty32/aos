這份是擴充 claude 的支線「壓縮」：CLI 自己會壓它的對話，`compact` 項目把 `X agent compact` 改成叫 CLI 壓、這個項目預設帶著，與畫面開著時、失敗、自動壓、壓完要補的；細項在檔尾。

# claude：壓縮

← [claude](readme.md)

history、system、llm 的上限見 aos規範/agent；`X agent compact`、「compact 先停」「換掉哪一段」「換成摘要」「compact 接著做」「compact 失敗」「compact 的兩個事件」「不做自動壓」見 aos規範/agent/compact。CLI 轉接、畫面、「同一個對話」「不管的三樣」「每一輪一段新對話的不壓」「沒有 AOS_AGENT_SELF 的不壓」、用量的紀錄見 aos規範/agent/eca；「斜線開頭的句子不投」見 aos規範/agent/eca/eca-a2a。起 CLI、「做不到時要說」、claude 這一級的項目見主線；`eca_compacted` 見支線 [hook.md](hook.md)。下面的 X 是一隻帶著 claude 的 eca 的根基（見主線「跑 Claude Code 的 eca 預設帶 claude」）。

## CLI 自己會壓

Claude Code 的對話快滿時自己壓，人也能在畫面上叫它壓。多滿才壓是使用者自己的設定。

照 aos規範/agent/eca 的「不管的三樣」，agent 的 history 不跟著改。壓完發 `eca_compacted`。

## compact 預設帶著

`X agent compact` 對每一隻 agent 都是同一件事；帶著 claude 的 eca 上，用 CLI 自己的壓，取代 aos規範/agent/compact 那一次問模型寫摘要。沒帶 claude 的，`X agent compact` 照 aos規範/agent/compact（見主線「誰能帶 claude」）。

- 帶著 claude 的 eca 都帶著 `compact`，除非拿掉過。什麼都沒登記就是帶著。
- `X eca claude ext rm compact` 拿掉，並登記在本體裡 claude 這一級的清單（見 aos規範/base/ext 的「清單是登記」）。`X eca claude ext add compact` 再帶上。兩個都從下一次 `X agent compact` 起算。
- llm 那一行自己帶了設定檔的（見主線「不動使用者自己的設定」）：看不到 CLI 壓了沒；CLI 不是 Claude Code 的：它沒有這個壓。這兩種 `compact` 不算數，`X agent compact` 照 aos規範/agent/compact。`X eca claude ext ls` 照樣列 `compact`，後面接一行英文警告，說它不算數與原因。
- CLI 壓不壓，在 `X agent compact` 開頭就定了；那中間有 hook 改了清單，下一次才算。

## 沒帶 compact 項目時

拿掉了 `compact`：`X agent compact` 照 aos規範/agent/compact：問一次 llm 寫摘要，換掉 agent 這邊 history 的前一段。

CLI 那邊的對話不會因此變短：寫摘要那一次也進了那段對話。

## compact 項目

帶了 `compact`：`X agent compact [指示]` 改成叫 CLI 壓它自己那段對話，不另問模型寫摘要。

- 先照「compact 先停」停住，同時只做一次。
- 叫 CLI 壓，指示原樣交給它。
- 壓成了，把 agent 這邊 history 裡要換掉的那一段（照「換掉哪一段」，還沒答到的話不換；最後不另留 K 則）換成一則，樣子照「換成摘要」，文字是 CLI 這次寫的摘要。拿不到摘要就寫一句，說這之前的已經由 CLI 壓過。
- 照「compact 接著做」接著做，發 `compacted`，`"replaced"`、`"kept"` 照 agent 這邊的 history 算。CLI 那邊照樣發 `eca_compacted`。
- `-k`：留多少由 CLI 自己定，不能指定。給了 `-k`，返回碼 2，stdout 用英文說明，什麼都不做。
- 那一次 CLI 有回用量的，照 aos規範/agent/eca 的用量的紀錄記，`kind` 是 `compact`。

## 畫面開著時不替他壓

帶了 `compact`、畫面開著：`X agent compact` 返回碼 1，stdout 用英文說請在畫面上自己叫它壓，或關掉畫面再叫。什麼都還沒開始做，所以不算「compact 失敗」：不停住 agent，不發 `compact_failed`。指令投不進畫面（見 aos規範/agent/eca/eca-a2a 的「斜線開頭的句子不投」）。

## 沒有 AOS_AGENT_SELF 時

不管帶不帶 `compact`，寫摘要那一通會在沒有 `AOS_AGENT_SELF` 的情況下送出時，照 aos規範/agent/eca 的「沒有 AOS_AGENT_SELF 的不壓」：不起 CLI，算「compact 失敗」。`X agent compact` 開頭已經定了由 CLI 壓、之後到那一通之前有 hook 拿掉 llm-self 的，也是這樣。

## 沒有對話可壓時

帶了 `compact`、CLI 那邊還沒有對話，或這一隻每一輪是一段新對話（這個最先看，在 `-k` 與畫面之前）：照 aos規範/agent/eca 的「每一輪一段新對話的不壓」，返回碼 0，stdout 一行 `nothing to compact` 開頭，不發事件。

## CLI 沒壓成

CLI 回錯、到了 llm 的上限、這個版本不收這個指令：照「compact 失敗」。history 一個字不改，返回碼 1，原因在 stdout，發 `compact_failed`，接著做原本的事。

## 自動壓交給 CLI

帶了 `compact` 的，什麼時候壓由 CLI 自己看。出廠那支自動壓的 hook（見「不做自動壓」）遇到帶了 claude 這一級 `compact` 項的 eca 不叫 compact。

## 壓完要補的

壓完之後 system 還在。別的要它壓完再讀一次的，掛 agent 的 hook 在 `eca_compacted`，或用 `S/eca/claude/hooks.json` 掛 CLI 的 hook 補上。

## 細項

### compact 項目

- 這一次不帶 `"round"`，不是一輪；用同一個 llm 的上限。
