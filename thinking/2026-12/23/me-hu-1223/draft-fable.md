Fable's independent first draft (stage 2) on whether `me` and `hu` can merge: what each is, four candidates with cost, edge cases, names, and the questions left for the user; no code or spec changed.

# draft-fable

Paths are under `proto9/`; AT = `lib/agent/attention`. "Read" = I checked it in the file; the rest is the pack's. Nothing was run.

## Q1. What each is

Both stand on one node: an agent whose model slot is filled by a person (125, 307). Neither is an inbox across all agents: each call acts on one root (`AT/me:115-117`, `lib/llm/hu:11-12`, read).

- `hu` is the handle of the **seat**, the llm layer. `human-llm --mode park` leaves a round in `human-desk/pending/` and exits 3; `hu` lists that folder, writes `answer/<key>`, calls `ctl retry` (`lib/llm/human-llm:73-90`, `hu:36-41`). It knows rounds and message ids only.
- `me` is the handle of the **queue**, the attention extension: letters, asks and parked rounds become items with ids, a standard, a butler, his language; other words pass on to `agent` (`me:145`).

So: two layers of one thing, not two views at one level. The queue sits on the seat: `me answer` on a round writes the same desk file and calls the same retry (`AT/attention_host.py:66-70`, read). Only `hu` has: a node without attention, and `mode`. By the pack's count nobody stands there today (his node carries attention; the other two are `ack`, which never parks).

The layering buys 125's "seamless" swap: an AI takes the seat by changing the llm line; the desk goes, the queue is not needed. Weld the desk into attention and that line is no longer the only thing to change.

## Q2. Candidates

Situations: see / answer / refuse / away / second node.

| | He types | Breaks | Spec | Build |
|---|---|---|---|---|
| (a) one model: a person's node always carries attention; `hu` and the bare desk go | `me ls`; `me answer u2 ..`; `me drop u2`; `me afk`, `me back`; `me -x <root> ..`; plus `me mode park` | park without attention; the 12-17 "你習慣哪個用哪個"; `test/misc/p-human.sh` | `spec/llm/impl.md` human-llm part; `spec/agent/attention/impl.md` me table | ~6 files, ~200 lines, mostly test |
| (b) `me` in front, seat and queue behind | the same; on a node without attention the id is the message's (`me answer m1 ..`) | nothing while `hu` forwards; ids have two shapes | the same two, plus the desk function | ~8 files, ~350 lines |
| (c) two commands, one desk function | as today; `hu` on a node with attention points to `me ls` | nothing | human-llm part | ~6 files, ~220 lines |
| (d) as is | `me ls` or `hu wait`; `me answer u2` or `hu answer m1`; `me drop` or `hu cancel`; either `afk`; either `-x` | nothing new; findings 1-7 stay | none | 0 |

(b) with no `X=`: the node is `$AOS_AGENT_SELF` or `-x`, as `me` has it now; the mechanism is chosen by whether the node answers `attention` (the test `me:54` already makes), not by the id's shape. A second node is a second shell function (`me2`), his own way of 12-17 ("直接alias就好").

`hu` absorbing `me` is not a real candidate: he chose the name `me`, and the seat has no place for letters, `later`, `leave`.

**I recommend (b), built as (c) first:**

1. One desk function beside `human-llm` (say `lib/llm/humandesk.py`: `ls -j`, `answer <id> --via`, `cancel <id>`; ~90 lines). Today three files each know the desk's layout (`human-llm`, `hu`, `AT/attention_host.py`; grep), and findings 3, 4, 5, 7, 8 are those copies disagreeing. Read: `ctl cancel <id>` drops one sentence (`lib/agent/agentctl.py:101-104`); `me drop` passes only the first id (`attention_host.py:72-73`); `hu cancel` takes the whole entry off (`hu:44-45`). He sees no change. Needed under (b) and (c) alike.
2. `me` stops hiding a failed delivery (finding 1; `me:72-75`, read).
3. `me` on a node without attention: `ls` shows parked rounds and all new mail (today only the butler's notes, `me:54-56`: on such a node, close to nothing); `answer` and `drop` take a message id; `me mode`. `hu` becomes a forwarder.

Step 3 is the merge, and the only step that needs his word. It is small because most of the merge already happened on 12-17.

## Q3. Edge cases

- **One round answered twice** (`me` and `hu`, or two fronts). Today the last file wins, the loser's retry fails, `me` says success (findings 7, 1). With one desk function the first claims the entry; the second gets "already answered" and exit 1.
- **A round parked again** (read, not run). `ctl retry` takes a round out of `parked` (`agentctl.py:99`). If a sweep looks then, it closes the item as `answered, via: hu` (`AT/attention_fwd.py:274-275`). A retry with no answer parks it again, `talk()` sees the key and makes no item (`:201`): the round waits and `me ls` shows nothing. Narrow window. `via: hu` is a guess too: a bare cancel is logged the same (finding 2). The desk function should record who did what.
- **afk in one, not the other.** Cannot happen: one file, one module (`lib/llm/userstate.py`; `me:79`, `hu:49`, `AT/meweb:267`, read). Only the language, `--by` and the folder check differ. Nothing acts on afk but the asker (`spec/agent/attention/main-user.md:69`).
- **Several person-run nodes.** All of it is per node; I found nothing that lists "my nodes" (not searched hard). `ack` nodes need no looking after. A second `park` node is a second place to poll: Q5.2.
- **meweb, Telegram.** Neither runs `me` or `hu` (pack d), so a merge does not touch them. They show the rule: a front sits on calls. meweb can show a bare node's rounds only through step 1.
- **Windows.** Both commands need the tree, so WSL. The Windows front he named is the web page (`thinking/2026-12/17/user-attention-1217/09-舊路怎麼搬.md:33`). A terminal merge does nothing for it: one more reason to put behaviour in step 1, not in `sh`.
- **Agents on the same interface.** With attention: `attention next|get|answer|drop|later`; `me` is already thin. Without: no function, only files; step 1 is that function. I would not make it an `agent` call: only `human-llm` has a desk; any llm may exit 3, and for those `ctl retry|cancel` is the whole interface.

## Q4. Names

Merged, it is `me` (his choice of 12-17; `bin/aos-me` fits the 12-18 rule). For `hu`: (1) remove it and the alias; (2) one version as a forwarder that prints "hu is now me"; (3) keep it for good as a second spelling. `wait` and `cancel` should not move into `me`: one word per act (`ls`, `drop`). I recommend (2). Only agents see the desk function's name.

## Q5. His to answer

1. **Is a person's node without attention still a supported place for parked rounds?** (a) Yes, and `me` serves it: candidate (b). (b) No, park needs attention: candidate (a); least code, loses the light node. (c) Yes, and `hu` stays its tool: candidate (c). Recommend (a): it keeps 125's swap and costs about 130 lines over (c).
2. **A second node where rounds park.** (a) Poll each (`me2`). (b) It passes its rounds to his main node's queue as asks: one inbox, but the answer must travel back. (c) `me` keeps a list of his nodes. Recommend (a) until such a node exists; (b) is the one that fits 585.
3. **When.** 724 says no real user interface before the need; his history has `hu` 8 times, `me` 35. (a) Steps 1-2 now, step 3 with the name ruling. (b) All three now. (c) Nothing until a round really parks. Recommend (a): steps 1-2 mend defects, they are not design.

Not verified: his `.zshrc`, the live tree, the history counts, finding 9, the exit code of `attention answer` when delivery fails, what `p-human.sh` covers, the quotes (taken from the pack). Line counts are estimates.
