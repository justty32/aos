This file is the decl-all-1220 reader's inventory of proto9/spec/llm/ (with the llm kernel) and webchat/: rules per page split into R/T/N/F, object kinds, examples and problems (hand counts, about ±10%).

# Inventory: proto9/spec/llm/ (incl. kernel/) and proto9/spec/webchat/

Bucket counts are my judgement from a full read; counts are approximate (±10%). Line numbers verified with `cat -n`.
Convention used: a check that needs a *model/page to answer* is T (with a note when a fake model would be enough). Checks that fail before any model/page is touched (bad argv, wrong model name, unknown id) are R.

## Table

| file | bytes | page kind | object kinds | rules | R | T | N | F |
|---|---|---|---|---|---|---|---|---|
| llm/readme.md | 2039 | index + command | llm (callable program) | 4 | 1 | 2 | 1 | 0 |
| llm/main.md | 4083 | command | llm (callable program) | 25 | 7 | 11 | 7 | 0 |
| llm/tooldef.md | 1687 | format (+command: `X tooldef`) | tooldef file / tool folder or executable | 14 | 2 | 2 | 4 | 6 |
| llm/media.md | 2098 | command | llm (image-taking program) | 14 | 8 | 2 | 4 | 0 |
| llm/image-gen.md | 3408 | command | llm (image-returning program) | 22 | 1 | 10 | 11 | 0 |
| llm/impl.md | 4355 | impl | llm programs (openai-text/-image/-image-gen, fake-llm, human-llm, hu) | 34 | 8 | 8 | 17 | 1 |
| llm/kernel/readme.md | 2314 | index | none (overview of llm kernel) | 0 | 0 | 0 | 0 | 0 |
| llm/kernel/main.md | 8142 | object | llm kernel (proc L) | 65 | 18 | 25 | 17 | 5 |
| llm/kernel/main-detail.md | 4746 | object (details) +format | llm kernel; L/meta.json | 32 | 15 | 2 | 12 | 3 |
| llm/kernel/queue.md | 5646 | object | llm kernel (queue/hold/drop) | 45 | 4 | 34 | 6 | 1 |
| llm/kernel/key.md | 2396 | object | llm kernel (key handling) | 18 | 0 | 4 | 13 | 1 |
| llm/kernel/tokens.md | 2349 | object +format | llm kernel; ledger files | 25 | 4 | 9 | 8 | 4 |
| llm/kernel/hook.md | 4955 | object | llm kernel (hooks) | 34 | 3 | 22 | 9 | 0 |
| llm/kernel/as-llm.md | 5202 | object | agent-that-carries-llm (X = agent+llm kernel) | 33 | 4 | 16 | 9 | 4 |
| llm/kernel/impl/readme.md | 938 | index (impl) | none | 0 | 0 | 0 | 0 | 0 |
| llm/kernel/impl/main.md | 8189 | impl +format | standard llm kernel; conf.json, limits.json, hold.json | 59 | 6 | 18 | 22 | 13 |
| llm/kernel/impl/notify.md | 7704 | impl | standard llm kernel (notices, quiet); notify.json, window.json | 59 | 1 | 46 | 9 | 3 |
| webchat/readme.md | 2033 | index | none (overview of webchat proc) | 0 | 0 | 0 | 0 | 0 |
| webchat/main.md | 5007 | object | webchat proc (W) | 35 | 8 | 18 | 7 | 2 |
| webchat/main-detail.md | 2453 | object (details) | webchat proc | 29 | 6 | 20 | 3 | 0 |
| webchat/main-stage.md | 2424 | object | webchat proc (keep-or-delete) | 18 | 0 | 16 | 2 | 0 |
| webchat/main-send.md | 6948 | object | webchat proc (`send`) | 59 | 10 | 38 | 11 | 0 |
| webchat/main-queue.md | 5204 | object | webchat proc (queue/limit/status) | 36 | 4 | 21 | 9 | 2 |
| webchat/optional.md | 2478 | object | webchat proc (features, models, reload-page) | 18 | 6 | 9 | 3 | 0 |
| webchat/hook.md | 2253 | object | webchat proc (hooks) | 18 | 3 | 13 | 2 | 0 |

(Files with 0 rules: the three index pages; the "Not required" notices in impl pages were not counted.)
There is NO decl.json / .decl.json / decl/ in either subtree (`find` for `*decl*` returned nothing).

## 1. Object kinds and what AOS_OBJ would be

- **llm (callable program)** — llm/readme, main, media, image-gen, impl. This is a *command*, not a running object (llm/main.md:13 says "may be a program run with exec ... or an object called by request"). X would be an **executable path** (e.g. `$AOS_HOME/lib/llm/fake-llm`, `openai-text`) or a recorded string of words (`aos req /abs/L llm call --model m`). Nothing needs to be "running"; each check *spawns* it with argv + stdin JSON and looks at exit code. Under the decl hard rule (only exit code counts) and 2 s per-require limit, an `X --model bad </dev/null; test $? -ne 0 -a $? -ne 3` style require is possible, but the "stdout explains in English" half is not visible to the checker. Needs a model call only for rules that expect exit 0 / a real reply (T). Checkable with a fake model: fake-llm (knows only `fake`, impl.md:44), `human-llm --mode ack`; text-only rejection of media (R) needs no model at all.
  - Real-model-cost rules: anything with exit 0 on a real upstream (`openai-*`), image generation (`openai-image-gen`), usage numbers, "drawing fails" paths. impl.md rules about `--url`/`--key-file` need a URL (an upstream or a local stub).
- **tooldef file / tool folder** — llm/tooldef.md. X is "the object to be used as a tool": an **executable file or a folder with an exec metatable**, plus an optional `X/tooldef.json` file. Read-only checks: `X tooldef` prints JSON with name/description/inputSchema (runs X's own code, so it is running a program, not a live proc); `tooldef.json` is a plain file (F). Calling X with JSON args on stdin (tooldef.md:28) runs the tool and may have side effects (T).
- **llm kernel (proc L)** — llm/kernel/main, main-detail, queue, key, tokens, hook. X = **path of a live kernel proc** (`/…/procs/N`, also written `L`), must be running (`.sock` open) for every R/T check. Example in spec: `/home/u/aos/run/root/kernel/procs/2` (kernel/main-detail.md:95).
- **agent that carries llm (X = agent + llm kernel)** — kernel/as-llm.md. X = **path of a live agent proc** that has `llm` in its list; answers `X llm …` and `X agent …`. Must be running. "X without llm" (as-llm.md:48) means the same X path answers `X llm …` with exit 2.
- **standard llm kernel (impl)** — kernel/impl/*. Same X as llm kernel plus its files (`X/llm/conf.json`, `limits.json`, `hold.json`, `notify.json`, `window.json`, `outbox.json`) — F checks work on those files, but they need the instance folder to exist.
- **webchat proc (W)** — all of webchat/. X = **path of a live proc** wrapping a logged-in browser page (`W webchat …`, `W/webchat/…` files). Almost everything needs the browser + network + a logged-in account (page connected). The only things that work with the page offline: calls rejected before queueing (bad argv, empty message, unknown id → 4, `send help`, `limit`, `queue` first line, `features`, `status` = `offline`).
- **hook registration** (kernel/hook.md, webchat/hook.md) — same X (L or W) plus a hook program the check must register; `add`/`rm` change state (T).
- **index / none** — llm/kernel/readme.md, impl/readme.md, webchat/readme.md.

## 2. Examples

**R** (read-only, exit code, nothing changed):
- llm/main.md:30-32 — unknown `--model`, or none required but absent → non-zero exit, not 3 (needs only a fake llm and an invalid name).
- llm/kernel/main.md:59-66 — `L llm models` lines `name TAB … TAB …`, `-j` one JSON per line with `name`, `media`, `media_out`, `about`.
- webchat/main.md:91 — `W webchat forget <unknown id>` → exit 4 (also main.md:79-82 `rm` unknown id → 4); webchat/main-send.md:28 two selection flags → exit 2.

**T** (side effects / waiting / model call):
- llm/kernel/queue.md:64-70 — `llm drop <number>`: caller gets exit 5, ledger line with `rc` 5; needs a call in flight.
- webchat/main-send.md:73-74 — `send -t S`: timeout queued → 1, after sending → 3 (waiting, page needed).
- llm/image-gen.md:46-49 — drawing fails: text + one English line, or non-zero; needs a model that fails drawing (fake image-gen model).

**N** (not checkable from outside):
- llm/kernel/key.md:18 — "Never include keys in argv, stdin, stdout, state, log, or files under L/llm/" (all-time negative; only partly sampled by test/llm/edge.py).
- llm/kernel/main.md:93 — "L does not inspect them" (extra keys passed unchanged); llm/main.md:67 "Check the whole history as received, before the llm trims any message" (internal order).
- webchat/main.md:36 — "W stores no conversation content"; webchat/main-send.md:19 "W decides when an answer is complete".

**F** (file/folder format):
- llm/tooldef.md:23 — name 1-64 chars of `[A-Za-z0-9_-]`; tooldef.md:19-21 description JSON has name/description/inputSchema.
- llm/kernel/tokens.md:21 — ledger line keys `t, from, preset, model, in, out, sec, rc` (`L/llm/ledger/<YYYY-MM-DD>`).
- llm/kernel/impl/main.md:87 — `L/llm/hold.json` keys `who, since, until, reason`; webchat/main-queue.md:71 `W/webchat/limit` same content as `limit`.

## 3. Problems for "convert all of it to decl"

(a) **Same word, more than one kind.**
- `L llm …` is answered by both a standalone llm kernel and an agent carrying llm (kernel/as-llm.md:19: "X answers `X llm …` ... with the same words, files, and exit codes as an llm kernel that is a proc of its own"). A require like `aos req "$AOS_OBJ" llm models` passes on either; nothing in the spec distinguishes "is a kernel proc" from "is an agent that carries llm" (as-llm.md:11 says explicitly it is one object with both domains).
- `X llm …` on an object WITHOUT llm exits 2 (as-llm.md:48), and kernel/main.md:15 says the llm kernel has no `exec/kill/ls/procs` (those would presumably exit 2 too, as unknown calls). So "exits 2 on an unknown word" holds for the llm kernel, the agent, and any proc — a negative check can pass on the wrong object.
- `status` exists three times with the same first-line vocabulary: `llm status` (idle/busy/stopping, main.md:34), `webchat status` (offline/idle/busy/stopping, main-queue.md:84-89), proc `state`. `help` is not defined on any page in this subtree except `webchat send help` (webchat/main-detail.md:17, follows base help).
- Exit-code vocabulary collides: llm exit 3 = "accepted, no answer yet" (llm/main.md:59) vs webchat exit 3 = "sent but no complete answer" (webchat/main-send.md:97, 114-116); llm kernel 5 = blocked (kernel/hook.md:56) vs webchat 5 = person must intervene (main-send.md:99). Same number, different meaning, so one decl cannot assert "exit 5" generically.
- Hook usage lines (`hook <event> add|rm|ls`, `hook ls [-a]`) are identical in shape for L (kernel/hook.md:14-17) and W (webchat/hook.md:14-17) and for any proc (aos-spec/proc/hook).

(b) **Only hold while running / need model / network / second machine.**
- All kernel and webchat rules need a live proc; llm rules need an executable. No rule needs a second machine.
- Model call: llm/main.md:49-59 (replies, exit 0/3), llm/media.md:29 (media reach the model), llm/image-gen.md:11-49, kernel/main.md:91-93, kernel/tokens.md:11 (usage from upstream), impl.md openai-* rows. Fake model suffices for most: fake-llm (impl.md:44) / a stub upstream URL (`--url`, impl.md:29). Images-out rules need a fake that returns images — fake-llm is not documented to do that.
- Network: impl.md:29, 38 (10 s connect), kernel/impl/main.md:20 (`openai` url).
- Browser/login/page (all webchat): send (main-send.md:13-17), conversation open/delete (main.md:75-84), `models` (optional.md:34), `reload-page` (optional.md:38-43), `offline` status (main-queue.md:86), login expired/human verification (main-detail.md:57-59), effort button (main-detail.md:22).

(c) **Rules really about file formats / code layout.**
- llm/tooldef.md (file format of tooldef.json and description JSON, mostly F).
- Kernel files: `L/llm/status`, `models`, `presets`, `ledger/<date>`, `meta.json` (main-detail.md:13), `hold.json`, `limits.json`, `conf.json` (impl/main.md:13-24, 8-row key table), `notify.json`, `window.json`, `outbox.json` (impl/notify.md:84-103).
- webchat: `W/webchat/limit`, `W/webchat/status`, log line prefix `<time> webchat: …` (main.md:44). Implementation location stated: `proto9/lib/webchat`, `proto9/lib/llm/kernel` (readme.md:27, impl/readme.md:16) but nothing says it must be checked.

(d) **Guides/prose with nothing checkable.** llm/kernel/readme.md, llm/kernel/impl/readme.md, webchat/readme.md (zero rules). llm/readme.md has 4 rules, mostly restating main. Large parts of key.md (13 of 18 rules N) and image-gen.md (11 of 22) are prose on intent/ownership of files.

(e) **Existing decl.json (v1):** none in either subtree.

(f) **Existing conformance wording and tests.** No spec page in this subtree says how conformance is checked, and no "`ok` means only what can be measured" sentence (grep for "measured"/"conform" returned nothing). Pages say "Runnable files: none" (llm/readme.md:32, kernel/readme.md:28, webchat/readme.md:27, impl/readme.md:16). Existing tests: `proto9/test/llm/edge.sh` + `edge.py` — harness `llm-edge`: a UTF-16 JSON error body must not leak the key written with escapes (covers kernel/key.md:46-47 masking) and `hook_seal` must not hang on a stuck lookup; runs against python libs under `<home>/lib`, no kernel, no model. No tests for webchat or the kernel queue/hold/drop/notify under proto9/test (dirs there: decl, eca, llm, ns). (Reported only; I did not run anything.)

(g) **Expensive / slow to check.**
- Waiting: any `-t` timeout (main-send.md:71-74), hold with duration (queue.md:44), notify thresholds (impl/notify.md:23-29, 180/600 s windows; 30 min/6 h letters at :77-79), outbox retry 60 s (:84), `ledger` 1-hour file retention (image-gen.md:24; impl.md:48), notification retry 1 s, connect timeout 10 s (impl.md:38) — all above the 2 s limit, all T.
- Many kernel rules need N concurrent calls held open (queue/drop/move_to/limit): need a slow fake model.
- Real model cost: any exit-0 check against `openai-*`; image gen.
- Webchat: every conversation-lifecycle check opens and deletes a real page conversation on a real site (rate/cost/ban risk; limits exist at main-queue.md:40-55).

## 4. Rough share per object kind (of counted rules)

| kind | rules | R% | T% | N% | F% |
|---|---|---|---|---|---|
| llm interface (llm/ top, incl. tooldef, impl.md) | 113 | 24 | 31 | 39 | 6 |
| llm kernel spec (main, detail, queue, key, tokens, hook, as-llm) | 252 | 19 | 44 | 29 | 7 |
| llm kernel impl (impl/main, impl/notify) | 118 | 6 | 54 | 26 | 14 |
| webchat (all 7 pages) | 213 | 17 | 63 | 17 | 2 |
| whole subtree | 696 | 17 | 51 | 26 | 6 |

Notes / "?" items: bucket T was chosen for every rule whose only check is "make a call and see the reply" even when a fake model would be free (llm/main.md:39-53 stdin/stdout shape; ?could be R with fake-llm). Rows like "R" in kernel/main.md for `llm models` formats are only meaningful when ≥1 model is recorded (empty output passes vacuously). webchat `ls`/`queue` per-line formats are T because lines exist only with conversations/sends. hook usage lines counted R only for `ls`, T for `add/rm`.
