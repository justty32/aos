The plan for merging `hu` into `me`: the command table, what happens to each `hu` word and file, the import and the count of parked rounds, `me mode`, the live tree, and the order of commits.

# me-merge-1223: plan

← [README](README.md)｜[live tree and order, sections 6 to 8](plan-order.md)｜ruled by him 12-23: shape (a), right after the repairs, `hu` gone at once, `me mode` added, import once and count the rest. Investigation: [me-hu-1223](../me-hu-1223/README.md); repairs: [me-fix-1223](../me-fix-1223/README.md).

Paths under `proto9/`. AT = `lib/agent/attention`. N = the node: `$AOS_AGENT_SELF` or `me -x <root>`. Never `X=`.

## 1. The command table

| Word | Prints | From `hu` |
|---|---|---|
| `me ls [--more]` | the batch as today; last, when parked rounds have no item, one line: how many, their ids, what that is, how to see and answer one | `hu wait` |
| `me ls <id>` | one item; `m<n>`: its item, or the round on the desk | |
| `me answer <id> <words>` | `answered <id>.`, or did not arrive and why, or already answered | `hu answer` |
| `me answer --recommended`, `--all` | as today, items only | |
| `me drop <id> [why]` | `dropped <id>.`; asker gone: also that nobody was told | `hu cancel` |
| `me later <id>` | as today; `m<n>` is looked up; with no item: it is not in the queue, it waits anyway | |
| `me mode` | the mode now, and in one plain sentence what it does | new |
| `me mode ack\|park` | the same sentence for the new mode | `hu mode` |
| `me afk`, `back`, `bak`, `mail send`, `leave`, anything else | as today | `hu afk\|back\|bak` |

- `m<n>`: `me` asks `attention get -j m<n>`, which finds, under attention's lock, the open item of the round in which that message is **still waiting**. (A message cancelled out of a round must not answer or drop the others.) Found: the call goes to attention with the item's id. No such item, or exit 2 `unknown call "attention`: to the desk through `humandesk`, which says what is true of an ended message. Any other failure is printed, exit 1: a node that cannot be asked is not a node without attention, and `waiting` tells "none" from "could not ask". Both roads make the answer file with one exclusive link, so the first answer wins whatever the race.
- N without attention: `me ls` lists the rounds parked now, laid out like items, then all new mail (`agent mail ls --new`). It moves nothing (`hu wait` filed entries away; that is the defect left by me-fix: a round being rerun was filed). An entry left by a bare `agent ctl cancel` stays in `pending/` unlisted, and is harmless: only rounds the agent has parked are listed.
- Options (his rule of today: tick, do not type): an item's options are printed as `[ ] a ...`; when the first ask has options the last line reads `pick one: me answer u2 a (or b, c; your own words work too)` in place of `me answer u2 <words>`.
- All of these words are in the standard's `words` (shipped English, and the zh-hant overlay).

## 2. What happens to `hu`

A removed name, no alias, no pointer (ruled). `lib/llm/hu` is deleted; typing it gives the shell's "no such file" from his alias, or "not found".

| Carries the name | Then |
|---|---|
| `lib/llm/hu` | deleted |
| `lib/llm/humandesk.py` | stays, as a module only: `main` (deleted with `hu`) becomes `waiting(root)`, `answer_at(root, id, text)`, `cancel_at(root, id)` for `me` |
| `lib/llm/human-llm`, `src/human` | stay; the header names `me` |
| `lib/llm/userstate.py` | stays; header |
| the way `hu` stored on an item answered on the desk | `desk` from now on; old records keep `hu` |
| `spec/llm/impl.md`, `readme.md`; `spec/agent/attention/as-attention.md`, `impl.md` | the helper is `me`; implementation pages, no decl, no address: changed in place |
| `proto9/README.md`, `lib/llm/README.md`, `AT/README.md`, comments in `aos-shutdown`, `kernold.py` | words |
| `test/misc/p-me-hu.sh` | becomes `p-me.sh`; `hu X` turns into `me X`; `p-human.sh` uses `me` |
| `~/.zshrc:132` on this machine (alias) | runbook, not us |

handbook, install lists, AGENTS, user.md, testing docs: no `hu` in them.

## 3. Parked rounds outside the queue

**Import, once.** The sweep brings in every round that is parked, is on N's desk, and has no item, the way a `parked` event would; then writes `talk_in: <time>` in `attention/state.json`. It runs when `talk_in` is missing: after `ext add attention` (which removes the key) and at the first sweep of a node that already carried attention when this version was installed. In the sweep, not in the start: a start is not up yet, and a copy to the butler would wait on itself. A call can sweep before the start is over, so the import also waits for the agent's `up`; each round is taken in its own `try`.

The words and the speaker come from the round the agent holds, not from the desk file: the file keeps its first name when a message is cancelled, or has moved to `done/`.

One round, one item. `forward talk` and the import use one check: a round known by its exact ids is skipped; one whose messages all belong to an open or answered item is that item; one that shares messages with an open item and has a new message extends that item, which is queued again; anything else is new. The sweep gives a stored answer again only to a round with no message the item did not have.

**Count the rest.** `outside` = rounds parked now with a message in no open or answered item: a hook that failed, an item withdrawn with `attention rm`, a round of an llm that keeps no desk here.

- `attention next -j`: key `outside`, a list of id lists; the plain form and `attention status`: one more line, only when not zero.
- `me ls`: the line of section 1.
- the ledger: `{"ev": "outside", "ids": [...]}`, once a round, when it was outside for 60 s (a hook still on its way is not a miss).

Letters in the box before `ext add` stay as they are (spec); not counted here.

## 4. `me mode`

Reads `N agent llm`. The program is not `human-llm`: says a model answers this node, sets nothing, exit 1 (`hu mode` replaced any model without a word). No llm set: says that. Else reads the line as `human-llm` would (the repo's own argv reader, a word may have a blank; `--mode=x` is not known to `human-llm` and is dropped) and sets it with only `--mode` changed (`--desk` and `$AOS_HOME` kept), through `agent llm set`; kept over a restart.

Trap found: after `me mode ack` a round parked before is still listed; answering it reruns it, and `human-llm --mode ack` would send the fixed line instead of the answer. So in ack mode a round with an answer on the desk gets it, and one with a message in `pending/` stays parked as in park mode (also when somebody reruns it with a bare `agent ctl retry`); every other round gets the fixed line, also with no desk to look at.

## 5. Also in this line

- A. `drop` when the **letter** failed and nothing is at the address it went to (ENOENT, nothing else): the item ends as `dropped`, exit 0, `nobody was told: nothing is at <root> now`. Not for a spoken round (it fails because the round is running, not because nobody is there), and never for an address under `kernel/srv/` (that link goes away whenever the service stops). Otherwise, or when the letter may have arrived: as today.
- B. The readings asks, notes, high, do, chars_used are judged with the item counted. Warnings one item earlier, nothing blocked.
- C. `hu wait` filing a rerun away: gone with `hu`. `listen` whose caller died: left. `parked` announced a moment before the round is parked: left, `agentround.py` is another line's; an answer in that moment is refused and taken back, and says so.
