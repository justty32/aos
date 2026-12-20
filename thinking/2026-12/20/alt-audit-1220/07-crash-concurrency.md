This file is part 1 of item 7 of alt-audit-1220: every persistent state file in proto9 (lib, plus tool/peer), with its writer, whether the write is atomic and whether one lock covers all writers. Findings are in 07-crash-concurrency-2.md.

# 07 crash consistency and concurrency: the state files

Scope: second pass on item 1, organized by state rather than by subtree. Not repeated here: 01-proc H1/M1/L5, 01-agent-core M1/L5, 01-agent-ext L6, 01-eca LOW-5, 01-eca-kernel #4, and 05-quality-dup's notes on temp names and missing fsync helpers.

Base facts the table relies on:
- `aosfile.write_file` (`lib/base/aosfile.py:8-25`) writes a temp file in the same folder, then calls `os.replace`. It never calls fsync, on the file or on the folder. The temp name is `.<name>.tmp` unless `unique=True`. When two processes write the same path, the second `open(tmp,'w')` truncates the first one's temp file, and the loser's `os.replace` raises `FileNotFoundError`, which is re-raised.
- In proto9, fsync appears only in `lib/base/aoslimit.py:60` and `tool/quotes/lib/aosquotes/append.py:97`.
- Spec: `proto9/spec/impl/main.md:106-108` says "write a temporary file in the same folder, then rename it over the old file. Readers see either complete version, never a partial one." Without fsync, that holds after `kill -9` but not after a power loss on file systems that do not flush data before a rename. ext4's `auto_da_alloc` mostly covers this case; xfs and others do not.
- Python `open(...,'a')` uses O_APPEND. All appenders found write one line per `write()` call, so concurrent appenders do not interleave lines. The risk is size rotation, not interleaving.

Columns: atomic = temp+rename (y), in-place truncate (n), or append (app). lock = what serializes all writers. "unreadable at start" = what the reader does with an empty or half-written file.

| state | writer | atomic | lock | unreadable at start |
|---|---|---|---|---|
| K/kernel/registry.json | `proc/kernel/kernreg.py:110-134` | y (0600, no fsync) | `k.lock` + K/kernel/pid flock | refuses to start, file left (`kernreg.py:84-104`) |
| K/kernel/rename.json | `kernreg.py:186-194` | y | `k.lock` | logged, left (`:148-170`) |
| K/kernel/pid | `kernold.py:169-191` | n (pwrite under flock) | flock | the flock is the truth |
| P/ns/list.json | `proc/ns/kernnsrec.py:30-44` | y (dir_fd) | kernel lock | refuses (spec ns/kernel.md:76) |
| P/state, K/state | `proc/proclib.py:60-63`, `kerntop.py:26` | y | none (one thread) | display only |
| llm / webchat hooks file | `proc/hook/prochook.py:41-42` | y | `self.cv` | silently `{}` (01-proc L5) |
| X/log | trimmed in place at open `base/aoslog.py:36-45`; appended `aoslogfind.py:36-55` | n / app | none | n/a |
| X/agent/save.json (history, mailbox + `next`, goal, hooks, usage, stopped rounds, known, answers) | `agent/agentsave.py:34-51` | y (no fsync) | cv for the snapshot, `save_lock` for the write | **silently starts from source, deletes media, overwrites** (F1) |
| X/agent/status, X/state | `agent/agent_state.py:104-109` | y | cv | display; mail_gate reads line 1 |
| X/agent/media/&lt;hash&gt; | `agent/image/agentmedia.py:166-176` | y | cv + pending holds | gc'd when unreferenced |
| door/spool/*, mail/spool/* | `agent/mail/mailspool.py:141-176` (sender process) | y (unique, O_EXCL) | not needed | bad letter deleted + logged (spec mail main.md:62) |
| X/agent/timer/list.json | `agent/timer/timerproc:58-62` | y | `save_lock` + cv (`:59-61`) | logged, starts empty, overwritten (F1) |
| X/agent/mail-gate-told.json | `agent/mail/mailgaterules.py:66-71` | y | notify hooks run one at a time (`agenthook.py:41-54`) | reset to empty |
| X/user-state.json | `llm/userstate.py:30-38` | y, fixed temp (05) | none | afk |
| X/meta.json (ext lists) | `base/ext/extdomreg.py:78-87` (RMW keeps others' keys) | y | none | warning (spec) |
| X/attention/state.json | `agent/attention/attention_store.py:60-66` | y | `A.cv` (every call and the sweep) | **silently `{}`**; `next` repaired from items, but the mail/talk/sent/held maps are lost (F1) |
| X/attention/items/&lt;id&gt;.json | `attention_store.py:68-77` | y | `A.cv` | silently skipped (`:51-55`) |
| X/attention/ledger/&lt;day&gt;.jsonl, `line` | `attention_store.py:85-89`, `attention_core.py:79` | app / y | `A.cv` | bad lines skipped |
| L/llm/ledger/&lt;day&gt; | `llm/kernel/llmkledger.py:19-26` | app (one `os.write`) | `ledger_lock` | bad lines counted (spec tokens.md:57) |
| limits.json (llm, eca kernel, attention) | `base/aoslimit.py:51-66` | y + fsync | `self.lock` | refuses calls (spec limit/main.md:80) |
| L/llm/hold.json | `llm/kernel/llmkhold.py:69-78` | y | part's cv | fail-safe: held until go (`:51-57`) |
| X/llm/outbox.json | `llm/kernel/llmktell.py:51-60` | y | RLock | logged, letters lost |
| X/eca/session.json | `agent/eca/ecalib.py:61-62` | y, fixed temp | none (eca-llm and `eca open`) | '' (new conversation) |
| X/eca/claude/{said,lost,recap,system,compacted,settings-llm}.json | `eca/claude/ecaclaudellm.py:53-155`, `ecaclaudehook.py:41-52` | y, fixed temp | none (eca-llm and the CLI's hooks) | `{}` |
| X/eca/mcp.json, pi-aos-mcp.mjs | `agent/eca/ecaargv.py:19-35` | **n** (rewritten each start) | none | the CLI reads it at start |
| X/eca/usage.jsonl (+.1) | `agent/eca/ecallmusage.py:58-63` | app, rotation unlocked | none | n/a (F4) |
| X/eca/guard/log.jsonl (+.1) | `eca/guard/eca-guard-hook:89-106` | app, rotation unlocked | none | n/a (F4) |
| X/eca/steps/events.jsonl | `eca/steps/eca-steps-hook:122-158` | app; rotation under lock | `.lock`, unlocked after 2 s (known) | |
| X/eca/steps/view*.jsonl | `eca/steps/ecasteps.py:197-203` | y each; pair not together | none | derived, rebuilt |
| X/eca/a2a/events.jsonl | `eca/eca-a2a/ecaa2aevents.py:64-83` | app; restart = tmp + replace | `.lock`, unlocked after 2 s (known) | |
| X/eca/busy | `eca/eca-a2a/ecaa2a.py:37-58` | y | `.lock` (same fallback) | existence only; age checked only in mail_gate |
| X/eca/a2a/waiting | `eca/eca-a2a/ecaa2arun.py:56-57` | **n** | none | existence; `ecaa2aesc.py:55-61` returns '' on ValueError and leaves the mark |
| X/eca/interject/* | `eca/ecainterject.py:47-66` | y (one name per id) | none needed | |
| X/eca/slot | `eca/kernel/ecakslotfile.py:24-42` | y unique | none; removal is check-then-unlink | pid + start-time owner check |
| K/eca-kernel/ledger/&lt;day&gt; | `eca/kernel/ecakledger.py:28-33` | app | `ledger_lock` | |
| W/webchat/sessions.json | `webchat/wcsession.py:34-35` | y | cv (every caller holds it) | **silently reset and overwritten at load** (`:18-32`) (F1) |
| W/webchat/status, port, limit | `webchat/webchat:113-128` | y | cv | display |
| X/wca/session.json, X/wca/new | `agent/wca/wcllmrecord.py:36-42`, `wcllmsession.py:66` | y / empty mark | one round at a time | `{}`: new session |
| &lt;butler&gt;/leave.json | `agent/butler/butlerleavestate.py:49-52` (RMW from leave_set, leave_ask, leave_sail) | y | none | `{}` |
| &lt;butler&gt;/translated/&lt;n&gt;.md | `agent/butler/mailtranslate.py:139-141` | **n** | none | served as a cache (F5) |
| translated/ledger.jsonl, leave-log.jsonl | `butlerio.py:66-69` | app | none | |
| &lt;user&gt;/agent/mail_copy/copies.jsonl | `butler/mailcopy.py:95-148` | app | blocking flock | |
| peer state.json / hold.json / phase | `tool/peer/peerconf.py`, `peerhold.py:65-142`, `peerfile.py:41-50` | y | sync flock; **hold/go take none** | (F7) |

State held only in memory (no file, nothing to repair): the eca kernel queue and slot numbers, the llm kernel queue, an agent's `inbox` (01-agent-core M1), and the notify-hook queue (dropped at stop by design).
