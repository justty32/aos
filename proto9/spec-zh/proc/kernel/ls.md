這份是 kernel 規範的支線「ls 分頁與 -j」：`ls` 一次只印一頁，與一行一個 JSON 物件的 `-j`；細項在檔尾。

# kernel：ls 分頁與 -j

← [kernel](readme.md)

`ls`、`ls -l` 本身與 proc id 見主線；`--cwd`、`--env` 見支線 [exec.md](exec.md)，`--log` 見支線 [log.md](log.md)。

## ls 分頁與 -j

```
ls [-l|-j] [-c <個數> [-p <頁>]]
```

- 照 proc id 排序，一頁 `<個數>` 個，印第 `<頁>` 頁。頁從 1 算，不給 `-p` 就是 1。
- 不給 `-c` 就是全部。
- `-j`：一行一隻 proc，一個 JSON 物件。

## 細項

### ls 分頁與 -j

分頁：

- 超過最後一頁：什麼都不印，返回碼 0。底下沒有 proc 時，第 1 頁也是空的。
- `<個數>`、`<頁>` 不是 1 以上的整數，或只給 `-p` 沒給 `-c`，或 `-l` 與 `-j` 一起給：返回碼非 0，stdout 用英文說明。
- 不印總數；要知道就 `ls | wc -l`。
- 兩次呼叫之間名單變了，頁會錯開。

`-j` 的鍵：

| 鍵 | 值 | 什麼時候有 |
|---|---|---|
| `"id"` | proc id | 一定有 |
| `"kind"` | `exec` 或 `add` | 一定有 |
| `"status"` | `running`、`stopped`、`sleeping`；add 進來的寫 `added` | 一定有 |
| `"target"` | target | 一定有 |
| `"cwd"` | `--cwd` 給的 | 有才出現 |
| `"log"` | `--log` 給的名字 | 有才出現 |
| `"env"` | `--env` 給的，只列名字，不列值 | 有才出現 |

- 實作可以再加自己的欄。
- `-l` 的欄位照主線「ls -l」「ls -l 裡 add 進來的」，不動。
- 要存下來，由叫的人自己導進檔（例如 `> procs.jsonl`）；kernel 不存。
