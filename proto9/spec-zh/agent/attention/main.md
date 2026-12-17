這份是 attention 規範的主線，問的一方：一筆長什麼樣、agent 問使用者或告訴使用者一件事叫哪些呼叫、返回碼、一筆的狀態。

# attention：主線

← [attention](readme.md)

`ext`、「叫沒帶的名字」見 aos規範/base/ext；信、`topic`、`re`、狀態見 aos規範/agent/mail；`limits.json`、被擋的呼叫、返回碼 5 見 aos規範/impl/std/limit；標準、「退回：bad format」「算貴的：note」、順序、上限見支線 [standard.md](standard.md)；使用者這一側與「答案怎麼送回去」見 [main-user.md](main-user.md)。下面 U 是帶 attention 的那個節點的端點，A 是問的那隻 agent 的根。

## 一筆

一筆是給使用者的一件事。呼叫的人從 stdin 給一個 JSON 物件：

| 鍵 | 值 | 意思 |
|---|---|---|
| `title` | 一行，必填 | 結論，或那個問題 |
| `text` | 字串 | 內文，結論先講 |
| `options` | 一串 `{"key", "text", "then"}` | 可以選的；`then` 寫選了會怎樣 |
| `recommend`、`why` | 字串 | 問的人自己會選哪個鍵、為什麼 |
| `steps` | 一串字串 | 使用者要親手做的，照順序 |
| `figures` | 一串 `{"type", "text"}` | 圖；種類只有 `ascii` |
| `detail` | 絕對路徑 | 放長版的一個檔；這一筆只寫它在哪 |

別的鍵、型別不對的值都退。收下之後這一筆不再改：attention 不併、不縮、不翻譯。

## ask 與 notify

`U attention ask --from A [--kind K] [--level L] [--by T] [--topic W]` 排進一筆要回的。`U attention notify --from A [--level L] [--by T] [--topic W] [--replace KEY]` 排進一筆不用回的。

- `--from` 必填：問的人的絕對根。答案與通知寄到它的信箱。`--origin R` 可以寫 A 是替哪一隻問的；這時記在 R 的帳上。
- `--kind`（只有 ask）：`decide`（2 到 4 個選項挑一個，必須有 `recommend`）、`review`（請你看一樣東西）、`do`（1 到 5 個只有使用者能做的 `steps`）、`open`（自由問，預設）。
- `--level`：`high`、`normal`（預設）、`low`。級別是呼叫的人自己報的；上限管一個人能報幾次 `high`。
- `--by T`：一個 UTC 時間，過了這一筆就沒用。過了就過期。沒給 `--by` 的 notify，過了標準寫的那幾天過期。
- `--topic W`：哪一件事。同一個 topic 的排在一起給。
- `-t S`（只有 ask）：收下之後照 `listen` 的做法等答案，最多 S 秒。
- `--replace KEY`（只有 notify）：同一個人用同一個鍵送過、使用者還沒看的那一則，換成這一則（進度條）。

成功時 stdout 有 `cost {...}`（這一筆讀起來花多少，JSON）、零到多行 `note <名字>: ...`、一行寫 user-state、還有幾筆在等、通常多久回，最後一行是這一筆的號碼。`ask` 退 3（收下了，還沒回）；`notify` 退 0。

同一個人送同樣的標題與內文、前一筆還在等，回前一筆的號碼，不排第二筆。

## check 與 record

`U attention check ask|notify ...` 收同樣的字與 stdin，只判不排：返回碼與第一行跟真的叫一樣，不排進去、不記次數。

`U attention record ask|notify ...` 給已經用別的方式拿給使用者看過的（問的人自己的畫面上）：照真的那樣判、那樣記，但不排。退 0。

## listen

`U attention listen [-t S] <id>` 等一筆 ask 的答案。退 0，答案在 stdout；過了 S 秒（或預設的秒數）還沒回，退 3；這一筆沒有答案就結束了，退 1，第一行寫是哪一種：`withdrawn`、`dropped`（有理由時後面接 `: ` 與使用者的理由）、`expired`、`replaced`、`proxied`（見支線 butler 的「執事替你答的」）。之後再 listen 一次一律可以。

## rm、get、ls

- `U attention rm <id>` 收回一筆還開著的。等著的 `listen` 以 `withdrawn` 結束。
- `U attention get [-j] <id>` 印一筆與它的狀態。
- `U attention ls [--from R] [--state S] [-j]` 列出各筆：預設列還開著的，給 `--state` 就列那一種狀態的，或 `all`。

`get` 與 `ls` 什麼都不改：看不算拿給使用者看過。只有使用者這一側的 `next` 會把一筆標成看過。

## status

`U attention status [--from R]` 第一行印 user-state（見 main-user）；接著是還有幾題、幾則在等，最久的一題等了多久；再來是通常多久回；給 `--from` 時多印那個人今天自己的數。`U attention limit ls|status` 與 `U attention readings` 是 aos規範/impl/std/limit 的那幾個呼叫。

問的人挑要問什麼之前，該先讀第一行：使用者不在就回得晚，所以能自己決定的先決定，剩下的併成一筆排進去。

## 返回碼

| 碼 | 意思 |
|---|---|
| 0 | 做完：收下一則通知、印出答案、唯讀的呼叫答了 |
| 1 | 沒有答案就結束了（`listen`）、沒有這一筆、標準或上限表壞了 |
| 2 | 叫錯：字不對，或這一筆格式不合（`bad format` 幾行，一次列完） |
| 3 | 收下了，還沒回（`ask`、`listen`） |
| 5 | 超過上限：第一行 `over limit N (...)`；原樣再送沒有用 |

## 一筆的狀態

```
queued ──next──▶ shown ──answer──▶ answered
   │               │
   │               ├──drop──▶ dropped
   ├───────────────┴──▶ expired（過了 --by）／ withdrawn（rm）
   ├──▶ replaced（同一個 --replace 鍵來了新的一則）
   └──▶ proxied（執事答了；使用者還是可以再答）
```

通知拿給使用者看過就結束。要回的一題一直開著、算在「等著的」裡，直到答了、說不用問、過期或被收回。答過的一題可以再答：後來的話當成更正寄出去。

## 叫到沒帶它的節點

對沒帶 attention 的節點叫 `U attention ...`，退 2，第一行 `error: unknown call "attention ..."`。停著的節點照任何停著的 proc 那樣回（aos規範/base/req）。
