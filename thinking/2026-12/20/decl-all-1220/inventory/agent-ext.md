This file is the decl-all-1220 reader's inventory of proto9/spec/agent/ attention/, wca/, compact/, image/, tools-call/, llm-self/, aos-mcp/: rules per page split into R/T/N/F, object kinds, examples and problems (hand counts, about ±10%).

# Inventory: proto9/spec/agent/{attention,wca,compact,image,tools-call,llm-self,aos-mcp}

Reader: subagent for decl-all-1220. Read only; nothing was run. Counts are my reading of each page: one rule = one bullet/sentence/table row. Counts are approximate (±10%); bucket choices marked `?` are doubtful.
Paths below are relative to `/home/lorkhan/repo/aos/proto9/spec/agent/`.

**Precondition that applies to almost every row ("E")**: these are extensions. A check must first learn whether X carries the extension, and only then apply the rule. Learning it: `X agent ext ls` (compact, image, tools-call, llm-self, aos-mcp: agent level, e.g. compact/main.md:13), `X ext ls` on the node (attention, as-attention.md:11), `X wca ext ls`/the list naming `wca` (wca/as-wca.md:11, :34). "Does not carry X" is itself a checkable state with rules of its own (attention main.md:90 exit 2 `unknown call`; image/main.md:46 `--image` exit 2; wca/as-wca.md:16 non-zero). So each page needs "if carries E then ...; if not, then ..." — the require must not simply fail on a node without E.

## Table

Buckets: R read-only/exit code, T side effect/wait/cost, N not checkable, F file format. R+T+N+F = rules.

| file | bytes | page kind | object kinds | rules | R | T | N | F |
|---|---|---|---|---|---|---|---|---|
| attention/readme.md | 2731 | index+guide | none (points to attention node) | 2 | 0 | 0 | 2 | 0 |
| attention/main.md | 6332 | object (asking side) | user node carrying attention (U) | 42 | 20 | 20 | 2 | 0 |
| attention/main-user.md | 4476 | object (user side) +format (user-state.json) | U | 30 | 4 | 20 | 4 | 2 |
| attention/as-attention.md | 5445 | object +format | U (ext carrier), its hooks, `X/attention/` aspect folder, tools user_ask/user_notify | 40 | 4 | 21 | 11 | 4 |
| attention/standard.md | 5490 | object +format (standard.json, limits.json) | U; standard/limits files | 60 | 29 | 21 | 8 | 2 |
| attention/butler.md | 4713 | object (variant) | U with a butler B | 27 | 0 | 21 | 5 | 1 |
| attention/impl.md | 5443 | impl +format | `X/attention/` folder, `aos-me` command | 34 | 0 | 16 | 8 | 10 |
| wca/readme.md | 2623 | index+guide | wca | 6 | 1 | 1 | 3 | 1 |
| wca/main.md | 6051 | object (adapter) | wca, llm (callable program: webchat-llm) | 27 | 2 | 6 | 19 | 0 |
| wca/main-session.md | 5856 | object | wca (`X wca session`, `X wca new`), webchat W | 30 | 3 | 12 | 14 | 1 |
| wca/exit.md | 1534 | command (exit codes of an llm program) | llm (webchat-llm) | 6 | 1 | 5 | 0 | 0 |
| wca/scope.md | 2151 | guide (limits) | wca | 8 | 2 | 0 | 6 | 0 |
| wca/long.md | 4548 | object | wca + webchat W | 17 | 0 | 16 | 1 | 0 |
| wca/as-wca.md | 5056 | object +format (`X/wca/`, meta.json) | wca (ext carrier), ext/aspect folder | 20 | 5 | 5 | 6 | 4 |
| wca/impl.md | 3504 | impl | llm (webchat-llm) text layout | 16 | 0 | 0 | 16 | 0 |
| compact/readme.md | 1517 | index+guide | none (agent with compact) | 2 | 0 | 1 | 1 | 0 |
| compact/main.md | 7104 | object | agent carrying compact | 50 | 1 | 35 | 11 | 3 |
| compact/main-detail.md | 1510 | object (edge cases) | agent carrying compact | 9 | 0 | 8 | 1 | 0 |
| compact/impl.md | 1770 | impl | hooks `compact_auto`, `compact_idle`, agent | 9 | 2 | 3 | 1 | 3 |
| image/readme.md | 1772 | index+guide | none (agent with image) | 4 | 1 | 2 | 1 | 0 |
| image/main.md | 7476 | object | agent carrying image | 48 | 10 | 24 | 10 | 4 |
| image/image-gen.md | 4512 | object (branch) | agent with image and an llm that returns images; also agent WITHOUT image | 24 | 0 | 19 | 5 | 0 |
| image/impl.md | 1009 | impl +format | agent; `X/agent/media/` | 7 | 3 | 1 | 0 | 3 |
| tools-call/readme.md | 1047 | index+guide | none (agent with tools-call) | 4 | 0 | 3 | 1 | 0 |
| tools-call/main.md | 4678 | object | agent carrying tools-call | 30 | 3 | 19 | 6 | 2 |
| llm-self/readme.md | 2044 | object (tiny) | agent carrying llm-self; the llm program it starts | 10 | 1 | 3 | 5 | 1 |
| aos-mcp/readme.md | 2609 | object (stdio MCP server, program) | aos-mcp program + the agent X it serves | 13 | 4 | 7 | 1 | 1 |
| **total (27 files)** | 103001 | | | **575** | **96** | **289** | **148** | **42** |


## 1. Object kinds in this subtree

| kind | AOS_OBJ would be | must run for R? |
|---|---|---|
| user node carrying attention (U) | the live endpoint path of the node (agent the user sits behind); requests `aos req U attention ...` and `U/attention/.sock` (as-attention.md:17) | yes for R on calls; F rules (`U/attention/standard.json`, `limits.json`, `user-state.json`, `items/*.json`) read files in the same folder, running not needed |
| attention aspect folder | `U/attention/` (folder, no `.exec`, as-attention.md:17); `.sock` only while carried | no for F; yes for `.sock` |
| tools `user_ask`, `user_notify` | tooldef visible in `U/agent tools ls`; a tool folder (agent root) | yes (via `tools ls`) |
| agent carrying compact / image / tools-call / llm-self | live endpoint of the agent X; checks `aos req X agent ...` | yes |
| wca | live endpoint X (agent with `wca` in its list); words `X wca ...` only at X (wca/readme.md:7) | yes; the page behind W must also be up for T rules |
| wca aspect folder | `X/wca/` (no `.exec`, no `.sock`, as-wca.md:22) | no (F) |
| llm (callable program: webchat-llm) | the program path printed by `X agent llm` (wca/main.md:13); a file/executable. Called with stdin JSON; needs W | not an aos proc; R only for bad argv/stdin (exit.md:14) |
| webchat proc W | live proc, referenced (not owned) by wca; also needed by exit/long rules | yes |
| aos-mcp | executable `aos-mcp [X]`; speaks MCP over stdio to a client | it is spawned by the checker, X must be running |
| hooks compact_auto / compact_idle | files under `$AOS_HOME/lib/agent/compact/` (impl) | no |
| butler B | a proc named `butler` under U (butler.md:11); only for the butler variant | yes |
| `aos-me` (command) | `$AOS_HOME/bin/aos-me` (attention/impl.md:43) | needs U |

## 2. Examples (exact file:line)

**R** (read-only, exit code from outside)
- `attention/main.md:90` `U attention ...` on a node without attention exits 2, first line `error: unknown call "attention ..."`.
- `attention/main-user.md:15` `next` without `--via` exits 2 ("to only look, use ls or get").
- `attention/standard.md:22-30` seven `bad format <rule>` rows, all judged by `U attention check ask|notify` (main.md:43: same exit code and first line as a real call, nothing queued, nothing counted).
- `image/main.md:46` / `:56` `--image` on an agent without image, or with a relative path or URL: exit 2 (rejected, nothing kept).
- `wca/main-session.md:19` `X wca session` prints `W TAB id`, or nothing with exit 0.
- `wca/as-wca.md:34` `X wca ext ls` prints nothing.
- `aos-mcp/readme.md:34` `aos-mcp` with no X and no `AOS_AGENT_SELF`: non-zero exit, does not start.

**T** (side effect / wait / cost)
- `attention/main.md:37` `ask` exits 3 and `notify` exits 0 and queue an item (changes the queue).
- `attention/main.md:49` `listen` exit 0 / 3 after S seconds / 1 with `withdrawn|dropped|expired|replaced|proxied`.
- `attention/butler.md:19` letters held for the butler up to a shipped 600 s.
- `compact/main.md:33` `X agent compact` pauses, asks the llm once (a real model call when the llm is real), replaces history.
- `compact/main.md:72` success prints `compacted 58 entries into 1, kept 7`.
- `tools-call/main.md:41-43` exit 0 with the tool's stdout, exit 4 when the tool ran and failed.
- `wca/long.md:11-18` forced compacting at exit 6, rerun, one compact per round.
- `image/image-gen.md:23` one line per drawn image after the answer (needs an llm that returns images).

**N** (not checkable from outside)
- `attention/readme.md:9` attention never asks a model, never rewrites words, never answers for the user.
- `attention/main-user.md:64` does not hold items back because the user is away.
- `attention/butler.md:53` a butler never authorizes anything.
- `compact/main.md:59` no `"round"` and no extra marker in the summary call (what the llm gets on stdin).
- `compact/main-detail.md:16` the exact stdin JSON of the summary call.
- `wca/main.md:49-53` how the adapter reads tool calls from the page's text.
- `wca/main-session.md:25-29` the match rule between sent history and the page ("how to compare is up to the implementation").
- `wca/impl.md:13-33` the paste layout (impl).
- `image/main.md:74` llm and hooks only read the copy; they do not change or delete it.

**F** (file/folder format)
- `attention/main-user.md:51-62` `U/user-state.json` keys `state`, `since`, `note`, `by`.
- `attention/standard.md:11` `standard.json` and `limits.json` live in `U/attention/`.
- `attention/impl.md:13-21` seven files in `X/attention/` (`items/<id>.json`, `state.json`, `ledger/<date>.jsonl`, `conf.json`, `line`, `.sock`).
- `wca/as-wca.md:22` `X/wca` has neither `.exec` nor `.sock`; `:36` default meta `S/wca/meta.json`.
- `image/impl.md:19-22` `X/agent/media/` named by 16 hex digits of content hash, files read-only, folder not created if unused.
- `compact/main.md:17` list `compact` in `"ext"` of `S/agent/meta.json`; `compact/impl.md:16` `X/agent/compact_at`.

## 3. Problems for "convert all of it to decl"

(a) **Same word, more than one kind.**
- attention is reached by `U attention ...`; a node without it answers `unknown call` exit 2 (main.md:90). That is the same answer every proc gives to any unknown word, so `aos req X attention nosuch` exit 2 passes on a node WITH attention too. The check must use a real word (`status`, `ls`) and first learn carry.
- `wca` check on a non-wca returns "a non-zero exit code" (as-wca.md:16): not exit 2, so any dead or wrong proc passes this require. `X wca ext ls` prints nothing (as-wca.md:34): silent exit 0 is what an empty list of ANY level's `ext ls` does; also passes for a kernel that has an `ext` word.
- `status`, `ls`, `get`, `rm`, `answer` are common words; `U agent status` also shows a `user-state` line (main-user.md:60) next to `U attention status` first line (main.md:61). Both answer on one node.
- `X agent llm` (wca/main.md:13) is the same word on eca, wca and plain agents; only the printed path says "webchat".
- `agent tools ls`, `agent compact`, `agent ext ls` are agent words; on a kernel/eca the same word may or may not exist. Not stated in this subtree whether a kernel exits 2 on them.

(b) **Rules that only hold while running / need a model / network / 2nd machine.**
- Model: compact summary (compact/main.md:57), whole of wca (needs a real web page behind W; wca/main.md:11, long.md), image-gen (llm must return images, image-gen.md:11). A stub llm could stand in for compact/image; wca needs a webchat page or a fake W.
- Network: wca needs the page chat. No second machine in this subtree.
- Stop/start: attention as-attention.md:62, compact/main.md:27, tools-call/main.md:27, image/main.md:40 all want a restart of X (T).

(c) **Rules about file formats / code layout** (F, 42): `U/attention/*`, `user-state.json`, `X/wca/`, `X/agent/media/`, `S/*/meta.json`. attention/impl.md is mostly a folder layout (10 of 34). Also where code lives: `lib/agent/attention`, `lib/agent/wca`, `lib/agent/compact/` ("Runnable files: none", attention/readme.md:30).

(d) **Prose with nothing checkable**: attention/readme.md (2 N), wca/impl.md (all 16 are paste layout/text, N), wca/scope.md (6 of 8 N), compact "No automatic compacting" (main.md:95-99: 5 N), tools-call/main.md:63 ("anyone who can say may call") and :69 (advice), llm-self/readme.md:40-42 (the llm writes `--from` itself).

(e) **Existing decl.json in this subtree**: none (`find` for `decl*`/`.decl*` in all seven folders: nothing). (The only v1 decl nearby is `base/ext/decl.json`, outside my subtree.)

(f) **Conformance statements and tests.**
- `attention/main.md:43` and `standard.md:32`: `check` judges only, "the rules are fixed and no model is asked, so the same item is always judged the same, and `check` tells beforehand" — a built-in dry run; the 7 `bad format` rows and the 8 `note` rows can be checked without queuing. Good fit for R.
- Each readme says "Runnable files: none." (attention/readme.md:30, compact/readme.md:23, image/readme.md:25, tools-call/readme.md:21, wca/readme.md:35).
- Tests in `proto9/test/`: none for this subtree. `test/llm/edge.sh` is about `oaicli.body_text` and `hook_seal`; `test/eca/peek-llm.sh` is eca; `test/decl` is the decl reader; `test/ns` is the namespace start.
- No page here says "`ok` means only what can be measured".

(g) **Expensive or slow to check (> 2 s limit, or a model).**
- attention: butler wait 600 s (butler.md:19; main.md:49 `listen -t S`), sweep every 15 s / 2 s (impl.md:58), items kept 3/30/90 days (impl.md:23,27), `--by` expiry.
- compact: any call to the real llm (main.md:57), timeout (main.md:63), 12 entries after summary (impl.md:18), idle timer 1 h (impl.md:22).
- wca: every model/page round; webchat limit by characters (long.md:11-13: needs a big paste).
- tools-call: kill allows up to 5 s at stop (main.md:27).
- aos-mcp: needs an MCP client conversation in a require (initialize, tools/list): possible read-only but longer than one `grep` line.

## Extension-presence notes (what a check must find out first)
- Every extension page: "carries X?" `X agent ext ls | grep -qx compact` (etc.). Rules for absence exist too: image/main.md:44-48, image-gen.md:50-56 ("A model returns images without image" — object WITHOUT image, with llm returning images), attention main.md:88-90, wca as-wca.md:16.
- aos-mcp needs tools-call too (aos-mcp/readme.md:17).
- wca relies on llm-self and compact; without compact it "gives a one-line warning at start" (as-wca.md:37). Its adapter works only if `AOS_AGENT_SELF` exists (main.md:29); without it there is a second mode (main.md:31-37, throwaway).
- attention "meant for the one node whose llm is the user... nobody checks that" (as-attention.md:11): no way to ask which node is the user node besides `AOS_USER_KERNEL` or "nearest `kernel/procs/user`" (as-attention.md:49,56).
- attention butler rules (butler.md, 27 rules, 21 T) only apply when a butler runs under U (butler.md:11).
- attention/impl.md:43 `aos-me` command is one more program, not an object; its rows (7) all call attention (T).

## 4. Rough share per object kind (rules, %)

| kind | rules | R% | T% | N% | F% |
|---|---|---|---|---|---|
| attention (7 files; butler variant 27 incl.) | 235 | 24 | 51 | 17 | 8 |
| &nbsp;&nbsp;attention without butler/impl | 174 | 33 | 47 | 16 | 5 |
| wca (8 files) | 130 | 11 | 35 | 50 | 5 |
| compact (4 files) | 70 | 4 | 67 | 20 | 9 |
| image (4 files) | 83 | 17 | 55 | 19 | 8 |
| tools-call (2 files) | 34 | 9 | 65 | 21 | 6 |
| llm-self (1 file) | 10 | 10 | 30 | 50 | 10 |
| aos-mcp (1 file) | 13 | 31 | 54 | 8 | 8 |
| **all** | **575** | **17** | **50** | **26** | **7** |

Reading: only ~17% of rules in this subtree are read-only exit-code checks; half need side effects, waits, restarts or a model. The R rules are concentrated in attention (`check` dry run, exit 2 forms, `unknown call`) and the image door refusals.
