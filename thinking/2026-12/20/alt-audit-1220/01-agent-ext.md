Audit findings, item 1 part B (agent extensions: mail, timer, wca, image, aos-mcp, webchat, peer, butler sources) — code vs the English spec in proto9/spec.

# 01 agent extensions: code vs spec

Scope read end to end: `lib/agent/mail/*`, `lib/agent/timer/*`, `lib/agent/wca/*`, `lib/agent/image/agentmedia.py` (+ the reply path in `lib/agent/agentround.py`), `lib/agent/aos-mcp/aos-mcp`, `lib/webchat/*`, `tool/peer/{peer,peersync,peerload,peerunload,peerhold,peergit,peeraddr}.py`, the `src/` sources named in the task. Butler (`lib/agent/butler`) has no spec folder; only its use of mail was checked (it goes through `agent mail send/ls`, fine).

## HIGH

### H1. `mail send` never runs the receiver's delivery program; it writes into a private "door" instead
- Spec: `proto9/spec/agent/mail/main/main.md:44-49` "the sending side runs R's delivery program … fixed at `R/agent/mail/.exec`, with argv `put` … If the delivery program is missing or cannot run, delivery fails with a non-zero exit code. Try no other route."; `send.md:23` "Send by running R's delivery program (`R/agent/mail/.exec`, argv `put`)"; `main.md:16` a recipient may be "a folder that … holds that agent's delivery program".
- Code: `lib/agent/mail/agentmail.py:279` → `mailput.deliver` (`lib/agent/mail/mailput.py:143-147`) → `put_to` (`mailput.py:118-140`): walks `R/agent/mail/door/`, hands the letter to `door/.sock` or writes `door/spool/` itself. `.exec` is never looked at ("nothing of R's is run", `mailput.py:1`).
- What happens: (a) R = a spec-conforming folder holding only `R/agent/mail/.exec` (another implementation, or a hand-made forwarding folder per main.md:16) → `send --to R` fails, exit 1, "has no mail door … an agent from before mail 0.8.0" (`mailput.py:127`). (b) R whose `.exec` is missing or broken but which has `door/spool` → send succeeds, the opposite of "Try no other route". (c) Only proto9 agents and peer stubs (which grow a `door/` for this reason, `tool/peer/peerstub.py:4-6`) can receive. The mail spec never mentions a door; only `spec/agent/attention/as-attention.md:64` uses the word.
- Confidence: verified by reading.

### H2. Images returned by the model are ignored: the whole image-gen branch is unimplemented, including "do not drop them silently"
- Spec: `proto9/spec/agent/image/image-gen.md:11-17` "When the llm's reply carries `"media"`, the agent takes the images in … record them in the assistant entry's `"media"`"; `:23-30` one `[image png …B /abs/…]` line per image after the answer, and `"media"` in `done`; `:34-38` a bad returned image fails the call with `llm_failed` exit 0; `:52-56` without image: "Do not drop them silently: after the answer, add one line per image … Write the same line to X's log."
- Code: `lib/agent/agentround.py:170-202` reads `reply['text']` and `reply['calls']` only; the assistant entry is `{'role','text'[,'calls'|'ids']}` (`:194-197`). Nothing in `lib/agent` reads a reply's `"media"` (grep: the only `media` uses are user-side, `agentround.py:84,140`, `agenttalk.py`, `agenthist.py`).
- What happens: an llm that returns `{"text": "here", "calls": [], "media": [{"type":"image","mime":"image/png","path":"/tmp/x.png"}]}` → the answer is "here", no copy under `X/agent/media/`, no `[image …]` line, no `done` media, no log line — the silent drop the spec forbids, both with and without the image extension. Latent today only because no shipped llm returns images (see L5).
- Confidence: verified by reading.

## MED

### M1. wca adapter: with an empty tool list an `aos-calls` fence is taken as the final answer, not as calls
- Spec: `proto9/spec/agent/wca/main.md:49` "Two forms count as tool calls: a reply containing an `aos-calls` fence; …"; `:52` "Return names absent from the current list too; the adapter does not block them. The agent cannot find the tool and returns the error as that call's result"; `main-session.md:27` a page remembering an old list "cannot make a removed tool callable" (the aos side decides).
- Code: `lib/agent/wca/wcllmtext.py:203` `m = FENCE.search(text) if tools else None`; with `tools == []` both the fence and the bare form are skipped and `read_calls` returns `(text, [], None)` (`:213-214`).
- What happens: tools are removed mid-conversation (`tools rm`, `goal clear`), the page still answers "```aos-calls\n[{"name":"read_file","args":{…}}]\n```" → the round ends with that raw block as the answer, no call, no error result for the model, no warning. With one tool still listed, the same reply becomes a call that gets "no such tool" as the spec wants.
- Confidence: verified by reading.

## LOW

### L1. aos-mcp puts the tool's stderr into the MCP content (and into the `tools ls -j` parse)
- Spec: `proto9/spec/agent/aos-mcp/readme.md:42` "In both cases, the content is stdout from the call."
- Code: `lib/agent/aos-mcp/aos-mcp:54-55` `Popen(..., stdout=PIPE, stderr=subprocess.STDOUT)`; used for both `tools call` (`:124-127`) and `tools ls -j` (`:69`).
- What happens: anything `aos req` or the agent writes to stderr (a warning line) appears inside the tool result text; in `tools ls -j` a stderr line is silently skipped as non-JSON. Confidence: verified by reading.

### L2. aos-mcp sends `notifications/tools/list_changed` after the first call even when the list did not change
- Spec: `aos-mcp/readme.md:50` "If the list differs from the last one returned, send … `list_changed`."
- Code: `aos-mcp:90-97` `relist` compares with `self.shown`, which is `None` until a `tools/list` has been answered; `relist` also overwrites `self.shown` with the new list without it having been "returned".
- What happens: a client that calls a tool before ever listing (or reconnects) gets a spurious `list_changed` after its first call. Confidence: verified by reading.

### L3. `mail ls -j` overwrites a letter's own `"n"`, `"dir"`, `"seen"` keys
- Spec: `proto9/spec/agent/mail/main/send.md:47` "`-j`: one JSON per line (the unchanged letter plus its number, direction, and seen state)"; `main.md:27` "Any other keys may be added; the mailbox keeps them".
- Code: `lib/agent/mail/agentmail.py:182` `dict(l, n=…, dir=…, seen=…)`.
- What happens: a letter sent with `-j` `{"title":"x","n":"ticket-7"}` lists with `"n": 12` — the sender's key is lost in `ls -j` (still intact in `show -j`). Confidence: verified by reading.

### L4. Shipped sources without the default `mail_notify` hook
- Spec: `proto9/spec/agent/mail/main/event.md:21` "The shipped source registers a notify hook named `mail_notify` on `new_mail` by default."; `impl.md:11` "The shipped sources link it as `S/agent/hooks/new_mail/notify/mail_notify`."
- Code: present in `src/eca-butler`, `src/eca-claude`, `src/fsm-image`, `src/fsm-text`; absent in `src/human/agent/` (only `system.md`, `meta.json`, `llm`), `src/eca-translator/agent/hooks/` (only `done/`), `tool/peer/eca-peer/agent/`.
- What happens: letters to a human, translator or port agent raise `new_mail` but nobody is told; those agents must `ls` themselves. May be deliberate (no spec page for these sources), but it contradicts the rule as written. Confidence: verified by reading.

### L5. The spec's image-drawing llm and source do not exist
- Spec: `proto9/spec/llm/impl.md:19,48` `openai-image-gen`; `proto9/spec/llm/kernel/impl/main.md:21,34` `smart-and-can-draw-image` → `$AOS_HOME/src/fsm-image-gen`.
- Code: no `lib/llm/openai-image-gen`, no `src/fsm-image-gen` (only `fsm-image`, which takes images). Together with H2, nothing in the tree can produce or receive a drawn image. (llm/impl pages are lower weight; listed for H2's context.) Confidence: verified by `ls`.

### L6. A letter taken from the spool is unlinked before the mailbox holding it is saved
- Spec: `proto9/spec/agent/mail/main/main.md:68` "Exit code 0 from `put` means the letter was received"; `event.md:53-55` the mailbox is carried on.
- Code: `lib/agent/mail/mailspool.py:268` unlinks each spool file inside `spool_take`; the rows are appended in memory by `maildoor.py:96-99` and written by a later `save()` (`agent.py:95`, `agentcalls.py:26`, `agentmail.py:86`).
- What happens: a `kill -9` in that window loses letters whose sender already got exit 0, with no log line. Window is short (milliseconds). Confidence: verified by reading; impact suspected.

## Checked and found matching the spec (no finding)

mail: statuses, `put` checks, stopped-receiver spool and its one English line, numbering shared by in/out with ids allocated even without `--keep`, `--re`/`reply_to`/topic inheritance, `-j` forbidden keys, show/rm errors on an empty box, gone-after-reading, startup `new_mail` with `"unread"` after `started` and mail calls held until then, socks removed first on stop, `mail_notify` short names, `--from`, 5-item cap. timer: add/rm/ls shapes, `t<N>` without reuse, one-time removed on call, skip while running, `--missed once|skip`, one-time made up at start, `timer_failed` with null exit for cannot-be-called, no run before `started`, restart/give-up after 3, proc ends on agent's stdin EOF. wca: pending/answered record, four switch reasons, half-limit paste, 6 once a round then cut, 3→1, images → 5, throwaway for non-round calls, `wca session`/`new`. webchat: flag exclusivity, model/effort only with `--new`/`--throwaway`, too long 2, does not fit 6, offline 1/5 without queueing, max_sends counted at queue entry, named-session cap 5, tidy-up for named/unnamed/throwaway/`--keep`, restart settles undecided as unanswered, stopping replies. peer: action set and exit 2, sync order, one-sync lock returning 0, letters leave stubs only after push, FAILED bounces with `re` and `peer_note` loop guard, hold limit/chain, port agent may not replace or release another's hold.

## Unverified leads

- `webchat --from` accepts at most 256 characters (`lib/webchat/wcbase.py:115`, spec `webchat/main-queue.md:32`) while the wca adapter must give its endpoint as `--from` (`wca/main.md:25`); a deeply nested wca endpoint over 256 characters would fail every call with exit 2. Spec-level conflict; not reproduced.
- Timer with the wall clock set back: the timer proc only sees lateness (`lib/agent/timer/timerclock.py:28-31`), so a periodic timer waits until the clock catches up rather than treating it as "missed" (`timer/main.md:75` lists "the clock is set back"). The spec text is ambiguous about what should happen.
