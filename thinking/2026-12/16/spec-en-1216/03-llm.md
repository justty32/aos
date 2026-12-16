這份記 llm 規範（proto9/iface/llm 與 llm-kernel）搬進 spec-zh／spec-new 的佈局、當由來丟掉的東西與沒把握的地方。

# llm 搬進 spec-zh／spec-new（12-16）

依據：使用者 12-16「可以開始搬llm和agent了」。舊的 `proto9/iface/llm` 沒刪。

## 佈局（兩棵一樣）

```
llm/            頂層，排在 proc 後面
├── readme.md   簡介、由來、夾裡有什麼
├── main.md     7 條：llm 是什麼、叫的人、stdin、stdout、返回碼、兩種多帶的鍵
├── media.md    支線「給圖」（spec/ 舉的支線例子就是給圖），細項在檔尾
└── kernel/     子領域 llm kernel
    ├── readme.md、main.md（5 個大題 21 條）、main-detail.md
    └── key.md（金鑰）、tokens.md（用量；usage 是保留名）、hook.md
```

放頂層的理由：llm 檔頭是「領域爲llm」，不是 proc 的子領域；llm 介面只用到 base、base/req、tooldef；llm kernel 用到 proc、proc/kernel、base/hook，所以整份排在 proc 後面。llm kernel 是「llm 領域的 kernel」，管的不是 proc，放 `llm/kernel/`，不放 `proc/kernel/` 底下。

## 丟掉的（過程、出處、版號）

- 版號與「需要 … ≥ x.y.z」、「現在全文」、分件表、條號。
- 「這版 type 只有 image」「這版沒有模型回圖」「事件先只有一個」：去掉「這版」「先」。
- llm 介面第 2 條「現在照這份的」名單（agent、llm kernel、eca、wca 各第幾條）：上層不提後面的規範，由各份自己寫照這份。
- 引 agent 的條號（第 14、29、33、36、37 條）、「同 agent 第14條」、llm tokens「不叫 usage（eca 的 peek usage 是另一件事）」的 eca 那半句；留「沒有 `llm usage`」。
- 引用改成 `aos規範/…` 加標題名。

## 沒把握的

- 還提到 agent（排在後面）：llm 主線「例如 agent 的 llm 一律是程式」「agent 多帶的 round、ids、from」、給圖的「agent 的 round 那一項帶的 media」、llm kernel 細項 agent 怎麼接（`X agent llm set …`）與「agent 叫 llm 時沒人補 --from」。都是例子，留著；要清掉可以改成不點名。
- tooldef 還沒搬，寫成 `proto9/iface/other/tooldef`。
- 返回碼 5 只寫在支線 hook.md（主線不提支線），主線返回碼表只到 3。
- 支線 hook.md 提到另一條支線 tokens.md（流水帳、llm tokens），spec/ 沒說支線之間能不能互提。
- 跟 base／proc 沒找到衝突：停的途中照樣收呼叫，合 proc「各領域另有說的照它」；log 行首 `llm:` 合 proc log 的「格式」；hook 叫不起來照 base/hook。
