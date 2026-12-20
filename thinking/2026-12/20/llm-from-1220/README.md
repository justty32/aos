llm-from-1220 線的紀錄：agent 的 llm 那行不必再寫 `--from <自己>`，agent 把自己的根放進 stdin 的 `"agent"`，llm kernel 拿它當呼叫者。

# llm-from-1220

他 12-20 對窗口提案說「6.好」：一般 agent 的 llm 那行太長，`--from <自己的根>` 多餘。

## 做了什麼

- agent 每次叫 llm（一輪、compact 的摘要）stdin 多帶頂層 `"agent"`：自己的根（同事件 JSON 的 `"agent"`）；沒根不帶。請求只帶 argv 與 stdin（aos-spec/base/req），所以走 stdin。
- llm kernel 的 `llm call`：呼叫者名字＝`--from`（有給就它，舊行照用）→ 否則 stdin 的 `"agent"` → 否則 `-`。`"agent"` 在但壞（非字串、空、超過 256、有空白）＝錯的呼叫退 2、不記帳。帳本 `from`、上限的 `who`／`each`、before_call 事件的 `from`、`llm queue` 都用這個名字。按鈕（hold、go、drop…）的 `--from` 不變。
- 上游不會收到 `"agent"`：`lib/llm/oaicli.py` 的 body 只從 system、history、tools 組；kernel 後面的模型程式拿到整份 stdin，照「stdin may carry other keys」忽略。
- model／effort 留在那行：那行本來就是 agent 自己的設定（`X agent llm set`，規範寫「換 model 或 effort 就是同一個 path 換參數」），要短已有 preset（`llm call <preset>`）；另開一個 agent 設定是新名字、兩處來源，不簡單。

## 動到的

規範（英）：llm/main、llm/kernel/{main,main-detail,tokens,hook,queue,impl/main}、agent/main/llm、agent/compact/{main,main-detail}。程式：lib/agent/agentround.py、lib/agent/compact/agentcompact.py、lib/llm/kernel/{llmkbase,llmkpart}.py。手冊：install/handbook/{llm,agent}.md。工具：tool/llm/llm-setup、README。測試：新 test/llm/from.sh（llm-from，23 項）。

對應中文頁（沒跑 spec-zh 生成）：spec-zh/llm/main.md、spec-zh/llm/kernel/{main,main-detail,tokens,hook,queue}.md、spec-zh/llm/kernel/impl/main.md、spec-zh/agent/main/llm.md、spec-zh/agent/compact/{main,main-detail}.md。

## 換版後活樹要改的 llm 那行（拿掉 `--from …`）

butler（user/kernel/procs/butler）、fsm-claude、spec-translator、astra、opus、fable。不改也照常（`--from` 照收、優先）。
