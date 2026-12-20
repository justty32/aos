This file continues 05-quality-dup.md (item 5, part 2): rotation, path containment, lock files, base re-exports and unverified leads.

# 05 quality: duplicated helpers (2)

### LOW  size limiting: four copies of "past N bytes, move to .1" and a base trim that is a different policy
`lib/agent/eca/steps/eca-steps-hook:147-148`, `lib/agent/eca/guard/eca-guard-hook:97-100`, `lib/agent/eca/ecallmusage.py:60-61`, `tool/peer/peerconf.py:116-117`. Same step (`if size > MAX: os.replace(f, f + '.1')`), written four ways. Differences: the two hooks use `os.lstat` and open with `O_NOFOLLOW`; `ecallmusage` and `peerconf` use `os.path.getsize` (follows links) and a plain `open(f, 'a')` (writes through a link planted at `usage.jsonl`/`log`). `aoslog.trim_fd` (`lib/base/aoslog.py:36-45`) is the proc-log policy (keep the last 64 KiB in place), a different policy, so these are not copies of it. No rotate helper in base. Confidence: verified by reading.

### LOW  path containment (`p == root or p.startswith(root + '/')`) written 10 times, with three different treatments of `/`
`lib/proc/ns/nslist.py:38` (`root == '/'` handled), `tool/lib/aostool/writefile.py:22` and `tool/p9ft/aos-mount:45` (`rstrip('/')`), `tool/p9ft/disk.py:41`, `tool/blueprint/aos_blueprint.py:285`, `aos_blueprint_run.py:177`, `aos_blueprint_src.py:135`, `lib/proc/kernel/aos-boot:126`, `lib/llm/kernel/llmkconf.py:132` (`startswith(real + '/')`, so a root of `/` never matches), `tool/peer/peeraddr.py:44`. Where the root can be `/` (a kernel at `/`) the unguarded forms say "outside" for everything. Not shown to be reachable in an install; the point is that the one helper that handles it (`nslist.under`) is not shared. Confidence: verified by reading; the `/` case is by inspection.

### LOW  lock files: five hand-rolled flock users, base has none
`lib/proc/kernel/kernold.py:170-215` (kernel pid lock, nonblocking), `lib/agent/butler/butlerio.py:72-82` (blocking, no timeout: a stuck holder hangs every butler program), `lib/agent/eca/eca-a2a/ecaa2aevents.py:88-100` and `lib/agent/eca/steps/eca-steps-hook:131-143` (nonblocking poll, `LOCK_S` timeout then proceeds unlocked), `tool/quotes/lib/aosquotes/append.py:77-85` (poll), `tool/peer/peerconf.py:132`, `tool/p9ft/aos-mount:281`/`aos-unmount:191` (blocking). The two `LOCK_S` copies are the same poll loop. Difference: only `butlerio.locked` and the two p9ft tools block forever. Confidence: verified by reading.

### LOW  base-internal: `aoslog.now_ts` is a wrapper, `aoslog` re-exports `aoslogfind` names it never uses
`lib/base/aoslog.py:10` imports `LOG_FIRST, LOG_SHOW_LINES, LOG_SHOW_BYTES, find_log, append_log, log_tail` only to re-export (comment: callers still reach them as `aoslog.<name>`); `lib/base/aosargs.py:9` and `ext/extdom.py:10-11` do the same. Intentional, but it means "who uses `aoslogfind`" cannot be answered by grep: `ecaclaudebase.py:46` and `ecallmusage.py:67` call `aoslog.append_log`. Confidence: verified by reading.

## Unverified leads

- `aosfile.write_file` uses a fixed temp name unless `unique=True`. Callers that may run in two processes at once without `unique`: `timerproc:62`, `mailgaterules.py:70`, `ecalib.py:62`, `attention_core.py:79`. Whether two of them can really run at once (hooks run through one worker?) was not traced.
- `aosfile.read_json` says "Never raises on the file"; a deeply nested file raises `RecursionError` on older Pythons (twelve other places catch it). On the installed Python 3.14 a 100,000-deep array parsed without error, so not reproduced.
