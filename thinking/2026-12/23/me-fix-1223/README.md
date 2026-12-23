me-fix-1223：me 和 hu 查出來的七個錯都重現過、都修好了；最要緊的是 me answer、me drop 沒送到卻說成功。合不合併沒動，等他裁。

# me-fix-1223

← [12-23](../README.md)｜錯從哪來：[me-hu-1223](../me-hu-1223/README.md) 的 agreed.md「Repairs that need no ruling」

每一個都先在暫存安裝用沒改過的程式重現，再修。測試在 `proto9/test/misc/`。

| 錯 | 重現 | 修在 | 測試 |
|---|---|---|---|
| 沒送到（信或當面問）卻說成功、退 0 | 有 | `166adf467` | p-me-hu、p-attention、p-meweb 的 D1 |
| 同一輪 me 與 hu 都回，後面的蓋掉前面的 | 有 | `c0a309545` | p-me-hu 的 D2 |
| 重跑的空檔裡，那一筆從 `me ls` 消失、不再回來 | 有 | `6e73b3dd9` | p-me-hu、p-attention 的 D4 |
| `hu cancel` 取消的記成「已回」 | 有 | `eacc6addf` | p-me-hu、p-attention 的 D3 |
| 一輪好幾句時只丟掉一句，或桌上清過頭 | 有 | `49353b9d1` | p-me-hu、p-attention 的 D5 |
| 已結束的當面問再回一次，說成功但沒人收到 | 有 | `31a635ff4` | p-me-hu 的 D6 |
| `hu` 無聲退出；好幾個程式同時設 afk 會撞 | 有 | `0b64daf6a`（無聲退出在 `c0a309545`、`49353b9d1`） | p-me-hu 的 D7 |

最後一版在暫存安裝上：p-me-hu 54、p-attention 49、p-human 16、p-meweb 22、fit-test 的 agent/attention 283，都 0 不過。全套沒跑。改動在安裝換版後才生效。

meweb 的程式沒改：它看 attention 的結束碼，現在會跟著報失敗與原因。

## 要他裁的

`me drop` 一題，而問的那隻已經不在了，信永遠送不到。現在照「沒送到就留著」做，那一題會留在佇列，畫面多一行教他用 `attention rm` 拿掉。

- 甲：照現在。不會有假的成功；不在了的那隻的題要多打一行才清得掉。
- 乙：確定那隻的根已經不存在，`me drop` 就直接拿掉，並說「問的那隻不在了，沒有通知到」。少一步；只是暫時送不到的仍留著。

推薦乙：他說不想再被問，而那邊沒有人可以通知。

## 看到、沒修

- `hu wait` 在一輪正被放回重跑時，仍會把桌上那筆收走；再停一次會自己回來。
- 直接用 `agent ctl cancel` 取消的，桌上那筆留到下次 `hu wait` 才收（規範本來就這樣寫）。
- 正在 `listen` 的那隻若已經死了，仍算有人在等，所以信送不出時會算送到；規範寫明了。
- `parked` 事件比真的停下早一點點發出：三方看法不同，沒去重現，也沒改（`agentround.py` 當時由別條線拿著）。
