這份是 aos proc 規範：每個跑著的東西（runtime 本體）都要回應的呼叫、停、狀態、原始碼位置，還有 `ctl` 和 `state` 這兩個名字歸誰。

# proc：proc 規範

← [spec](../readme.md)

proc 是一個 runtime 本體。它回應 `ctl stop`（自己停）和 `state`（目前的狀態）；收請求的 proc 也收 `state` 和 `log` 這兩個請求。停之前，它先回完手上還沒回的呼叫。`ctl` 和 `state` 這兩個名字歸這份規範；其他領域不能在上面加東西。

要做 proc、要停別的 proc、或要讀它們的狀態，就讀這份。

## 由來

跑著的東西分屬很多領域。要停它或讀它狀態的人，不該先知道它屬於哪個領域。這份規範定下每個 proc 都要回應的幾個呼叫，也定下 `ctl` 和 `state` 這兩個名字歸誰，讓每個 proc 都用同樣的方式停、讀。

## 夾裡有什麼

| 組別 | 名稱 | 說明 |
|---|---|---|
| 主線 | [main.md](main.md) | 起和停（誰來起它、`ctl stop`、停之前先回完手上的呼叫）、狀態和原始碼（`state`、`src`、有 sock 的 proc 也收 state 和 log）、共同的條（不認得的呼叫、`ctl` 和 `state` 歸 proc、怎麼認出絕對路徑、少寫、不留會一直長大的東西） |
| 細項 | [main-detail.md](main-detail.md) | 主線六條的邊角情況：`ctl stop` 先回再停、開始停時移掉的項目、移掉後和沒移掉時的 `state`、沒有 log 時的 `X log`、`ctl` 和 `state` 還能怎麼用、各系統的絕對路徑 |
| 支線 | [pause.md](pause.md) | 選用的 `ctl pause`、`ctl resume`：暫停和繼續 |
| 支線 | [cwd.md](cwd.md) | 選用的 `cwd`、`cwd set`：看和改 cwd；細項在檔尾 |
| 支線 | [log.md](log.md) | 選用的 log：寫給人看的紀錄；哪個檔、誰開檔、上限、格式、怎麼讀；細項在檔尾 |
| 子領域 | [hook/](hook/readme.md) | hook 介面：事情發生時跑一個程式；怎麼註冊、叫、擋；獨立的規範 |
| 子領域 | [kernel/](kernel/readme.md) | kernel 規範：起 proc、殺 proc、管底下的 proc；獨立的規範 |
| 子領域 | [ns/](ns/readme.md) | namespace 規範：把 proc 關起來跑，只給它清單上列的路徑、網路、行程、記憶體、CPU 和 env；獨立的規範 |
| 宣告 | `decl.json` | 這個介面 `aos-spec/proc` 的 decl 檔：先過 `aos-spec/base/req` 的子檢查，再查 `state` 和 `status` 返回碼是 0。不查 `ctl stop`，也不查 `log`（proc 可以不留）和選用的字（`src`、`cwd`、`ctl pause`）。這些字的意思見上面各頁 |

可跑的檔：無。
