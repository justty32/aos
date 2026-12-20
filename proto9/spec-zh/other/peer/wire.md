這份是 peer 規範的 hub 支線：兩個 port 共用的檔案存放處、hub 裡怎麼擺、貨櫃、一台機器的清單、版本，以及誰寫什麼、誰刪什麼。

# peer：hub

← [peer](readme.md)

信和信裡的鍵見 aos規範/agent/mail。port、stub、位址和 `sync` 見 [main.md](main.md)。下面說的「這台機器」是跑 port 的機器，M 是這個 port 代表的機器。

## hub

hub 是放檔的地方，每個 port 都能從這裡取檔，也能把檔推上去。機器不會彼此連線：每個 port 只跟 hub 溝通。用什麼來存檔由實作決定；同一個 hub 的所有 port 都用同一種。

只要能寫入 hub，就能放一封信進去，寄件人可以填任何人。port 不會檢查貨櫃是誰寫的。

## hub 裡怎麼擺

```
mail/<to machine>/<from machine>/<UTC time>-<number>.json    one bundle
tree/<machine>.json                                          that machine's list
```

- `<UTC time>` 寫成 `20261217T083000Z`。`<number>` 是六位數，port 每裝一個貨櫃就把編號往上加，這樣檔名會照裝貨順序排列，而且永遠不會重複。
- 這台機器上代表 M 的 port 只寫入 `mail/<M>/<this machine>/` 和 `tree/<this machine>.json`，也只在 `mail/<this machine>/<M>/` 裡刪檔。不同 port 絕不會動到同一個貨櫃。

## 貨櫃

一個貨櫃是一個 JSON 物件，裝著一次 `sync` 裝進去的信。

```
{"aos_peer": 1, "from": "comp-wsl", "to": "manjaro", "packed_at": "2026-12-17T08:30:00Z",
 "items": [{"kind": "mail", "letter": {"id": 7, "from": "comp-wsl/root/repo-aos/alt",
            "to": "manjaro/root/repo-aos/main", "at": "2026-12-17T08:12:41Z", "title": "..."}}]}
```

- `"from"` 和 `"to"` 都是機器名稱，要跟貨櫃所在路徑的夾名對得上。
- 每一項都有 `"kind"`；唯一的種類是 `"mail"`，這一項的 `"letter"` 就是一封信。
- 信裡的 `"to"`、`"from"` 和 `"reply_to"` 用 hub 的格式寫（見「位址」）。其他鍵都照寄件人原本寫的留著。

## 清單

`tree/<machine>.json` 列出一台機器上有信箱的 agent：

```
{"aos_peer": 1, "machine": "manjaro", "listed_at": "2026-12-17T08:30:00Z", "agents": ["repo-aos/main", "user"]}
```

- 每一項都是從那台機器的根算起的路徑；根本身寫成 `""`。
- 沒有信箱的 kernel 和 proc 不列進去，所以也不會有 stub。
- 每台機器寫自己的清單，只有 agent 有變動時才重寫。

## 版本

`"aos_peer"` 是這兩種格式的版本，目前是 `1`。port 遇到不認得的版本，就不動那個檔。

## 卸完才刪

貨櫃裡的每封信都處理完，port 才會從 hub 刪掉貨櫃。信放進信箱、回了失敗通知信，或記成無法確定，都算處理完。在那之前，貨櫃會留著，port 會在自己的機器上記下這個貨櫃裡哪些信已經處理完。

## 細項

### hub 裡怎麼擺

`mail/` 底下的檔名不符合 `<UTC time>-<number>.json`，或不是一般檔，就當作讀不了的貨櫃。

### 貨櫃

貨櫃不是 JSON 物件、版本不認得、`"from"` 或 `"to"` 跟所在路徑的夾名對不上、`"items"` 不是清單，或有一項不是 `{"kind": "mail", "letter": {...}}`，就讀不了。port 會把整個貨櫃留在 hub，一封信都不卸，並通知這個 port 的 agent 一次。

### 清單

- 如果一項不是由名稱組成的路徑（名稱用字母、數字、`_`、`.`、`-`，各段用 `/` 接起來），或有一段叫 `agent`，就跳過這一項：stub 會把自己的檔放在叫這個名字的夾裡。
- 只要 M 沒有清單，或清單讀不了，port 就不會移除任何 stub。
- 如果收到 M 上某個 agent 寄來的信，而那個 agent 還沒有 stub，port 就會建一個，這樣回信才有地方送。
