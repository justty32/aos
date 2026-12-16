# proto8 討論紀錄：2026-12-16

← [2026-12](../README.md)｜[thinking](../../README.md)

規矩見 [thinking/README](../../README.md)。這天的每份一列，一句：定了什麼、還有什麼未決。

| 份 | 一句話 |
|---|---|
| [spec-三層-1216](spec-三層-1216/README.md) | spec-new 寫規範的規則照三層重排成 spec-new/spec/（怎麼分／怎麼擺／怎麼寫） |
| [spec-文體-1216](spec-文體-1216/README.md) | 規範文體：由來、用到的詞、分大題、可選的 usage.md（提案、審查、裁定） |
| [ext-可成擴充-1216](ext-可成擴充-1216/README.md) | base/ext 加「自身可以成為別人的擴充」：能被帶上的領域寫支線 as-<名>（檔名 as<名>.md），已進 spec |
| [eca-events-上限-1216](eca-events-上限-1216/README.md) | eca 的 steps、a2a events.jsonl 只寫有人讀的、寫的 hook 自己截；steps 預設照記、兩份共 8 MiB，已換進活樹；條文草稿待放進 agent/eca |
| [spec-en-1216](spec-en-1216/04-agent-plan.md) | spec-new 改英文正本：詞表、審查、llm 與 agent（含 eca、wca）的搬法；05 是 eca／wca 待裁 |
| [impl-spec-1216](impl-spec-1216/README.md) | 實作規範 spec-new/impl（py、cpp）：fable 寫、使用者照建議裁定 |
| [os-neutral-1216](os-neutral-1216/README.md) | spec-new／spec-zh 改成不綁作業系統（sock 可以是指標檔、可執行檔、絕對路徑、收拾認名字、impl/py 新支線 os.md）；自己選的十點使用者照建議點頭 |
| [spec-fold-1216](spec-fold-1216/README.md) | spec 拆夾：base/cmd/、agent 與 agent/mail 的 main/，as-<名> 改回帶連字號，structure 改成多了才收成夾 |
| [spec-check-1216](spec-check-1216/README.md) | 規範檢查器 spec-new/spec/.exec：大小、檔名、readme 清單、連結、骨架、兩棵樹一致；impl/.exec 下一步 |
| [proc-ns-1216](proc-ns-1216/README.md) | namespace 規範 proc/ns：JSON 清單 fs／net／ps／mem／cpu／env，kernel 的 --ns 與 ns.json；使用者照建議裁定 |
| [eca-claude-1216](eca-claude-1216/README.md) | agent/eca/claude 子領域：Claude Code 當 eca 時的職責分工（記憶、壓縮、skill、hook、接續對話交 CLI；信、goal、timer 留 aos）；使用者照建議裁定 |
| [iface-retire-1216](iface-retire-1216/README.md) | 舊 spec proto9/iface 退場：opus 盤點、webchat 與 iface-check 搬進 spec-new；舊夾之後整夾刪，等外面依賴處理好 |
| [call-unify-1216](call-unify-1216/README.md) | 呼叫統一：一種正式叫法 aos req／exec <物件> <領域>… <動作>，help、返回碼 0/1/2/3、aos call 是簡化；argon 審過；proc 那幾列與程式待補 |
| [spec-leftover-1216](spec-leftover-1216/README.md) | 規範尾巴：proc 的 help 與回 2、路徑只算擺法、iface/ 裝 spec-new 同名要寫路徑、stdout／stderr 分兩邊、指標檔回 ok |
| [impl-1216](impl-kernel-1216/README.md) | 程式跟上：aos call 與轉送、指標檔 ok、--view 同名退 2、install 裝 spec-new；kernel 的 ns（bwrap）與 help；agent 各級 help；eca/claude（筆記另有 impl-aos、impl-agent、impl-eca-claude） |
| [cost-kernel-1216](cost-kernel-1216/README.md) | 成本當 kernel 判斷依據：不設限制、規範只放寬；標準實作 proto9/std-impl（limit、limits.json、被擋回 5、表壞不放行、preset 模型依序用） |
| [spec-fix-1216](spec-fix-1216/README.md) | 規範照做得到的補清楚：ns 遮法與巢狀上限、eca/claude 的 compact 與 session、webchat 的 max_sends 與 reload-page、動作字不是一級 |
| [impl-webchat-1216](impl-webchat-1216/README.md) | webchat 程式跟上規範：各級 help、-t 含 hook、斷線不收佇列、停時回 3；真瀏覽器沒測 |
| [impl-split-1216](impl-split-1216/README.md) | 規範分出實作：各領域 impl.md、std-impl 併成 impl/std/limit 與 llm/kernel/impl.md；webchat 四點與 Windows 的 net off |
| [help-plan-1216](help-plan-1216/README.md) | 通用 help：aos help <物件> [字…]，看一次兩邊都問、help 後接字深看；使用者已裁、規範與程式在做 |
| [help-spec-1216](help-spec-1216/README.md) | 通用 help 進規範：base/cmd/help.md、base/call-help.md；動作後 help 說明動作、不縮排、多為建議 |
| [cost-decl-1216](cost-decl-1216/README.md) | X/.cost 自己宣稱的成本：aos cost X [字…]，檔與程式都收，沒宣稱回 1；已裁、待寫進規範 |
| [impl-help-1216](impl-help-1216/README.md) | aos help 的程式：看一次兩邊都問、各級 help 往下走、動作後 help 講動作、被跑的夾只印 |
| [impl-cost-1216](impl-cost-1216/README.md) | aos cost 的程式：照 metatable 找 .cost，表就讀、程式就帶字跑 2 秒，沒宣稱回 1 |
| [spec-polish-1216](spec-polish-1216/README.md) | 英文規範潤稿 61 檔：sol／sol2 潤、opus 對照改回 26 處意思跑掉的；九個規則問題待裁 |
| [agent-guide-1216](agent-guide-1216/README.md) | 給 agent 的 aos 指南規劃：系統提示只放五樣、doc/agent.md 改成查找地圖、照結構查；六題待裁 |
| [impl-layout-1216](impl-layout-1216/README.md) | experiments 轉正後的程式架構規劃：規範路徑對程式路徑、115 檔分 23 夾、只搬不改的十步、十題待裁 |
| [spec-argon-tail-1216](spec-argon-tail-1216/README.md) | （家機晚上）Argon 審查尾巴收完：盤點 40＋A＋C、base 與 proc 補細項、hook 搬到 proc/hook；七題待裁 |
| [later-1216](later-1216/README.md) | （家機晚上）「登記的一行」寫進規範：base/req/later.md「之後要跑的程式」，各處引它、工具與 hook 可帶 argv；程式 12 處待跟上 |
| [llm-iface-1216](llm-iface-1216/README.md) | （家機晚上）llm 介面開工：規範兩棵樹整份寫完（純文字主線、llm/media、llm/image-gen、agent/image 擴充），第一步程式在審 |
