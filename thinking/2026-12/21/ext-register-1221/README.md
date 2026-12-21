ext-register-1221：擴充自己登記的後幾批照 12-21 的 HEAD 重排成提案、審過；agent-clear、image-gen 兩線正改同一批檔，每批都撞，先停在提案，等它們交了從 4a 開工。

# ext-register-1221

← [日索引](../README.md)｜上一回 [ext-register-1217](../../17/ext-register-1217/README.md)

依據：使用者 12-21「ext-register可以上」；alt 派線。進度條目 after-promote-fixes 第 6 條。

## 結論

- 做法 12-17 已裁（PLUG 加掛點、四支新模組的名字），這次不用新名字、不用 fable。
- 量到的新情況：`agenthelp`→`mailspool` 已不在；多了 `agentext`→`agentclaude`、`agenthelpagent`→`timerusage`、`agentextllm`→`mailgatefree`、`agenttools`→eca，與 attention、llm 用名字拼方法的第三種接法。都照同一套放進各批（[02](02-plan.md)）。
- agent-clear-1221 沒交的檔正是第 2、3、4b、5 批要動的；image-gen-1221 09:36 認領了 `agent.py`、`agentround`、`agentcompact`、`agentmedia`，連最小的 4a 也撞。交檔是整檔交，所以全部等兩線交了再做，先做 4a。

## 檔

| 檔 | 是什麼 |
|---|---|
| [01-facts.md](01-facts.md) | 12-21 在 HEAD 重量的事實 |
| [02-plan.md](02-plan.md) | 剩下幾批的提案、撞檔表、4a 的做法與驗法 |
| [03-review.md](03-review.md) | 沒參與的 opus 審查與逐條採納 |

## 進度

- sonnet 量事實 → opus 寫提案 → 沒參與的 opus 審（改了再施工，全收七條、不收一條）→ 要認領 4a 的檔時 `agent.py` 已被 image-gen 認領，停。
- 程式沒動。下一步：agent-clear、image-gen 都交了，照 02 做 4a，再 2、3、4b、5、6。
