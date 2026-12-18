這份是 llm kernel 的細項：主線幾條的邊角；每一節的標題就是主線那一條的標題。

# kernel：細項

← [kernel](readme.md)

L 是 llm kernel 的根基。

## L 是一隻 proc

L 跟任何物件一樣有本體裡的清單（見 aos規範/base/ext 的「本體裡的清單」），就像 aos規範/proc/kernel 裡 kernel 有它自己的清單。

- L 這一級帶的就是 `llm`：`L/llm/.sock` 開好之後在 `L/meta.json` 登記。第一次起來 `"ext"`、`"ext-original"` 都是 `["llm"]`。
- 所以 `L/llm` 是 L 的 llm 面向夾（見 aos規範/base/ext 的「面向夾是什麼」）。
- `L ext ls` 印 `llm`，`ext add llm` 說已經帶著：返回碼 0。`ext add` 別的帶不上，`ext rm llm` 拿不掉：返回碼 1，什麼都不動。
- 物件帶著 llm 時（見 [as-llm.md](as-llm.md)），那個物件自己的清單在它別的領域旁列 `llm`；llm kernel 不再寫一次。

## llm status

被 SIGKILL 之類收掉而留下的舊 `L/llm/status` 不管：`L/state` 不在，就別信 `L/llm/status`。

## 模型名單

- 名單放在檔裡時，裡面寫的相對路徑照那個檔所在的夾算；那個檔是連結時，照它指到的檔所在的夾算。
- 名字背後接另一個 llm 時，那支程式與帶的參數照 aos規範/base/req 的「之後要跑的程式」寫；寫在名單檔裡的照那裡的「寫在檔裡的」，會換的字不接那個夾。
- 登記的東西不合本規範的（例如金鑰檔的權限、preset 的名字），那一項不登記，L 的 log 記一行；L 照樣起來。

## llm models

- 收或回的種類有好幾個時，用 `,` 接起來。
- `-j` 的 `"media"`、`"media_out"` 沒有種類時是空陣列，鍵照樣在。例：

```
{"name": "smart-and-can-see-image", "media": ["image"], "media_out": [], "about": "strong, takes pictures"}
```

## llm call 問一次模型

叫的人那邊的 llm 要登記成一支程式時，登記這支發請求的程式：

```
$AOS_HOME/bin/aos req /abs/L llm call <preset> [--from <自己的名字>]
```

不用 preset 就是：

```
$AOS_HOME/bin/aos req /abs/L llm call --model <名字> [旗標...]
```

L 的根基可以寫成會換的字 `$AOS_LLM_KERNEL`（見 aos規範/base/req 的「帶 $ 的字」），同一行就能用在不同的樹：

```
$AOS_HOME/bin/aos req $AOS_LLM_KERNEL llm call --model <名字>
```

- `AOS_LLM_KERNEL`：要用的那隻 llm kernel 的根基，絕對路徑。放在跑這一行的那一方的 env。
- 那一方是 proc 時，起它的時候給：`exec --env AOS_LLM_KERNEL=<根基>`（見 aos規範/proc/kernel 的「exec --env」）。給在上面那個 kernel 的 env 的，它底下起的都帶。
- env 裡沒有、是空的，或值不是絕對路徑：這一行叫不起來（見 aos規範/base/req 的「叫不起來與跑了失敗」）。跑這一行的那一方在換這個字時查，不等發請求的程式去連。

## llm call 的旗標

那個模型收不收某個旗標，照 preset 與後面的旗標合起來之後看。

## llm call 的 --from

- 名字不含空白與 TAB，最多 256 字。可以是一個詞，也可以是叫的人的根基。
- 登記成程式時沒有人替叫的人補 `--from`：要帶就寫在登記的那行。

## llm call 帶的圖

- L 關在 namespace 裡（見 aos規範/proc/ns）時，叫的人放圖的夾要讓 L 讀得到，否則算讀不到那個檔。後面寫的圖，叫的人關在 namespace 裡時也一樣要讀得到。
- 登記的「回不回圖」只給 `llm models` 列：後面回了圖，L 照 aos規範/llm 的「回的方向不准偷偷丟掉」一律原樣轉回，不拿登記的來擋。
- 只登記回圖、沒登記收圖的模型，history 裡 assistant 那則帶了圖也照「沒登記收圖」不送。

## llm call 的返回碼

1 的原因：後面失敗（回了 2、3 以外、實作也不留的非 0）、上游說太快了、L 正在停。

2 的原因：

- argv 不認得。
- preset 或模型不在名單裡。
- preset 與 `--model` 都沒給。
- 旗標不認得，或那個模型不收。
- history 帶圖，而那個模型沒登記收圖。
- stdin 不是 JSON 物件。
- 後面回 2：它說叫法不對，例如它不認得帶給它的旗標。

## 非 0 時的 stdout

L 自己的原因，例如：

```
llm kernel /home/u/aos/run/root/kernel/procs/2: unknown preset "x"; presets: fast, strong
```
