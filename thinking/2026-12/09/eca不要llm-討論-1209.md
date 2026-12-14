這份是 12-09 晚家機上與使用者的純討論，沒有任何決定，之後有需要再拿出來參考；不是規範、不是待辦。

← [2026-12-09](README.md)

## 背景

12-09 晚 21:4x～21:5x，使用者問了 llm kernel 怎麼運作、agent 怎麼接上 llm kernel（`X agent llm set /abs/L llm call <preset> --from X`）。調度者提到 eca 的 llm 是 `eca-llm claude …`（CLI 轉接），接 llm kernel 順不順沒測過。

## 使用者的話

- 「hmmm，老實說，我認爲eca他應該從llm這塊就和agent分割了，eca他就應該直接保留他的那種特性，沒必要硬塞這種...當然，硬塞也是可以，哪天eca想要換llm成api型，那也挺好。只是這樣子規範可能要fork一個出來...Hmm」
- 「emmm，我的意思是，eca乾脆就不需要llm了」
- 「這是另外一條路，我覺得這才叫eca。至於我們現在的這種吃llm格式的，他其實就是普通agent，只是用了不同的llm，嚴格來說那應該要轉去llm eca規範」

原話記在 `proto9/spec/aos-原話/README.md` 第 379、380 段（原號 345、346，12-10 合併時改號）。

## 使用者的方向（他的看法，規範還沒改）

- 真正的 eca：沒有 llm 這一層。CLI 本身就是那隻東西：話直接交給 CLI，CLI 自己想、自己叫工具、自己 compact；不再由 agent 迴圈每一輪「叫一次 llm」。
- 現在這種「吃 llm 格式」的 eca（agent 迴圈每輪叫 `eca-llm`，eca-llm 再叫 CLI 接同一對話）其實是普通 agent，只是用了不同的 llm；嚴格說應轉去另一份「llm eca」規範。

## 現況對照（規範 eca 0.14.0）

- 第 5 條：eca 的 llm 是 CLI 轉接。
- 第 6 條：畫面開著時 llm 那條路擋掉（兩個入口搶同一對話）。
- 第 9 條、洞 250：「清單寫了 eca、llm 卻不是 CLI 轉接，或反過來怎麼辦」暫定。

## 調度者分析（AI 擬）

### 拿掉 llm 會簡單掉的

- `agent llm set` 與「eca 的 llm 必須是 CLI 轉接」不用了，洞 250 消失。
- 畫面開著／關著兩條路的問題（第 6 條）消失，只剩「話送進 CLI」一條路。
- 使用者第 376 段要的「中途插話」更順：中途的話直接投進 CLI，不用等 agent 迴圈這輪結束。

### 要重想的（現在都掛在「每輪叫 llm」上）

- agent 的 tools/ 與 before_tool hook（CLI 有自己的工具與 hook）。
- 擴充 goal、compact、tools-call、llm-self 大概都不適用（CLI 有自己的 /compact）。
- ask 怎麼拿到回答（現在是 llm 回 `{"text"}`）。
- 用量 `agent tokens`（從 CLI 拿，或不管）。
- 擱著與重試（返回碼 3、ctl retry）。

### 規範形狀

等於 eca 不再「承繼 agent 規範」，變成跟 agent 並列的另一種：共用 proc、mail、kernel、say、ask 外殼，不拿 llm 迴圈那塊。

### 「哪天 eca 想換 API 型」的兩條路（使用者沒選）

1. 換 API 就退回普通 agent（沒 CLI 就沒畫面，open／watch／peek 無意義），不用 fork。
2. 保留 CLI，讓 CLI 打的 API 網址經過 llm kernel（llm kernel 要多一個像 OpenAI／Anthropic API 的 HTTP 入口），可以排隊與記帳。

## 未決

使用者沒答、今晚不做：

- eca 要不要改成不承繼 agent。
- 「llm eca」規範要不要開、叫什麼。
- 上面「要重想的」各件。
- 跟 12-10 要談的中途插話（第 376 段）一起看。
