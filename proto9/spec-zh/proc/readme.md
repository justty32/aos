這份是 aos proc 規範：一隻跑著的東西（執行期本體）共通要答的呼叫，停、狀態、原始碼位置，與 `ctl`、`state` 這兩個名字歸誰。

# proc：proc 規範

← [spec](../readme.md)

一隻 proc 是一個執行期本體。它答 `ctl stop`（讓自己停）與 `state`（現在的狀態）；收請求的 proc 還要收 `state` 與 `log` 兩個請求。停之前要先回完手上的呼叫。`ctl` 與 `state` 這兩個名字歸這份管，別的領域不往裡面加東西。

做 proc 的人，與要停別人、讀別人狀態的人要讀。

## 由來

跑著的東西屬於各個領域，要停它、讀它狀態的人不必先知道它是哪個領域的。這份定下每隻 proc 都答的幾個呼叫，與 `ctl`、`state` 這兩個名字歸誰，讓這幾件事對每隻 proc 都一樣。

## 夾裡有什麼

| 組 | 名字 | 是什麼 |
|---|---|---|
| 主線 | [main.md](main.md) | 起與停（起它的那一方、`ctl stop`、停之前先回完）、狀態與原始碼（`state`、`src`、有 sock 的也收 state 與 log）、共通的規矩（不認得的呼叫、`ctl` 與 `state` 歸 proc、絕對路徑怎麼認、少寫、不要一直長） |
| 細項 | [main-detail.md](main-detail.md) | 主線六條的邊角：`ctl stop` 先回再停、開始停時先拿掉入口、`state` 拿掉與沒拿掉時、`X log` 沒有 log 時、`ctl` 與 `state` 還可以怎麼用、各系統的絕對路徑 |
| 支線 | [pause.md](pause.md) | 可選的 `ctl pause`、`ctl resume`：停住與接著做 |
| 支線 | [cwd.md](cwd.md) | 可選的 `cwd`、`cwd set`：看與換 cwd；細項在檔尾 |
| 支線 | [log.md](log.md) | 可選的 log：給人看的經過，找哪個檔、誰開檔、上限、格式、怎麼讀；細項在檔尾 |
| 子領域 | [hook/](hook/readme.md) | hook 介面：某件事發生時去跑一支程式，怎麼掛、怎麼叫、怎麼擋，另一份規範 |
| 子領域 | [kernel/](kernel/readme.md) | kernel 規範：起 proc、收掉 proc、管底下的 proc，另一份規範 |
| 子領域 | [ns/](ns/readme.md) | namespace 規範：把一隻 proc 關起來跑，只給它清單上寫的路徑、網路、行程、記憶體與 CPU、環境變數，另一份規範 |
| 宣告 | `decl.json` | 這個介面 `aos-spec/proc` 的宣告：主線要有 sock 的 proc 都收的字（`ctl`、`state`、`status`、`log`），include `aos-spec/base/req`。可選的字（`src`、`cwd`、`ctl pause`）不在裡面。字的意思看上面各頁。只在英文正本樹 |

會跑的：沒有。
