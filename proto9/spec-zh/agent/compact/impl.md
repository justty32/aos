這份是 compact 擴充的實作檔：標準實作出廠的兩支自動壓的 hook、放在哪、門檻怎麼設。

# compact：實作

← [compact](readme.md)

這個檔裡的規範都不要求：別的實作可以出別的 hook、選別的數字，或不出。

## 不做自動壓

出廠兩支通知 hook，在 `$AOS_HOME/lib/agent/compact/`。預設都沒掛。要掛就給絕對路徑或會換的字（見 aos規範/base/req 的「帶 $ 的字」），例如 `X agent hook llm add $AOS_HOME/lib/agent/compact/compact_auto`。

### compact_auto

- 事件：`llm`。這次呼叫的用量 `ctx`（沒有 `ctx` 就看 `in`）超過門檻，就叫 `X agent compact`。
- 門檻是 `X/agent/compact_at` 裡的數字（一行）；沒有這個檔就是 100000。
- 不動的：摘要自己那次呼叫、沒有用量的呼叫、接在帶 `--fresh` 的 llm 上的 agent（`eca-llm`，與 aos規範/llm 實作檔那三支直連的）、CLI 自己壓的 eca：帶著 claude 又帶著 compact 項目的（預設就帶著；見 aos規範/agent/eca/claude 的「自動壓交給 CLI」「compact 預設帶著」）。是哪一種由它問 agent（`X agent compact --who`，help 裡不列）。
- 剛壓完時，要等摘要後面再有 12 則才壓；用量超過門檻的 1.5 倍就不等。

### compact_idle

- 事件：`done`。每次 `done` 在 X 上設一個叫 `compact-idle` 的 timer，時間到就叫 `X agent compact`。時間到之前又有一輪，timer 往後挪。
- 時間寫在 `X/agent/compact_idle`（一行，timer 的時長，例如 `3600` 或 `1h`）；沒有這個檔就是 1 小時。
