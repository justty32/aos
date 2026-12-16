這份是示意：照 07 的寫法，wca 規範裡那一段 as 會長什麼樣；不寫進規範，內容從 proto9/iface/wca 第 4、15～17 條整理，施工時要逐句對。

# 08 wca 示意：`aswca.md`

← [入口](README.md)

wca 現在把這些散在開頭、第 4、7、15、16、17 條；照 07 就是收成一段。

```
這份是 wca 規範的支線「as-wca」：agent 的 X 這一級多帶一個 wca 領域時怎樣。

# wca：as-wca

← [wca](readme.md)

用到的詞：agent 見 agent 規範；`ext`、清單、登記見 aos規範/base/ext。X 是那隻 agent 的根基，W 是它用的 webchat proc。

## 誰能帶 wca

agent 的 X 這一級。前提：它的 llm 是 webchat 轉接，而且帶了擴充 llm-self。

## 帶上與拿掉

- 原始碼夾最上層清單寫了 `wca`，前提也成立，就一開始帶。沒寫但前提成立的也算，起來後照實際登記。
- 不能當場 `add`、`rm`：是不是 wca 看 llm。要變，就換 llm。
- 跑著時 llm-self 被拿掉，當場不算 wca。

## wca 的東西在哪

- `X/wca/`：它對著 W 上哪一段對話的記錄。
- 只在 X 收請求，argv 以 `wca` 開頭：`session`、`new`、`ext`。

## X 停與再起時

- 停：正在問模型的那一次不等頁面答完，W 替它按頁面上的停止。
- 再起：接著同一段對話的記錄；沒答到的那一輪跟下一句一起送，那時換一段。
```

「不能當場 `add`、`rm`」現行規範沒有明寫，是照程式（`proto9/experiments/agent-1207/agentext.py:36-38`）整理的；寫進規範前要他確認。
