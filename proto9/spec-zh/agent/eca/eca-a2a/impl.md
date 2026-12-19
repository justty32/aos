這份是擴充 eca-a2a 的實作檔：這裡哪些 CLI 有收件口、投進 Claude Code 收件口的話怎麼包、投遞最多等多久、開關怎麼關、畫面裡那一輪怎麼停。

# eca-a2a：實作

← [eca-a2a](readme.md)

這個檔裡的規範都不要求：別的實作可以支援別的 CLI、用別的包法、選別的數字。

## 先投進畫面

- 這裡只有 Claude Code 有收件口；codex、pi 沒有，所以它們的開關等於關著。
- 收件口是 Claude Code 在 `SessionStart` hook 的環境變數 `CLAUDE_CODE_MESSAGING_SOCKET` 寫的那個 socket。畫面的 hook 用 `--settings X/eca/a2a/settings.json` 交給它：`SessionStart`、`UserPromptSubmit`、`Stop`、`StopFailure`、`Interrupt`，都跑 `eca-a2a-hook X`，加上 `"crossSessionInbound": "accept"`。

## 每一則寫明寄件人

每一則是 socket 上的一行 JSON：`{"type": "user", "message": {"role": "user", "content": …}}`。內容包成 `<cross-session-message from="aos-<12 個十六進位字>" from-name="<寄件人>">`、本文、一行說這是 aos 替它的 agent 投進來的，再接結尾的標籤。

- 那 12 個字每一則都不同。`UserPromptSubmit` 看到它，那一則就算收到了。
- 寄件人拿掉 `"`、`<`、`>`、`&` 與控制字元。超過 1024 字只留尾巴，前面寫 `...`。空的寫 `aos-notify`。

## 投到了

T 預設 30 秒。`eca-llm --a2a-wait S` 可以改。

## eca-a2a 的開關

- `eca-llm` 自己的旗標寫在 CLI 名字後面、CLI 自己的旗標前面。`--no-a2a` 關、`--a2a` 開，都寫時最後一個算。
- CLI 自己的旗標裡已經有 `--settings` 時就算關著：eca-llm 不合併、也不蓋掉那個檔。
- 沒帶 eca-a2a 的 eca，agent 叫 eca-llm 時在 CLI 名字後面插 `--a2a-unlisted`；`X agent llm` 照舊印設的那一行。
- `X eca peek status` 的 `a2a:` 那行說現在是哪一種。

## 被取消的一輪停下它那一輪

- 鍵由 agent 在被取消或逾時的那一次結束後送：eca-llm 被連整組殺掉，送不了。用的是畫面自己的 server 上的 `tmux send-keys … Escape`（`ecaa2aesc.py`）。
- 它看的是：eca-llm 被殺時留下的 `X/eca/a2a/waiting`，裡面是它那些話的收據 id（`{"ids"}`）；事件檔；`X/eca/busy`。`waiting` 不管哪種情形都拿掉，agent 正在停、畫面已經不在時也是。
- Claude Code 對那個 Escape 跑的是 `Interrupt` hook，不是 `Stop`；hook 帶那一輪的 `prompt_id`，跟那一輪 `UserPromptSubmit` 的一樣。`prompt`、`interrupt` 行與 `X/eca/busy` 都記著它。

## 有人停下那一輪

- eca-llm 看到一行 `interrupt`，它的 `prompt_id` 是收進它那些話的某一輪、而那些話還沒答完時，就不再等：寫 `X/eca/a2a/stopped`（`{"ids": 這一輪那些話的 id, "at"}`），退 1。
- agent 在一輪的每一次問模型之後讀 `X/eca/a2a/stopped` 並拿掉。它寫的正好是這一輪的 id、而且是在這一次開始之後寫的，agent 就像 `ctl cancel` 一樣丟掉這一輪，並寫那行 log。eca open 也會拿掉這個檔。
