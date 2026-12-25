webchat proc：把一個網頁聊天分頁做成一個叫得動的 proc；頁面那半的腳本不在這個 repo（MaiGPT 的在 aos-comp-wsl 那個 repo 的 `maigpt-page/`），這裡只有它跟 W 之間的協定 `wcpage.py`。

# lib/webchat

← [lib](../README.md)｜規範：[spec/webchat](../../spec/webchat/readme.md)

## 入口

- `webchat`：原始碼夾 S 的 `.exec`（`S/.exec` 連到它，設定在 `S/webchat/conf.json`），由 `kernel exec` 不帶參數、`AOS_PROC_SELF=W` 起。服務 `W/.sock` 與 `W/webchat/.sock`（proc 的呼叫、自己的清單 `W ext ls|add|rm|help`〔也在 `W/ext/.sock`，登記在 `W/meta.json`，只帶 `webchat`〕，與 `webchat send|ls|rm|forget|queue|limit|status|features|hook|reload-page|help`），另在 127.0.0.1 開一個給分頁腳本輪詢的 HTTP 服務。出廠沒有它的原始碼夾，要自己做一個放在 `$AOS_HOME` 外面。裝好在 `bin/aos-webchat`。

## 模組

- `wcbase.py`：各部分共用的：help 的字、常數、`Bad`（退 2）、`parse_flags`、字數（照 UTF-16 單位算）。agent 的 wca（`lib/agent/wca`）也用。
- `wcconf.py`：`S/webchat/conf.json` 的設定（`port` 給 0 就挑空的、寫進 `W/webchat/port`，`limit`、`gap` 等）；沒給 `token_file` 時 W 第一次起來在 `W/webchat/token` 做一個 0600 的 token（32 個 16 進位字，之後沿用），分頁腳本的 `X-Aos-Bridge` 要等於它。
- `wcpage.py`：頁面那邊：一件工作（`Job`）、給分頁腳本的 HTTP 服務（`/script/next` 長輪詢、`/script/beat` 等）。`Host` 不是 `127.0.0.1:<port>`／`localhost:<port>` 一律 403（擋 DNS rebinding）；同時最多 32 條連線、一次讀寫卡 60 秒就斷，負的 `Content-Length` 是 400。
- `wcsend.py`：`send` 與排隊。
- `wcsession.py`：對話與留或刪（`W/webchat/sessions.json`）、`ls`、`rm`、`forget`。
- `wcreload.py`：`webchat reload-page`，W 自己多的呼叫。
