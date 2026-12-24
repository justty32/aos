This file is the implementation file of the attention spec: where our attention keeps its things, the shipped standard and limits, what the user sees, the sweep, and the `me` command.

# attention: implementation

← [attention](readme.md)

Nothing in this file is required by the spec: another implementation may keep its files, word its lines, and show a batch in other ways.

The code is in `$AOS_HOME/lib/agent/attention/`; the butler's side (the copy hook, the confirm text, translating) is in `$AOS_HOME/lib/agent/butler/`. attention runs inside the agent's own process, as a plug of the agent; the two hooks are small programs that hand their event back with `X attention forward mail|talk`.

## Files in X/attention

| File | What |
|---|---|
| `items/<id>.json` | One item: the JSON given, its cost, notes, state, when and by which way it was shown, the answer |
| `state.json` | The next id, which letters and rounds were handled, when parked rounds were brought in (`talk_in`), letters held for the butler, the totals, when numbers were last forgotten (`renumbered`) |
| `ledger/<UTC date>.jsonl` | One line an event: in, bad, over, shown, answer, held, screened, proxied, extended, outside (a parked round with no item for 60 s, once), state, renumbered (counts of what was forgotten) |
| `standard.json`, `limits.json` | The node's own, when it has them |
| `conf.json` | Optional: `butler` (its root; `null` for none), `butler_wait`, `copy_per_hour`, `copies`, `translations`, `hooks` (`set`, the default, or `keep`; see "Letters are passed on" in as-attention) |
| `line` | One line for a shell prompt: how many wait, in the standard's words |
| `.sock` | The extension's own endpoint while carried |
| `doors.json` | The record of the doors |
| `door/<name>/.sock` | A door, made while carried; the folder stays |

Ids are `u1`, `u2`, ... and are never used again. Ended items are kept 30 days and ledger files 90 (`keep_days` in the standard).

A door takes a request line of up to 64 KiB and up to 256 KiB of stdin, gives a whole request 10 s, and serves 32 calls at once; its stdin is read before the queue's lock is taken.

## The shipped standard and limits

`standard.json` in the code folder is language-neutral: `"lang": null`, `"langs"` with `zh` alone, title 80 columns, figure 76 columns and 40 lines, text 12 lines, a batch of 3 asks, 5 notes and 500 chars, notes kept 3 days, English words. `limits.json` there holds the starting rows with every `then` set to `warn`: nothing is blocked until the node's own table says so.

`standard.zh-hant.json` in the same folder is a ready overlay for a reader of Traditional Chinese: it turns on the language rule at 0.6, and gives the marks and every word shown to the user in Chinese. Copy it to `X/attention/standard.json` and edit.

Every string meant for the user is in the standard's `words` and `marks`; only what is said of a wrong call (its usage) is English in the code. What agents read (stdout of the calls, the log, letters the program writes) is English.

## The butler's own files

Optional, in the butler's folder:

- `translate.json`: `translator` (default the proc `translator` next to the butler), `max_chars`, `timeout`, `model` (for the ledger), `user` (whose copies; default the node over the butler), `from` (`tree`, or `any`), `lang` (default what the user's standard needs, else `zh`).
- `any` lets in letters from outside the tree: only for a translator with no tools, its CLI's included, like `eca-translator`. Not checked.
- `butler-words.json`: over the shipped (Chinese) one key by key.

## Simplified characters

`lang-hant` looks characters up in `hans-only.txt`, a table of characters used only in Simplified Chinese. The shipped table is a small hand-made seed; a full one should be generated from a character database.

## What the user sees

`attention next -j` gives the batch as data; `attention_show.py` lays it out with the standard's words: one head line with the counts, each item (id, marks, title, sender, text, figures, options with the recommended one marked, steps, the detail file's path and size, the original letter's number), then the low notes' ids, the asks shown before, and how to answer. An item that came in another language and was not translated shows as one line: who, and which letter or round.

## me

`$AOS_HOME/bin/aos-me` (`me` below) is the user's command on their node (`AOS_AGENT_SELF`, or `me -x <root>`):

| Words | Does |
|---|---|
| `me ls [--more]`, `me ls <id>` | `attention next --via terminal`, laid out; or one item again. Options are printed as boxes (`[ ] a ...`) and the last line says which key to give. Rounds of `outside` are one more line: how many, their ids, how to answer one |
| `me answer ...`, `me drop <id> [why]`, `me later <id>` | The same calls of attention, `answer` with `--via terminal` |
| `me mode [ack \| park]` | What a spoken question gets on this node: `ack` a fixed line at once, `park` it is held for the user. No word: says which. Changes `--mode` in the node's `agent llm` line and nothing else in it; when the llm is not `human-llm`, changes nothing and exits 1 |
| `me afk [note]`, `me back [note]` (`bak`) | Set user-state |
| `me leave [HH:MM \| clear]` | Sets when the user will shut down and leave today; `clear` empties it (`none` is the same), no word shows it. Not attention's: runs the butler's `leave_set` (lib/agent/butler) for U's butler (`conf.json` `butler`, else the proc `butler` under U); with `butler` `null`, says so and exits 1 |
| `me mail send ...` | `agent mail send` with the confirm text around the words: what `attention confirm` gives (the user's on a node without attention). Not told for any other reason, it sends nothing |
| anything else | passed on as `aos req <node> agent ...` |

- An id is an item's (`u<n>`) or a spoken message's (`m<n>`). For `m<n>`, `me` asks `attention get`; when no open item has that message still waiting, or the node carries no attention, it works on the human desk itself (`human-llm` in aos-spec/llm/impl). A round takes one answer by either way: the first.
- A dropped spoken round tells its asker only `cancelled`; `me` says so when a reason was given.
- On a node without attention, `me ls` lists the parked rounds and then the new letters. It moves nothing.
- A node that cannot be asked is reported as that, never as "nothing is waiting".

## The sweep

A thread in the agent looks every 15 s, and every call looks first when the last look is older than 2 s: items past `--by` expire (an ask's sender gets the notice); letters and asks held for the butler past the wait come in; a spoken round ends its item once the agent has recorded an outcome for each of its messages: `answered` when an answer went out, else `dropped` (a round parked, put back by retry or running stays); the first time, the rounds already parked are brought in; an answered item whose round is parked, with no new message, is answered once more, then queued again (`redelivered`, `requeued` in the ledger); an original letter read in the mailbox marks its item shown (a notice is then done); a change of user-state is written to the ledger; old items and ledger files are pruned once a day.

## Choices of ours

- `then: wait` in the limit table is treated as `refuse`: a call is not held open for a human's day.
- `usual answer` in `status` is the median time from shown to answered per kind over 30 days, given only with five answers or more.
- A copy to the butler carries `orig` with the item's id, so the butler's translating tool can find the asker; the hourly brake is 10 copies an asker.
- A note of the butler's is marked read in the mailbox when it is shown through the queue; an original letter only when it is answered, or, behind a notice, when the notice is shown.
- The tools `user_ask` and `user_notify` exit 0 for "taken" ("Tools" in [as-attention.md](as-attention.md)): the user's decision of 12-17, after the first build did it against the plan.
- A node killed without cleanup loses its `.sock` to the kernel that started it, so a call to it exits 127, as for a stopped one.
