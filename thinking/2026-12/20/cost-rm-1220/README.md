This file is the working brief of line cost-rm-1220: the map of the declared-cost system (`aos cost`, `.cost`) in proto9 and what was removed, kept, or left for the user.

# cost-rm-1220: the declared-cost system removed

← [12-20](../README.md)｜why: [decl-v2-1220](../decl-v2-1220/README.md) item 4 (call-abi-rest lost its home)

The user, 12-20 (verbatim): 「1.收掉。2.cost先不管，整個cost體系都刪掉。」 1 = close progress entry `call-abi-rest`; 2 = delete the whole cost system.

## What "the cost system" is

The declared cost: an object says in `X/.cost` (table or program) what a call costs; `aos cost X [words…]` answers from it without calling X. Spec: `proto9/spec/base/cost.md`, `proto9/spec/base/cmd/cost.md`. Code: `proto9/lib/base/cmd/aoscost.py`. No test covered it; no install step and no shipped object wrote a `.cost`.

Map from `grep -rn -i cost proto9` (326 lines, `costly` excluded), sorted into three groups.

## Removed

| Where | What |
|---|---|
| `proto9/spec/base/cost.md`, `proto9/spec/base/cmd/cost.md` | The two pages; their `proto9/spec-zh/` pairs and `.gen` rows go too |
| `proto9/lib/base/cmd/aoscost.py` | The `aos cost` body |
| `proto9/lib/base/cmd/aos` | header words, `import aoscost`, the `cost` dispatch |
| `proto9/lib/base/cmd/aossubcmd.py` | the `cost` help row |
| `proto9/lib/base/aosmt.py` | `'cost': '.cost'` in MAPPED, `.cost` in KEYS, `find_cost`, header words |
| `proto9/lib/base/cmd/aosquick.py` | header words (it stays: `aos help` uses it) |
| `proto9/lib/base/cmd/README.md` | the `aoscost.py` row and mentions |
| `proto9/lib/base/req/layout-check` | `.cost` in the allowed top-level names |
| `proto9/spec/base/impl.md` | section "aos cost in the standard implementation" |
| `proto9/spec/base/index.md`, `main-detail.md`, `req/top.md`, `cmd/readme.md`, `cmd/main.md` | rows, the `".cost"` mapping key, `.cost` in the top level, the `aos cost` row and exit-code mention |
| `proto9/spec/agent/eca/as-eca.md`, `index.md` | section "What eca declares a call costs" |
| `proto9/spec/impl/std/limit/ways.md`, `readme.md` | section "Using a declared cost" and the word "declarations" |
| `proto9/install/handbook/home.md`, `proc.md` | the `## cost` sections |

## Kept: resource accounting, not the declared cost

- The `"cost"` key of limit rows (`limits.json` of llm kernel, eca kernel, attention; `base/aoslimit.py`, `llmklimit.py`, `llmkused.py`, `ecaklimit.py`, `ecakjudge.py`, `ecakline.py`) and `proto9/spec/impl/std/limit/main.md` ("Cost is the difference of two readings"): measured readings.
- attention's item cost (`attention_item.cost()`, the `cost {...}` line, `items/<id>.json`): what an item costs the user to read, measured.
- `mailtranslate.py`, `tool/llm/prompt*.md`, `spec/llm/kernel/as-llm.md`, `wf/tools/spec_zh_*` (dollar cost of a translation run): ordinary English "cost" or spend.
- `spec/impl/std/limit/ways.md` "A cost interface": objects report measured readings; not declarations.

Also removed: `proto9/install/handbook/readme.md` line 46, "what a call costs" in the proc row.

## Checked

- `aos cost /tmp` in a scratch tree: `aos: unknown subcommand: cost`, the subcommand list, exit 2; `aos help` lists no `cost`.
- `proto9/test/run` on a scratch home (HEAD ada71a8f8 plus this change): `test: 58 pass, 0 fail, 0 skipped`.
- spec-zh: `wf/tools/spec-zh gen --since HEAD --model sonnet` regenerated the 10 changed pages and removed the two zh pages and their `.gen` rows; pairing ok. No hand-written zh page was edited.
- `wf/tools/end-check`: only `proto9/lib/base/aosmt.py` over 8 KB (9141 bytes; it was 9606 before this line, so not new).
- What to rebuild: nothing. No shipped object had a `.cost`; a `.cost` file left in a live tree is now just an unread file.

## Left for the user

- `wf/progress/later.json` `ideas-after-1216` item 7 (特殊成本, links cost-kernel-1216, cost-decl-1216): an idea, not code; left as is.
- `proto9/lib/base/aosmt.py` is still over 8 KB (older than this line); splitting it is not part of this line.
