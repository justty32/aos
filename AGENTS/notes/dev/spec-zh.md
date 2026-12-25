# 改規範與中文頁

← [notes](../../notes.md)

改規範 → 只改英文 `proto9/spec/`；中文頁不進 repo，線不產（他 12-20「中文頁確實可以先不進repo沒問題，我大部份時候也是問agent，但當我需要時，必須做產生與同步。」）；他要時自己跑 `AGENTS/tools/spec-zh/spec-zh sync`（整棵產生與同步，`--dry-run` 只列）或 `gen <英文頁>`，預設走 api-proxy 的 sol 模型（非 12-21 移除的 sol agent；他 12-19 晚「乾脆上fsm sol好了」），`--model sonnet|haiku` 走 Claude CLI，`--via <根>` 給 spec-translator。
