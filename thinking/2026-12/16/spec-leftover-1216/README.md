這份是 12-16 把叫法統一與舊規範退場兩件事在規範文字上留下的尾巴補完的紀錄：改了哪些檔、檢查結果、自己定的地方、還留著的。

# spec-leftover-1216：規範文字的尾巴

← [12-16](../README.md)

fable 做。只動 `proto9/spec-new` 與 `proto9/spec-zh`，兩棵樹同步；程式只動了規範自己的檢查器 `spec-new/spec/.exec` 三行（見第二輪）。沒 commit。尾巴的來源：[call-unify-1216/03](../call-unify-1216/03-裁定與已改.md) 的「留到後面」、[iface-retire-1216](../iface-retire-1216/README.md) 與它的 [02-搬移](../iface-retire-1216/02-搬移.md)。[proc-ns-1216](../proc-ns-1216/README.md) 的待辦都是要使用者定的設計題，這次沒有要補的文字。

依據：使用者 12-16 裁 `$AOS_HOME/iface/` 裝 spec-new 原樣、`aos-mount --view` 在整棵樹裡找名字（eca 是 agent/eca、kernel 是 proc/kernel）；舊夾整夾刪。

## 叫法統一的尾巴

| 檔 | 改了什麼 |
|---|---|
| proc/main.md | 「不認得的呼叫」：返回碼非 0 改成 2，stdout 說這一級收什麼或請人叫 `help`。新條「有 sock 的 proc 也收 help」。用到的詞加 `help`、「共通的返回碼」 |
| proc/kernel/main.md | 「在哪收請求」：叫法只有 `X kernel <子指令>`；`X/kernel/` 是擺法，`X/kernel/.sock` 照舊在、收不帶 `kernel` 的字，規範與例子不走它。「子指令不認得」改成 2。「procs」的 127 寫明是點名的例外 |
| llm/kernel/main.md、webchat/main.md | 「在哪收請求」「W 在哪收請求」：同樣改成字是叫法、`L/llm`、`W/webchat` 是擺法 |
| agent/timer/main.md、agent/mail/main/event.md | `X agent timer …`、`X agent mail …` 是叫法；`X/agent` 收同樣的字是擺法。timer proc 那一點的「上面兩個路徑」跟著改寫 |
| agent/eca/as-eca.md | `X/eca/.exec` 那一點：它是 `aos exec X eca …` 跑的那支，`open -a` 在叫的人這邊做，別的字原樣轉成請求 |
| base/ext/main.md | 「列出：ls」加一句：`ext` 自己收哪些字由 `ext help` 印 |
| agent/main/main.md | 「成敗看返回碼」加一句：0、1、2、3 照 base 的「共通的返回碼」 |
| agent/source.md | 「唯讀查預設」加一句：`S help`、`S agent help` |
| base/iface/main.md、base/iface/check/main.md、spec/structure-run.md | 各加一句：檢查器只拿到 `help` 一個字時印出怎麼叫、不做判斷 |

## 舊規範退場的尾巴

| 檔 | 改了什麼 |
|---|---|
| base/home/main.md | 「iface/」：裝的是英文正本整棵樹、原樣，節點介面的定義就是它那份規範的夾。「照名字找節點介面的定義」加一段：每一處整棵樹找 |
| base/home/main-detail.md | 「照名字找節點介面的定義」：有 readme.md 的同名夾才算，`<名>.md` 不算；同名的處理見第二輪；連結指到的夾不往下找。舊的 `README`、`map`、`other` 那一點拿掉 |
| proc/kernel/as-kernel.md | 「agent 見 `proto9/iface/agent`」改成 aos規範/agent |
| spec/writing.md | 「規範以外的東西」的例子換成 `proto9/install` |
| 頂層 readme.md | 講舊夾是凍結的舊份那一句拿掉；← 那行也拿掉（見第二輪） |

兩棵樹裡已經沒有 `proto9/iface` 這個字。

## 第二輪：使用者裁定後再改（12-16）

裁定：路徑入口留著、不算叫法（照寫的）；新條名「有 sock 的 proc 也收 help」、webchat 與 mail event 那兩處、`./help` 都准。同名夾改成「要寫完整路徑」。另外三件要寫進規範。

| 檔 | 改了什麼 |
|---|---|
| base/home/main.md、main-detail.md | 同一棵樹裡好幾個夾同名（`kernel`：`proc/kernel`、`llm/kernel`）：不看深淺、不看順序，找不成；找的程式返回碼非 0，用英文列出有哪幾個，叫的人改寫路徑 `proc/kernel`。只有帶 readme.md 的夾算，`<名>.md` 不算 |
| base/call.md | 「help」：`help` 印在 stdout；不認得的字由被叫的那一級在 stdout 說明（收請求的、被跑的程式都一樣）；`aos` 是叫的那一邊，自己的用法錯印 stderr，`help` 印 stdout |
| base/cmd/main.md、main-detail.md | 不認得的子指令在 stderr 印用法；用法在 `aos -h`、`aos help` 時印 stdout，用法錯時印 stderr。細項加兩點：用法錯是 `aos` 自己的；X 後面的字不認得是被叫那一級的事，`aos` 原樣交出來 |
| base/req/main-detail.md | 指標檔：收的那一方收到密碼當場回一行 `ok`（不算回覆、不在框裡）；密碼不對照舊直接關、不回。連的人送出密碼後最多等 1 秒的 `ok`，沒等到算 125；之後不限時間 |
| 頂層 readme.md、spec/writing.md | 頂層 readme.md 的 `← [proto9](../README.md)` 拿掉（裝到 `$AOS_HOME/iface/` 之後那個連結是斷的）；writing「連結」加一句：整棵樹最上面的 readme.md 沒有 ← 那行，也不連到樹外面 |
| spec/.exec | 被查的那個夾自己的 readme.md 沒有 ← 那行不算錯（有的話照查）；檔頭說明跟上。不改這裡，頂層 readme.md 拿掉連結後檢查器就不會答 ok |

## 檢查

- `proto9/spec-new/spec/.exec proto9/spec-new`：`ok`，返回碼 0。
- `proto9/spec-new/spec/.exec proto9/spec-zh --same-as proto9/spec-new`：`ok`，返回碼 0。
- 標題：動工前後各抓一次全部標題來比，原有的一個沒變，只多一個新條（兩棵樹各一）。
- 大小：都在上限內。最緊的是英文 base/cmd/main.md 8069（上限 8192）、base/call.md 7892、base/req/main-detail.md 7616。

## 自己定的（請過目）

第一輪的都裁過了（見上）。第二輪新定的：

- 同名時「在這棵樹就找不成，不再往下一棵找」：`AOS_IFACE_DEFS` 的夾與 `$AOS_HOME/iface/` 是依序找的，前面那棵撞名就停，不跳過去找後面的。
- 路徑寫法只看那個路徑上的夾，它要有 readme.md；不撞名的名字也可以寫路徑（`agent/eca`）。
- 用法錯時，用法前面先有一行 `aos: ` 開頭的字說哪裡不對：照 `proto9/aos/aos` 現在的做法寫進 cmd 細項。
- `ok` 那一行寫成「`ok` 與一個換行、不算回覆、不在框裡」；沒等到的三種情形（什麼都沒來、連線被關、來的是別的字）都算 125。密碼不對時連的人看到的也是 125。
- 檢查器改成只放過「被查的那個夾自己的 readme.md」。單獨查一個子夾時，它的 readme.md 少了 ← 那行就查不出來；查整棵樹時照樣查得到。

## 還留著的

- webchat 另外兩處跟叫法對不上的沒動：`webchat status`＝`webchat state`、返回碼 3 的意思。
- 別的領域寫「不認得…返回碼非 0」的地方沒有逐條改成 2（例如 agent/source.md「原始碼不認得的呼叫」，它指回 proc 那一條）。
- spec/structure.md「檔名」的 `usage.md` 那一列要不要註明跟 `help` 同一份：沒做（03 標可選）。
- proc/kernel/as-kernel.md「收請求的路徑跟 kernel 一樣」沒改，意思還對。
- 程式要跟上的：`proto9/aos/aosiface.py` 現在是照深淺與 readme 順序取同名夾，要改成撞名就失敗、收路徑寫法；proc 這一級與 kernel 的 `help`、不認得回 2，這次沒看程式改到哪。
