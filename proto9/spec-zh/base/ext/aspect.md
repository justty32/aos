這份是 ext 規範的「aspect」支線：執行中的本體底下哪些子夾是面向夾、從登記到移除的協議、雙方各答應什麼、兩種寫法是同一個呼叫，還有 `aos` 給的提示；細項在最後。

# ext：aspect

← [ext](readme.md)

領域、「物件具備領域」、exec metatable、`AOS_OBJ`：見 aos規範/base。請求、根基：見 aos規範/base/req。`aos exec`、`aos req`、`aos call`、`aos help`：見 aos規範/base 的 cmd 支線。帶上、本體裡的清單、`add`、`rm`：見主線。下面 X 是跑著的本體（根基），N 是它某一級 `"ext"` 清單裡的名字，S 是它的原始碼夾。

## 面向夾是什麼

X 這一級的清單（`X/meta.json`）列了 N，而且 `X/N` 是夾，`X/N` 就是 X 的 N 面向夾。往下一級一樣：`X/<domain>/meta.json` 列了 M，而且 `X/<domain>/M` 是夾，那個夾就是這一級的 M 面向夾。每一級各看自己的清單，跟 `ext` 一樣。

- 面向夾是 X 的一部分，不是底下另一個物件：它沒有自己的根基（見 main 的「帶上不是底下多一隻」）。
- 清單沒列的子夾不是面向夾：只是用來放東西的夾（`X/a/steps`）、動作字 `ext` 的夾（`X/ext/`）、X 底下的 proc（`X/kernel/procs/<proc id>`）。面向夾底下，每一級again各看自己的清單。
- 清單有列名字、但沒有同名的夾，就沒有面向夾；只能用字去到。
- 只有同名才算：東西放在別的名字的夾裡（清單列 `a-b`，東西在 `X/a/b/`），就沒有面向夾。
- 清單只決定什麼叫面向夾。N 是不是真的能用，還是看 aos規範/base 的「物件具備領域」：實際有什麼就算什麼。

## 協議什麼時候成立

從 N 登記進本體的清單那一刻起，X 和 N 就有協議：

- 第一次從原始碼起：S 的清單被收進本體時，N 記在 `"ext-original"`。
- `ext add N`：加成功、N 登記時，N 記在 `"ext-added"`。

兩種給的是同一個協議。停了再起，只要清單還列著 N，協議就還在；`ext rm N` 把 N 從清單劃掉時結束。原始碼夾 S 不算在內：S 的清單只說起的時候要帶什麼。

## 雙方各答應什麼

### X 答應的

- `X/N/` 是 N 的：N 在那裡放自己的東西、掛自己的程式。
- 字從 N 開頭的請求，送給 N。
- 用 N 開頭的字跑 X，就是用 N 後面的字跑 `X/N`。X 自己沒有 exec metatable 時，由叫的人的 `aos exec` 轉過去（見 aos規範/base 的「要在叫的人這邊做的字」）。X 有的話，X 的程式要做一樣的事。

### 面向答應的

- 直接跑（`aos exec X/N …`）時，N 把自己當成 X 的 N 面向。X 是面向夾上面那一夾，從 `AOS_OBJ` 取；N 不把別的東西當 X。
- 不用在叫的人這邊做事的字，原樣當請求送給 X。
- 做任何事之前，N 先過 X。X 拒絕（N 已移除、X 沒在跑）時，N 就不做。

每個領域自己的那一邊，寫在各自的 `as-<name>`（見支線 [as.md](as.md)）。

## 兩種寫法是同一個呼叫

```
aos exec X N <words>      the canonical spelling: run X, the first word names the aspect
aos exec X/N <words>      the path of the aspect folder
```

協議成立時，兩種是同一個呼叫。X 自己沒有 exec metatable 時，兩種跑同一支程式（`X/N` 的 exec metatable）、同樣的 argv（N 後面的字）、同樣的 `AOS_OBJ`（`X/N`）；env、cwd、終端機是叫的人的。X 有的話，由 X 的程式做到一樣（見「X 答應的」）。規範、help、範例都寫第一種。

### 從 X/N/.exec、X/N/.sock 進去的

從面向夾的任一個檔進去，都是對 X 叫一個以 N 開頭、但不帶 N 的同一個呼叫：

- `X/N/.exec`（它掛的程式）：`aos exec X/N <words>` 就是 `aos exec X N <words>`。
- `X/N/.sock`：`aos req X/N <words>` 就是 `aos req X N <words>`。它不是另一個根基，只是 X 收請求的又一個地方。

面向開這兩個的哪一個，寫在它自己的 `as-<name>`。兩個都只在協議成立時才算。`ext rm N` 之後，`X/N/.sock` 會被拿掉；`X/N/.exec` 可能留著，照那份 `as-<name>` 說的，跑它會被 X 拒絕（見「面向答應的」）。

### 再往下一級

字的寫法只看 X 後面第一個字（見 aos規範/base 的「要在叫的人這邊做的字」的細項）。`aos exec X/N M <words>` 和 `aos exec X/N/M <words>` 是往下一級的同一個呼叫。從 X 要到第二級，用路徑寫法，或透過 N 掛的程式。

### 從別的路徑叫

N 的程式把它被叫的路徑上面那一夾當成 X。面向夾是連結，或是從別處經連結叫的時候，找到的夾不是 X。只有 X 底下的路徑才算跑 X 的面向。

## 照檔案跑到、清單沒列的

`aos exec X <word>` 用檔案找要跑什麼，不看清單。清單沒列的 `X/<word>` 夾（一盒工具、`ext rm` 之後留下的）照樣會跑，但它跟 X 沒有協議。

## 面向夾的提示

叫的時候指到一個接不了的面向夾 P，`aos` 會說在 X 上怎麼寫：在它現在印的那行後面，多一行英文印到 stderr（見細項）。

- 返回碼和現在印的每一行都不變。
- 清單只用來說這句話，不用來選要跑什麼或送去哪。
- 清單讀不出來時，什麼都不多說。

## 細項

### 面向夾是什麼

把 P 變成絕對路徑，不跟著連結走。P 上面那一夾有 `meta.json`、讀得成 JSON 物件、有 `"ext-original"` 這個鍵、而且它的 `"ext"` 是列了 P 的名字的清單，P 就是面向夾。否則（沒有檔、不是 JSON、沒有 `"ext-original"`、沒列）P 不是。只有本體裡的清單有 `"ext-original"`；原始碼夾的清單沒有，所以原始碼夾底下沒有面向夾。這件事不讀 `.aosm`。

### 面向夾的提示

`<P>` 是打的路徑，`<N>` 是它的名字。`<X>` 是打的路徑去掉最後一段（那段是 N 時；`X/a` 和 `X/a/` 得 `X`；`./a` 和 `a` 得 `.`），否則是上面那一夾的絕對路徑。`<words…>` 是 P 後面的字，為 shell 加上引號；沒有字就什麼都不放，也不留尾空格。

| 什麼時候 | 多的那一行 |
|---|---|
| `aos req P …`；P 沒有收請求的地方 (127) | `aos: <P> is the <N> aspect of <X> and takes no requests itself: aos req <X> <N> <words…>` |
| `aos exec P …`；P 沒有東西可跑 (126) | `aos: <P> is the <N> aspect of <X> and has no program attached: aos req <X> <N> <words…>` |
| `aos call P …`；P 兩種都沒有 (126) | `aos: <P> is the <N> aspect of <X>: aos call <X> <N> <words…>` |
| `aos help P …`，不管誰回答；最後一行 | `aos: <P> is the <N> aspect of <X>; all its words: aos help <X> <N> <words…>` |

`aos which` 印現在印的，不加提示。
