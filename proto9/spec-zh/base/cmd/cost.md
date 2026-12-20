這份是 base 規範的「aos 指令」支線中「說一次呼叫要花多少」的部分：用 `aos cost X [words…]` 查 X 的 `.cost`，不用叫 X；細項在最後。

# base：說一次呼叫要花多少的 aos 指令

← [cmd](readme.md)

`.cost`、「成本表」、「哪一條來答」、「答的那幾行」、「.cost 是程式時」、「宣稱的成本只是一句話」：見 [cost.md](../cost.md)。「自己印的字與返回碼」：見 [main.md](main.md)。下面的 X 是被問的物件。

## aos cost

`aos cost X [words…]` 印出 X 對一次呼叫宣稱的成本。要在呼叫前查 `aos exec X …` 或 `aos req X …`，就把 `cost` 放最前面，再把 `exec` 或 `req` 移到 X 後面。

```
$ aos cost X exec
exec	{"mem": 500000000, "sec": null}

$ aos cost X req a say hello
req a say	{"calls": [1, 50], "out": [1, 32000]}

$ aos cost X req a ls
req	{"sec": [0, 1]}
```

- 照 `.cost` 找到 X 的 `.cost`，從它來答。這是 X 的宣稱，不是 `aos` 自己知道的。
- 是表的話，照「哪一條來答」選一條，再照「答的那幾行」印出來。
- 是程式的話，照「.cost 是程式時」帶著這些字去跑它。它的 stdout 和 stderr 原樣傳出去。
- 沒給字的話，印整張表，或讓程式自己決定印什麼。
- 字不只限於 `exec` 和 `req`；X 有涵蓋的字都能查。
- 一定要給 X；沒給就是用法錯誤。

### aos cost 什麼都不叫

- 不送請求，也不跑 X。只有 X 的 `.cost` 程式可以跑。
- 不起、不叫醒任何東西。停著的物件也一樣照查。
- 不檢查 X 收不收請求、能不能跑、收不收這些字。
- 給 `.cost` 程式空的 stdin。不能一直等：放棄並在 stderr 說明。逾時多久由實作決定。
- 表沒變的話，重複查會印一樣的答案。

### aos cost 的返回碼

| 返回碼 | 什麼時候 |
|---|---|
| 0 | 印出了答案 |
| 1 | X 在，但對這些字什麼都沒宣稱。stdout 是空的；stderr 印一句話 |
| 2 | 叫錯了：叫的時候沒給 X，或 X 不存在 |
| 其他 | `.cost` 程式的返回碼 |

X 什麼都沒宣稱的情況：沒有 `.cost`、沒有一條對得上、表壞了（見「成本表」的細項）、X 是檔，或 `aos` 等到放棄。

## 細項

### aos cost

- `aos cost .` 查目前的夾。`aos cost X .` 只查 `.` 那一條。
- X 是路徑，跟 `aos exec` 一樣。不要把後面的字接成路徑，也不要去找 `X/<word>/.cost`。

### aos cost 的返回碼

- 印一行 `aos: ` 開頭的話，點出 X 和這些字，並說明沒有宣稱它們的成本。
- 表和回 1 的程式用同一句話。
