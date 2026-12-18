這份是 llm kernel 的主線：定位（llm kernel 是什麼、L 是一隻 proc、在哪收請求、llm status、log）、模型名單（名字、`llm models`）與 preset、llm call、排隊與停、返回碼。

# kernel：主線

← [kernel](readme.md)

llm、叫的人、stdin、stdout 見 aos規範/llm；proc、state、log、`ctl stop` 見 aos規範/proc；請求、根基見 aos規範/base/req。下面的 L 是 llm kernel 的根基。

## 定位

### llm kernel 是什麼

llm kernel 是 llm 領域的 kernel。kernel 是管資源和排程的東西，llm kernel 管的是「問模型」：請求進到最後的端點之前，先在它這裡排程。

它管的不是 proc，所以沒有 aos規範/proc/kernel 的 `exec`、`kill`、`ls`、`procs`。

### L 是一隻 proc

llm kernel 是一隻 proc，背後接真正的端點（物件也能帶上它，見 [as-llm.md](as-llm.md)）。它的 `llm call` 就是一個 llm（aos規範/llm 說的那種，收請求的）。

- L 本身收請求（`.sock`）。
- `state`（`status`）、log、`ctl stop` 照 aos規範/proc。

### 在哪收請求

叫 llm kernel 是對 L 叫，字以 `llm` 開頭：`L llm <子指令>`（見 aos規範/base 的「字的順序」）。

llm kernel 自己的檔都放 `L/llm/` 底下（見 aos規範/base/req 的「根基的頂層建議包好」）。`L/llm` 收同樣的字、不帶開頭的 `llm`：它是 L 的 llm 面向夾（見 aos規範/base/ext 的「兩種寫法是同一個呼叫」）。規範與例子都寫 `L llm …`。

### llm status

`llm status`（＝`llm state`）是 llm kernel 自己的狀態，跟 aos規範/proc 的 `L/state` 各管各的。

- 第一行是 `idle`、`busy`、`stopping` 其中一個：有在送或排著的是 `busy`，都沒有是 `idle`，開始停之後是 `stopping`。後面怎麼寫不管。
- 可讀檔 `L/llm/status` 的內容跟它一樣。
- llm kernel 結束了（停完、被收掉）就拿掉 `L/llm/status`。

### llm kernel 的 log

照 aos規範/proc 的 log：L 自己記的行寫成 `<時間> llm: …`。不記對話內容。

## 模型名單與 preset

### 模型名單

L 只認登記過的模型。一個模型名字背後綁著：送去哪裡、金鑰、它收哪些旗標、收不收圖、回不回圖（各登記各的，沒寫＝不）。先登記才叫得到。

怎麼登記、名單怎麼改是實作。

### 模型名字

名字是 L 自己取的，照 aos規範/llm 的「argv：用哪個模型」。上游的真名只在 L 這邊，不印。

- 名字可以只講能力、不講是哪個模型，例如 `smart-good`。這樣換後面的模型時，叫的人那邊不用改。
- 名字背後接什麼是實作：可以是另一個 llm（根基與帶的參數），也可以 L 自己去問上游。

### llm models

`llm models`：列出有哪些模型可用，就是能拿來當 `--model` 的名字。一行一個：

```
名字 TAB 收的種類 TAB 回的種類 TAB 一句話
```

- 種類只有 `image`；沒有就寫 `-`。文字一律收、一律回，不列。
- `llm models -j`：一行一個 JSON，`{"name", "media": [收的種類], "media_out": [回的種類], "about"}`，可多帶別的鍵。
- 兩種都不印上游的真名。沒有預設模型。

可讀檔 `L/llm/models` 的內容跟它一樣。

### preset

preset 是在一個登記過的模型上再套參數，一組預先配好的東西（模型名字＋旗標）。怎麼設是實作。

preset 名字不以 `-` 開頭，不含空白與 TAB。

### llm presets

`llm presets`：一行一個：preset 名字 TAB 模型名字 TAB 帶的旗標（照 argv 寫，例如 `--temperature 0.2 --effort high`）。

可讀檔 `L/llm/presets` 的內容跟它一樣。

## llm call

### llm call 問一次模型

```
llm call [<preset>] [--model <名字>] [旗標...] [--from <名>]
```

問一次模型。stdin、stdout 照 aos規範/llm 的「stdin」「stdout」。

- stdin 與一則裡多的鍵，原樣交給後面，L 不看。
- 不做串流：一次呼叫一則回覆。

### llm call 用哪個模型

- 給了 preset：以它為底，後面的旗標蓋過 preset 裡的值。`--model` 也一樣，換掉 preset 的模型，preset 的其他旗標照帶。
- 沒給 preset 就一定要給 `--model`。兩個都沒給，叫法不對。沒有預設模型。

### llm call 的旗標

規範定下面這幾個，其他由實作自己加。

| 旗標 | 是什麼 |
|---|---|
| `--model <名字>` | 登記過的模型名字，就是 aos規範/llm 的「argv：用哪個模型」那個名字 |
| `--temperature <數>`、`--top-p <數>`、`--top-k <整數>` | 取樣 |
| `--max-tokens <整數>` | 這次最多吐出多少 token |
| `--effort <程度>` | 思考程度，例如 `low`、`medium`、`high`；那個模型收哪些照登記 |

L 不認得的旗標，或那個模型不收的旗標，算叫法不對，不偷偷丟掉。

### llm call 的 --from

`--from <名>`：呼叫的人自己報的名字，不驗，誰都可以報別人的。可以不寫，沒寫就記成 `-`。只給排隊、記帳與看的人用。

### llm call 帶的圖

一則帶的 `"media"`（見 aos規範/llm 的支線「給圖」）原樣交給後面，路徑不改：L 與後面那支都要讀得到那個檔。

- 那個模型沒登記收圖，stdin 的 history 裡卻有帶 `"media"` 的一則：不送，算叫法不對，不偷偷丟掉。
- L 自己去問上游的模型時，由 L 照 aos規範/llm 的「不准偷偷丟掉圖」把圖轉過去。
- 後面的回覆帶的 `"media"`（見 aos規範/llm 的支線「生圖」）原樣轉回，路徑不改：叫的人要讀得到那個檔。L 不抄、不清。

## 排隊與停

### 排隊

同時往後面送的有上限，上限只管同時幾個在送。超過的排隊，先來先送，除非被挪過（見支線 [queue.md](queue.md)）。

- 幾個是實作，可設定；要不要再加別種上限也是實作。
- 排著的不設逾時。
- 呼叫的人整個斷線（不是只關了寫的那一半），就從隊伍拿掉；已經送出去的，L 把後面那邊也斷掉。

### llm queue

`llm queue`：第一行說幾個在送、幾個排著，之後一行一個，先列在送的、再照順序列排著的。每一行長什麼樣見支線 [queue.md](queue.md) 的「llm queue 的每一行」。不印對話內容。

### llm kernel 停時

`ctl stop` 時：排著的、停的途中新來的，馬上回 `stopping`、返回碼 1；在送的等它回完再停。

- 停的途中 L 照樣收呼叫：`llm call` 回 `stopping`，其他照答。
- 被 kernel kill（見 aos規範/proc/kernel 的「kill 先讓它自己停」，最多 5 秒）而在送的等不到時：斷掉後面那邊，一樣回 `stopping`、返回碼 1，送完收尾。

## 返回碼

### llm call 的返回碼

| 返回碼 | 意思 |
|---|---|
| 0 | 回了 |
| 1 | 沒問成，晚點再試可能會好 |
| 2 | 叫法不對，改了才會好 |
| 3 | 後面回的 3，原樣轉回 |

L 自己不用 3。後面回 3 時原樣轉回（3 的意思見 aos規範/llm 的「返回碼」）。後面回 2（它說叫法不對）也原樣轉回 2。回其他非 0 時轉成 1，除非實作讓某些碼原樣轉回（例如被上限擋下的 5；實作怎麼判斷是它自己的事）。

### 非 0 時的 stdout

非 0 時 stdout 用英文說明。

- L 自己的原因，第一行寫成 `llm kernel <L 的根基>: …`。
- 後面失敗的：寫出是哪個模型名字、它回的返回碼，再接它印的前 20 行。
- 後面回 3 時，stdout 也原樣轉回，不加 L 自己的那一行。

### L 不自己重試

上游說太快了也直接回 1，不放回隊伍再送。要不要再問，由呼叫的人決定。
