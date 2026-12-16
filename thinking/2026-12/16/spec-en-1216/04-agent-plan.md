這份是把 proto9/iface/agent 搬進 spec-zh／spec-new 的計畫：agent 夾怎麼擺、丟掉哪些由來、跟 base／proc／llm 哪裡打架。

# 04 agent 搬家計畫

依據：使用者 12-16「可以開始搬llm和agent了」；四件見 ext-可成擴充-1216/10，支線檔名照他後來改的 `as<名>.md`（不帶 -）。agent 底下五個擴充都只當擴充存在，不寫 as<名> 支線。

## agent 放哪

頂層 `agent/`，排在 proc 與 llm 後面（agent 用到 llm）。頂層 readme 不歸我改：要有人把 llm、agent 兩列照這個順序加進去。

## 夾裡怎麼擺（中英同一套檔名）

- `readme.md`（簡介、由來）＋`index.md`（夾裡有什麼，超過十列）。
- 主線（舊 1～18、26～28、43～50）：`main.md` 對話與返回碼；`main-ctl.md` agent ctl、status、history、system；`main-llm.md` llm、tools、cwd；`main-restart.md` 停了再起、被停時還在等的；`main-detail.md`。
- 支線：`hook.md`（19～21、25）、`hook-tool.md`（22～24）、`park.md` 擱著（29～34）、`from.md`（35～37）、`tokens.md` 用量（38～42）、`image.md` 給圖（62～66）、`timeout.md` llm 的上限（67）、`ext.md`（61）、`source.md` 原始碼（舊 agent-src）。`usage` 是保留名，用量用指令名 tokens。
- 子領域（各自一份規範）：`goal/`、`compact/`、`tools-call/`、`llm-self/`、`aos-mcp/`：只當 agent 的擴充存在，四件（誰能帶、帶上與拿掉、東西在哪、X 停與再起）寫進主線；`timer/`、`mail/`：一直在的子領域，舊 51～55、56～60（agent 這邊怎麼接）搬進它們自己的主線（子領域可以提上層，上層不提子領域）。
- 事件：誰發的事件誰定義；hook.md 只寫掛法、before_、emit、started 與主線的事件。主線不提支線，被擋、帶圖、擱著的效果寫在支線裡。

## 丟掉的由來

版號與「需要 … ≥」、已拿掉的 27 與 compact 10 的標記、「這版」「以後再說」「後續再說」、`calls` 是舊名、proto8 的 ws／AOS_WS、使用者「這叫做feature」、「換版前」「0.6.0 以前」的舊信說法、eca 的例子（eca 排在後面；必要處寫 repo 路徑）。

## 打架與要注意

- 45、46、49、50 只是加清單、重述 43：併進所屬那條，不另成標題（違反「不併條」，回報裡列）。
- 引 llm 介面、llm kernel 的條號改寫成 `aos規範/llm`；llm 搬好前標題對不上，回報列清單。
- tooldef 還沒搬：寫 `proto9/iface/other/tooldef`。
- proc/kernel 的 as-kernel 提到 agent（排在後面）並寫 agent 停與再起的順序；agent 這邊不重寫，只提它。
- 子領域、支線的新檔名（main-ctl、main-llm、hook-tool、park、from、tokens、image、timeout、ext、source）都是新名字，給使用者裁。

## 使用者裁定（12-16 公司，「照建議」）

- 新名字照用：main-ctl、main-llm、main-restart、hook-tool、park、from、tokens、image、timeout、ext、source；mail 的 main-send、main-event；timer 大題「跑在哪」。
- 舊 45、46、49、50 條併進 43 條：同意。
- 四件裡推出來的答案（goal 存 `X/agent/`、aos-mcp 要同帶 tools-call、llm-self 與 tools-call 拿掉時沒東西收）：照用。
- ext.md 的 eca、wca 例子換成不點名（「照它實際做的事算上的領域」）；askernel.md 提到 agent 先不動。
- tooldef：使用者另說「tooldef放在llm底下」→ 成為 llm 的支線 `llm/tooldef.md`（中英），檢查器 .exec 留在 `proto9/iface/other/tooldef`；llm 主線與 agent 的引用改對到它。
- 頂層 readme 補 llm、agent 兩列。
