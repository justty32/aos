這份是擴充通用規範的支線「aspect」：跑起來的本體底下哪些子夾是面向夾、從登記到拿掉的協議、雙方各答應什麼、兩種寫法是同一個呼叫，與 `aos` 給的提示；細項在檔尾。

# ext：aspect

← [ext](readme.md)

領域、「物件具備領域」、exec 的 metatable、`AOS_OBJ` 見 aos規範/base；請求、根基見 aos規範/base/req；`aos exec`、`aos req`、`aos call`、`aos help`、`aos decl` 見 aos規範/base 的支線 cmd；帶、本體裡的清單、`add`、`rm` 見主線。下面的 X 是跑起來的本體（根基），N 是它某一級的 `"ext"` 清單裡的一個名字，S 是它的原始碼夾。

## 面向夾是什麼

X 這一級的清單（`X/meta.json`）列了 N，而且 `X/N` 是夾，`X/N` 就是 X 的 N 面向夾。往下一級也一樣：`X/<領域>/meta.json` 列了 M，而且 `X/<領域>/M` 是夾，它就是那一級的 M 面向夾。一級看一級自己的清單，跟 `ext` 一樣。

- 面向夾是 X 的一部分，不是 X 底下的另一個物件：它沒有自己的根基（見主線「帶上不是底下多一隻」）。
- 清單沒列的子夾不是面向夾：只是放東西的夾（`X/a/steps`）、動作字 `ext` 的夾（`X/ext/`）、X 底下的 proc（`X/kernel/procs/<proc id>`）。面向夾底下再往下，每一級照它自己的清單看。
- 清單列了、卻沒有同名子夾的：沒有面向夾，只能用字叫。
- 只認同名：名字跟放東西的夾名不一樣的（清單列 `a-b`，東西放在 `X/a/b/`），沒有面向夾。
- 清單只決定哪個叫面向夾。N 實際做不做得到，照舊照 aos規範/base 的「物件具備領域」，以實際為準。

## 協議什麼時候成立

N 登記進本體裡的清單那一刻起，X 與 N 之間就有一份協議：

- 從原始碼第一次起來：S 的清單收進本體的那一刻；N 記在 `"ext-original"`。
- `ext add N`：帶上成功、登記的那一刻；N 記在 `"ext-added"`。

兩種得到的是同一份協議。清單還列著 N，停了再起協議就還在；`ext rm N` 從清單銷掉 N 時止。原始碼夾 S 不在協議裡：S 的清單只是寫起來時要帶哪些。

## 雙方各答應什麼

### X 答應的

- `X/N/` 是 N 的：N 的東西放這裡，附的程式也放這裡。
- 字以 N 開頭的請求交給 N。
- 帶著 N 開頭的字跑 X，就是帶著 N 後面的字跑 `X/N`。X 自己沒有 exec 的 metatable 時，由叫的人這邊的 `aos exec` 轉（見 aos規範/base 的「要在叫的人這邊做的字」）；X 自己有時，X 的程式要做到一樣。

### 面向答應的

- 被直接跑（`aos exec X/N …`）時，N 當自己是 X 的 N 面向。X 就是面向夾的上一層，從 `AOS_OBJ` 找；N 不把別的東西當 X。
- 不用在叫的人這邊做的字，原樣轉成對 X 的請求。
- 做事之前先經過 X。X 不認（N 已經拿掉、X 沒在跑），N 就不做。

每個領域自己的那一半，寫在它的 `as-<名>`（見支線 [as.md](as.md)）。

## 兩種寫法是同一個呼叫

```
aos exec X N <字>      正規的寫法：跑 X，第一個字指面向
aos exec X/N <字>      面向夾的路徑
```

協議成立時，這兩行是同一個呼叫。X 自己沒有 exec 的 metatable 時，兩行跑同一支程式（`X/N` 的 exec 的 metatable）、同樣的 argv（N 後面的字）、同樣的 `AOS_OBJ`（`X/N`）；env、cwd、終端機都是叫的人的。X 自己有時，由 X 的程式做到一樣（見「X 答應的」）。規範、help、例子都寫第一行。

### 從 X/N/.exec、X/N/.sock 進去的

從面向夾的這兩個檔進去的，都是「對 X 帶著 N 開頭的同一個呼叫，少掉 N」：

- `X/N/.exec`（附的程式）：`aos exec X/N <字>` 就是 `aos exec X N <字>`。
- `X/N/.sock`：`aos req X/N <字>` 就是 `aos req X N <字>`。它不是另一個根基，是 X 多一個收請求的地方。

一個面向開哪幾個，寫在它自己的 `as-<名>`。兩個都只在協議成立時算數。`ext rm N` 之後，`X/N/.sock` 拿掉；`X/N/.exec` 照那個 `as-<名>` 寫的可以留著，跑它會被 X 拒絕（見「面向答應的」）。

### 再往下一級

字的寫法只看 X 後面的第一個字（見 aos規範/base「要在叫的人這邊做的字」的細項）。`aos exec X/N M <字>` 與 `aos exec X/N/M <字>` 是往下一級的同一個呼叫。從 X 起算要到第二級，用路徑的寫法，或經 N 附的程式。

### 從別的路徑叫

N 的程式拿「叫它的那條路徑」的上一層當 X。面向夾是連結，或從別處經連結叫到它時，找到的那一層不是 X。只有 X 底下那條路徑才算跑 X 的面向。

## 照檔案跑到、清單沒列的

`aos exec X <字>` 照檔案找要跑什麼，不讀清單。清單沒列的夾 `X/<字>`（工具箱、`ext rm` 之後留下的）照樣跑得到，但它跟 X 沒有協議。

## 面向夾的提示

呼叫指到一個面向夾 P、P 又接不了時（`aos decl`：P 沒有宣告時），`aos` 說一句在 X 上該怎麼打：在現在印的那一行之後，stderr 多一行英文（見細項）。

- 返回碼與現在印的每一行都不變。
- 清單只拿來說這一句，不拿來決定跑什麼、送去哪。
- 讀不到清單時不多說。

## 細項

### 面向夾是什麼

先把 P 補成絕對路徑，不解連結。P 的上一層有 `meta.json`、讀得成 JSON 物件、裡面有 `"ext-original"` 這個鍵、它的 `"ext"` 是一串名字而且有 P 的名字，P 就是面向夾。其他（沒有這個檔、不是 JSON、沒有 `"ext-original"`、沒列）都不是。`"ext-original"` 只有本體裡的清單才有；原始碼夾的清單沒有，所以原始碼夾底下的都不是面向夾。這裡不讀 `.aosm`。

### 面向夾的提示

`<P>` 是照打的路徑，`<N>` 是它的名字。`<X>`：照打的路徑最後一段就是 N 時，是去掉那一段（`X/a` 與 `X/a/` 得 `X`；`./a` 與 `a` 得 `.`）；不是時，是上一層的絕對路徑。`<words…>` 是 P 後面照打的字，照殼的引號規矩寫；沒有字就什麼都不寫，尾巴也不留空白。

| 什麼時候 | 多的那一行 |
|---|---|
| `aos req P …`；P 沒有收請求的地方（127） | `aos: <P> is the <N> aspect of <X> and takes no requests itself: aos req <X> <N> <words…>` |
| `aos exec P …`；P 沒有東西可跑（126） | `aos: <P> is the <N> aspect of <X> and has no program attached: aos req <X> <N> <words…>` |
| `aos call P …`；兩樣都沒有（126） | `aos: <P> is the <N> aspect of <X>: aos call <X> <N> <words…>` |
| `aos help P …`，不管誰答的；最後一行 | `aos: <P> is the <N> aspect of <X>; all its words: aos help <X> <N> <words…>` |
| `aos decl P …`；P 沒有 `.decl`（1） | `aos: <P> is the <N> aspect of <X>; its calls are declared there: aos decl <X> <N> <words…>` |

`aos which` 照現在印的，不加提示。
