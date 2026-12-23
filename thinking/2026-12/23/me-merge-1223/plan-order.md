The second half of the plan for merging `hu` into `me`: the live tree at the swap, the order of commits, and what was looked at and left.

# me-merge-1223: live tree and order

← [plan](plan.md)

## 6. The live tree at the swap

- user (12-23 11:27): **park** mode, attention carried, `state.talk` empty, no desk, no parked round: the import finds nothing and writes `talk_in`. An `agent ask` before the swap would park and get its item from the hook as today.
- `attention record ask|notify`: same words, output and exit codes; more `warn` lines in the ledger (B).
- Items in flight, `state.json`, own `standard.json`: read as before; new words fall back to the shipped ones. Going back a version: the old code ignores `talk_in`.
- Running human agents keep `$AOS_HOME/lib/llm/human-llm --mode ack`: path and flags unchanged.
- meweb: `drop` and `answer` go through the same calls; the count is not on its page yet.

## 7. Commits, each passing its tests

1. B: the limits. p-attention, fit-test agent/attention.
2. This plan.
3. A: drop with a gone asker, `main-user.md` with it. p-attention, p-me-hu, p-meweb.
4. human-llm: a desk answer in ack mode. p-human.
5. Import and count, with spec. p-attention, p-me-hu, fit-test.
6. (`hu` still works here: `humandesk.main` stays until 7.) `me` takes `m<n>`, `mode`, options to tick, the desk without attention; humandesk functions. p-me-hu grows.
7. `hu` removed: program, tests renamed, docs, comments. All of the above and p-pycache, p-empty-words.
8. README, progress, map.

## 8. Looked at and left

An opus reader tried to break this plan on 12-23; its findings are worked in above. Left: a node whose `agent/save.json` was deleted counts messages from `m1` again while `attention/` still has items of the old `m1` (true today too; both folders must be cleared together); after going back a version and forward again, rounds parked in between are counted, not brought in.
