這份是從基礎通用規範的支線「宣告」切出來的 include：一份宣告怎麼 include 別份、位址是什麼又指到哪、`at`、什麼會進來、同一個鍵出現兩次、找不到、繞圈。細項在檔尾。

# base：include 宣告

← [base](readme.md)

「一份宣告」「檔或夾」「宣告的鍵」「宣告只是一句話」見 [decl.md](decl.md)；「介面」見 [main.md](main.md)；`$AOS_HOME`、`AOS_IFACE_DEFS` 與裝好的 `iface/` 見 aos規範/base/home；`aos decl --claims` 印什麼見支線 [cmd/](cmd/readme.md)。下面的 X 是被宣告的物件；「這一份」是寫 include 的那份宣告。

## include

`"include"` 是一個陣列。每一項是一個位址，或一個物件 `{"path": <位址>, "at": "<字>"}`。

```
{"decl": 1,
 "include": ["aos-spec/proc", {"path": "aos-spec/agent/timer", "at": "agent timer"}],
 "calls": {"req cwd": {"help": "print the folder the agent works in"}}}
```

- 字串就是只有 `"path"` 的物件。物件裡別的鍵不看。
- include 就是宣稱：X 說它做到 include 進來的每一份宣告與它的規範所說的（見「宣告只是一句話」）。
- 寫錯的一項，或 `"include"` 不是陣列：那一部分什麼都不宣告；其餘的、這一份自己的 `"calls"` 照算（見細項）。

## 位址

位址照這個順序看：

| 開頭是 | 意思 |
|---|---|
| `/` | 就是那個路徑 |
| `$AOS_HOME/` | 後面的部分，在裝好的 home 底下 |
| `aos-spec/` | 後面的部分是一個路徑，依序在 `AOS_IFACE_DEFS` 的每個夾底下找，再到 `$AOS_HOME/iface/` 底下找；先找到的算 |
| 別的 | 從寫這個 include 的檔所在的夾算起的路徑，像 C 的 `#include "…"` |

- 介面的名字就是它的位址（見 main.md 的「介面」）。規範樹裡的介面彼此用 `aos-spec/…` include，不用相對路徑。
- 新的意思放在新的位址。位址不一定帶版號；要帶，就在夾名後面寫成 `<名字>-x.y.z`，例如 `aos-spec/agent/timer-1.0.0`。宣告裡沒有欄位寫它。

## 位址指到哪

- 一個夾：夾裡的 `decl.json`。
- 一個一般檔：就是那個檔。
- 路徑經過一個一般檔：檔後面的字是那個檔的 JSON 裡的鍵，一個字往下一層，例如 `common/iface.json/a/b`。

指到的東西照任何一份宣告讀：`"decl"` 是 1，`"calls"` 是物件（見「一份宣告」）。它自己的 include 也照樣展開。

## 什麼會進來

include 進來那份的條，它自己的 include 已經展開。它的 `.` 那一條、`"from"`、`"version"`、`"spec"` 不進來：那些講的是那一份，不是 X。

### at

`at` 把 include 進來的那份掛在一些字底下：進來的每個 `exec`、`req` 鍵，在第一個字後面插進這些字。例：`req help` 掛在 `agent timer`，進來是 `req agent timer help`。

- 一層層的 `at` 接起來，外層在前：B 掛在 `agent`，B 又把 C 掛在 `mail`，C 的鍵就進到 `agent mail` 底下。
- 另外六個操作的鍵，只有一路都沒帶 `at` 的 include 才進得來：掛在字底下，講的就是 X 以外的另一個地方了。

## 同一個鍵出現兩次

- 在一份宣告裡，先照 `"include"` 的順序合 include 進來的條。一樣的只算一次。不一樣的，那個鍵什麼都不給，說一行；這一份自己的 `"calls"` 有這個鍵時不說。
- 再把這一份自己的那一條疊在 include 進來的那條上，只看那一條最上層的欄位：自己有的欄位贏，一個欄位整個換掉。
- `.decl` 夾裡的幾個檔，各自展開之後：一樣的條只算一次；不一樣的，那個鍵算沒宣告，說一行。
- 一樣，是指當成 JSON 值一樣。
- 這樣沒宣告的每個鍵，`aos decl --check` 列成 clash。

## 找不到

指不到、或指到了卻讀不成一份宣告的 include，叫做沒解開：它什麼都不宣告，讀的人用一行英文說寫它的是哪個檔、為什麼。找它不跑任何東西。這一份其餘的照算；`aos decl --claims` 照樣列它，`aos decl --check` 把它列成 unresolved。

## 繞圈

在 include 的這一串上、已經正在展開的那份宣告，再碰到時，在那裡什麼都不宣告，說一行。`aos decl --check` 把它列成 unresolved。同一份宣告從兩條路各到一次不是繞圈：兩邊都進來，一樣的條只算一次。

## 細項

### include

- `"path"` 要是不空的字串。`"at"` 的字照鍵的寫法：字與字之間一個空白，頭尾沒有，沒有控制字元；`"at"` 是空字串算寫錯。
- 寫錯的一項、或 `"include"` 不是陣列，讀的人在 stderr 用一行英文說是哪個檔、為什麼。寫錯的一項不算宣稱：`aos decl --claims` 不列它。

### 位址

- `aos-spec/<路徑>` 照原樣接在每個夾後面。路徑先指到一個檔、或一個有 `decl.json` 的夾的那個夾算。那裡的東西不是一份宣告時，這個 include 就是沒解開，不往下一個夾找。
- 沒解開的：`AOS_IFACE_DEFS` 與 `AOS_HOME` 都沒設，或 `AOS_IFACE_DEFS` 有一項不是絕對路徑時的 `aos-spec/` 位址；`AOS_HOME` 沒設時的 `$AOS_HOME/` 位址。
- 相對位址從寫它的檔所在的夾算起，經由別的 include 讀到的檔也一樣。

### 同一個鍵出現兩次

- 當成 JSON 值一樣：`true` 與 `1` 不一樣，`1` 與 `1.0` 一樣，物件裡鍵的順序不算。
- 自己寫錯的那一條不算（見 [decl-fields.md](decl-fields.md) 的「一個呼叫的欄位」）：include 進來的那條照算；include 之間不一樣時，那個鍵什麼都不給。

### 找不到

沒解開的：路徑不在、夾裡沒有 `decl.json`、檔讀不成 JSON、往下找的鍵沒有或不是物件、`"decl"` 不是 1、`"calls"` 不是物件。那一行說寫它的檔、寫的位址原樣、為什麼。

### 繞圈

同一份宣告，是同一個檔（連結跟到底）、檔裡同一串鍵。include 自己就是繞圈。
