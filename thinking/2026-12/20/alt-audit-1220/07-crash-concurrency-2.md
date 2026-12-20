This file is part 2 of item 7 of alt-audit-1220: the crash-consistency and concurrency findings, ranked by what is lost and how likely it is, plus answers to the six questions where nothing new was found.

# 07 crash consistency and concurrency: findings

## F1 MED: an unreadable save.json silently restarts the agent from its source, deletes its pictures, and is overwritten. Four other carried files do the same.
- Spec: `proto9/spec/agent/main/restart.md` ("Carry on from the instance"); `proto9/spec/agent/hook.md:111` "A restart that cannot read saved data and must start over from the source also counts as true"; `proto9/spec/impl/main.md:108` "Readers see either complete version, never a partial one"; `proto9/spec/agent/attention/as-attention.md:64` "no item appears twice".
- Code: `lib/agent/agentsave.py:53-62`: `restore()` returns False on any `OSError`/`ValueError` and logs nothing. `lib/agent/agent.py:61-66` logs only when the restore succeeds. `agent.py:66` `media_gc()` then deletes every picture in `X/agent/media/`, because the source's history points to none of them. The first `save()` (any call, `agentcalls.py:22-25`) replaces the damaged file. Compare `kernreg.read` (`lib/proc/kernel/kernreg.py:84-104`), which refuses to start and leaves the file, and `llmkhold` (`llmkhold.py:51-57`), which stays held.
- How the file becomes unreadable: `aosfile.write_file` has no fsync (`lib/base/aosfile.py:15-18`), so a power loss on a file system without ext4's rename heuristic can leave a zero-length `save.json`. A hand edit with a stray comma does the same.
- What is lost: the whole conversation, the mailbox and its `next` counter (numbers then restart at 1, against `mail/main/send.md:11` "continuing without reuse"), the goal, the agent's hooks, stopped rounds, and every copied picture. Nobody is told, and the evidence is gone after the first call.
- The same pattern (no refusal, no copy kept aside, overwritten by the next write):
  - `lib/agent/timer/timerproc:47-51`: logs one line, starts with no timers, and resets `n`, so `t<N>` names are given again. The butler's `leave-sail` timer is lost with the rest.
  - `lib/webchat/wcsession.py:18-32`: resets to `{'next': 1}` with no log, and `sessions_save()` at `:32` overwrites the file at once. Conversations still on the page are never deleted ("Who deletes"), and `s1` is reused.
  - `lib/agent/attention/attention_store.py:45`: `read_json(...) or {}`. `next` is rebuilt from the items, but `mail`/`talk`/`sent`/`held` are lost. Every letter in the next `unread` then becomes an item again, against as-attention.md:64. An unreadable item file is skipped with no word (`:51-55`).
  - Proc hooks files: already covered by 01-proc L5.
- Fix direction: on an unreadable carried file, rename it to `<name>.bad-<time>` and log one line before starting over. Add fsync (file, then folder) to `aosfile.write_file`, as `aoslimit.write_atomic` already does.
- Confidence: verified by reading. The power-loss path depends on the file system and was not run.

## F2 LOW: `mail send` takes a number and saves it only after delivery, so a kill -9 during delivery reuses the id the receiver already holds
- Spec: `proto9/spec/agent/mail/main/send.md:11` "one sequence … continuing without reuse"; `:13` "A sent letter's `"id"` is its number in the sender's mailbox."
- Code: `lib/agent/mail/agentmail.py:273` calls `mail_alloc()` under cv, then `:281` `deliver()` with no `save()` in between. The only save is in `agentcalls.py:22-25` (`finally: self.save()`), after the handler returns. `deliver` can take up to `CONNECT_WAIT + REPLY_WAIT` = 25 s (`mailput.py:20-21`). The receiver saves and answers 0 inside that window (`agentmail.py:76-88`).
- What happens: A sends to B, B takes letter `id 7` and saves it, and A is killed before its own save. After restart A's `next` is 7 again, so its next letter to B also carries `id 7`. B's replies to the first letter (`re: 7`) now point at the second one. `mail show` prints the wrong "re letter", and attention's receipt matching (`attention_user.py:89` `state['sent'][str(n)]`) attaches receipts to the wrong item. A graceful stop is not affected: the final `a.save()` (`agent.py:114`) writes the advanced `next`.
- Fix: call `self.save()` right after `mail_alloc()` in `mail_send`.
- Confidence: verified by reading.

## F3 LOW: a `mail send` still in flight when the agent stops is cut off after about 2 s even though the letter was delivered; `--keep` loses the copy, and the caller is invited to send again
- Spec: `proto9/spec/proc/main.md:24` "answer the pending calls before stopping … so no caller gets a 125 without an end frame"; `mail/main/send.md:35` "Nothing was sent or kept on your side; send again if needed".
- Code: `lib/agent/agent.py:110` `L.stop_serving_all(srvs, 2)` waits 2 s for calls in flight. After the hooks and screen waits it saves (`:114`) and returns. The serving threads are daemon threads (`base/req/aosserve.py`), and `deliver` is not cancelled by stop, so it can run up to 25 s (`mailput.py:20-21`).
- What happens: while B is slow (starting, waiting in `self.up.wait`, `agentmail.py:61`), `A ctl stop` arrives during `A agent mail send --keep --to B`. A exits while the thread is still in `deliver`. B then takes the letter. The caller gets EOF with no end frame (125) and a "not sent" reading, so it sends again and B gets the letter twice. The `--keep` row (`agentmail.py:295-296`) is added after the final save, or never. This is not the tool-call case in 01-tool-2 L3.
- Confidence: verified by reading. Timing depends on B.

## F4 LOW: two log rotations run without a lock; a double rename at the size limit replaces the full `.1` file with a nearly empty one
- Spec: `proto9/spec/agent/eca/impl/guard.md:19` "past 8 MiB it becomes `log.1.jsonl`"; `proto9/spec/agent/eca/ledger.md:21` "rename it to `X/eca/usage.jsonl.1` (replacing any old `.1`, so only one is kept)".
- Code: `lib/agent/eca/guard/eca-guard-hook:99-100` and `lib/agent/eca/ecallmusage.py:60-61` run `if size > MAX: os.replace(f, f + '.1')` with no lock. The steps hook does the same step under `.lock` (`eca-steps-hook:126` "so hooks at the same time neither break a line nor lose the file"), which shows that concurrent hooks are expected. Claude Code runs PreToolUse hooks for parallel tool calls at the same time.
- What happens: hooks H1 and H2 both see `log.jsonl` over 8 MiB. H1 renames it to `log.1.jsonl` and appends one line to a new `log.jsonl`. H2 then renames that one-line file over `log.1.jsonl`, and the previous 8 MiB of guard verdicts (the audit trail of blocked and allowed commands) are gone. `usage.jsonl` behaves the same when two eca-llm calls overlap (possible: 01-eca MED-1).
- Confidence: verified by reading. The window is narrow and only open at the rollover.

## F5 LOW: the butler's translation cache is written in place, so a cut or failed write is served as "translated before" from then on
- Spec: `proto9/spec/impl/main.md:106-108` (replace, do not overwrite in place).
- Code: `lib/agent/butler/mailtranslate.py:140-141` `open(saved, 'w')` then `fh.write(body)`. The reader at `:111-113` treats any existing file as the finished translation.
- What happens: the tool is killed at its time limit, or the disk fills, between the truncate and the write. Every later `translate <n>` answers `translated before (kept in …)` with an empty or cut body, and the butler writes its note from that. Two translates of the same letter at once both call the model; the second truncates the file while the first's reader may see it empty.
- Confidence: verified by reading.
