This file is the dead-code and error-handling smell audit of proto9 (item 5, parts 3 and 4): unreferenced definitions and imports, orphan files, decl.json vs handlers, then swallowed errors, mutable defaults and subprocess calls without a timeout.

# 05 quality: dead code and smells

Rules: `proto9/spec/impl/py/main.md:68` "Catch the class you expect ... Do not use bare `except:` or continue after `except Exception:`: this disguises bugs as expected failures. Let bugs reach the top and leave a trace in the log."; `proto9/spec/impl/main.md:96` "No silent fallback: If a program cannot do what was asked, fail and explain. Do not silently substitute another action"; `py/main.md:78` "Set a `timeout` if the other side might never answer."

## Part 3: dead code

### How candidates were found and ruled out
- Script `/tmp/aud5/dead2.py` (python3 -I, read-only): for all 3,255 top-level and class-level names (def, class, method, module variable) in the in-scope `.py` and `#!/usr/bin/env python` files, count the uses as a NAME token or as an exact short string (`'name'`) in every non-`.md` file of `proto9` (python via `tokenize`, so comments and docstrings do not count; shell, json, `.exec` as plain text), minus the number of definitions of that name. Zero left = candidate. A second pass handled names defined in several modules: a candidate when no other file mentions both the name and the module stem.
- Dynamic dispatch checked by hand: `kerncalls.py:95` calls `getattr(self, 'c_' + sub)` (so `c_start/c_wake/c_sleep/c_kill` are live); `agentext.py:77` calls `getattr(self, n + '_take_on')` for `n in PLUGS = ('attention', 'llm')` (so `llm_take_on/off`, `attention_take_on/off` are live); `aosserve.py:97 readinto` is the `io.RawIOBase` protocol; `aoslib.py` re-exports by `from x import *` and callers use `L.<name>` (a token match, so those count as used); entry names go through `aospath.PROGS`, decl.json and shell, searched as text.
- Not covered: methods whose name is also used elsewhere (a dead `close` or `log` hides behind a live one); shell functions were checked (none unused).

### LOW  definitions nobody references
- `lib/base/cmd/aosops.py:215` `describe(p)`: a plan-to-sentence function; only its definition exists in `proto9` (the other `describe` functions in `tool/p9ft/ctl.py:14` and `aos_blueprint_src.py:30` are unrelated).
- `lib/agent/attention/attention_limit.py:64` `name_of(i, row)`: no caller.
- `lib/agent/eca/steps/ecashellparse.py:32` `skip_balanced`: only a comment on `skip_scan` (`:50`) names it.
- `lib/agent/attention/attention_show.py:10` `WIDTH = 72`: unused constant.
- `lib/base/aoshelp.py:14` `NOT_DONE, WRONG_CALL`: unused (`OK` on the same line is used). Spec `impl/main.md` wants every exit code "a named constant, once"; literals `1`/`2` are used at the call sites instead, so the constants are not what gives the codes their names.
- `tool/p9ft/fuselow.py:13` `FLUSH` opcode: part of the opcode table, unused.
- Unused imports (verified: never read in the file, not re-exported): `lib/proc/kernel/kernlib.py:16` `USAGE`; `lib/agent/eca/steps/ecashellparse.py:10` `META`; `lib/agent/eca/kernel/ecaklimit.py:6` `NAME`; `lib/agent/attention/attention_queue.py:6` `OPEN`; `lib/llm/kernel/llmkbase.py:7` `to_num` (its comment says "here for the ones that import them from llmkbase": none does); `tool/p9ft/fuselow.py:10` `fcntl`.
Confidence: verified by script, then each by `grep` for the name across `proto9`.

### Result: nothing else
- Unreachable code after `return/raise/continue/break` in the same block: **none** (AST scan of all in-scope files). `if/while <constant>`: only `while True`.
- Files nothing imports or runs: **none**. Every module is imported or named in `aospath.PROGS`/shell; `test/fit/tree-*.sh` are found by the glob `tree-*.sh` in `test/fit/fitlib.sh:36`; `lib/agent/compact/compact_idle` and `tool/quotes/quotes-{put,same,committed}` are shipped by hand as sugar (`spec/agent/compact/impl.md:20`) and are referenced only from docs; `tool/lualib/examples/*.lua` are examples.
- decl.json vs handlers: the seven `decl.json` files and the 17 files under `spec/*/decl/` call `help`, `state`, `status`, `log`, `cwd [set]`, `src`, `ls`, `ext ls`, `hook ls|add|help`, `agent timer add|ls|help` and the peer words `help|ls|status|hold|go`. Each has a handler (`proclib.py:79-86` state/status/log; `agentcalls.py:46,63,71,74,77,214,236` cwd/ext/state/src/log/hook/timer; `tool/peer/peer:77` sync|ls|status|hold|go). I found no decl command without a handler. Handlers with no decl entry are not a code defect here (decl coverage is wave-based); not enumerated. Confidence: verified for the words above by reading; the list of words was extracted by a regex over `aos req|exec|help|which` in the json, so a command built by shell variable would be missed.

## Part 4: smells

### MED  `wcsession.sessions_load` turns a damaged `sessions.json` into an empty table and overwrites the file
`lib/webchat/wcsession.py:19-33`: `except (OSError, ValueError, AttributeError): self.sess = {'next': 1, 'sessions': {}}`, then the same function calls `self.sessions_save()` (`:33`). Input: `W/sessions.json` valid JSON of another shape (`[]`, or `{"sessions": 1}`) or half-edited by hand → every session record is dropped, the file is rewritten empty, `next` restarts at 1 (ids reused), and nothing is logged. Rule `impl/main.md:96` "No silent fallback". A missing file is the normal first start; a present but unreadable one is not. Confidence: verified by reading.

### MED  `prochook.hooks_load` forgets all hooks when the hooks file cannot be read
`lib/proc/hook/prochook.py:36-41`: `except (OSError, ValueError, AttributeError): self.hooks = {}`, no log line. Spec `proc/hook/main.md:40` "A flag given is kept with the hook, across restarts": a hook, including a blockable one, that was added is silently not there after the restart, and the next `hook add` rewrites the file without it (`hooks_save`, `:43`). Used by `webchat:41` and `llmkpart.py:70` (the llm kernel's `before_call` hooks gate calls). Confidence: verified by reading; whether a gate is among the lost hooks depends on the install.

### LOW  hook entries swallow every error and leave no trace
`lib/agent/eca/claude/ecaclaudehook.py:59-63`, `lib/agent/eca/eca-a2a/eca-a2a-hook:126-130` (`except Exception: pass`), `lib/agent/eca/steps/eca-steps-hook:266-270` and `lib/agent/eca/guard/eca-guard-hook:219-223` (`except BaseException: pass`, also `:207` around the log write). The reason is deliberate ("the CLI must not see a failing hook"), so this is not a spec breach, but `py/main.md:68` "leave a trace in the log": a bug in `eca-a2a-hook` or `ecaclaudehook` (a typo in a rarely used branch) is invisible, because nothing is written anywhere. The guard hook is the one that does leave a trace (a `verdict: error` row, `:200-201`). Also `BaseException` there catches `KeyboardInterrupt`/`SystemExit`. Confidence: verified by reading.

### LOW  `mailtranslate.conf` ignores a broken `translate.json`
`lib/agent/butler/mailtranslate.py:33-38`: `except (OSError, ValueError): pass` returns the defaults (timeout, model) when `butler/translate.json` is present but not JSON: the butler translates with the wrong model and says nothing. Same pattern, with a documented "no answer" return: `lib/llm/userstate.py:19-26` (a corrupt `user-state` reads as `afk, never set`, with no log line). Confidence: verified by reading.

### LOW  `llmknote._busy` hides a bug in the host
`lib/llm/kernel/llmknote.py:137-143`: `except Exception: return False` around the host's `busy()`; a raising `busy()` is read as "not busy" and its error is never logged. Confidence: verified by reading.

### LOW  `subprocess` without `timeout` on paths a hung peer can block
The AST scan listed 44 `Popen/run/communicate/wait` calls without `timeout=`; most are waits on a child the program owns and kills (`kernlib`, `ns-run`, `agenttimer`, `aos-inst`) or an LLM CLI whose limit the caller enforces (`ecallmrun.py:20`). The ones with nothing else bounding them:
- `tool/p9ft/aos-unmount:205` and `tool/p9ft/fuselow.py:85`: `fusermount3 -u` against a FUSE mount that may be stuck, while `aos-unmount` holds the flock on the parent folder (`:191`), so a second unmount/mount of that folder waits behind it.
- `tool/quotes/quotes-put:65,73` and `quotes-same:14`: `quotes append|get`, also unbounded; `quotes-same:17` then does `json.loads(p.stdout)[0]["quote"]` with no `try` (a failing `quotes get` prints a traceback, not the `error:` line the neighbours print).
- `lib/agent/aos-mcp/aos-mcp:54-64`: `aos req X ...` with `communicate(stdin)` and no timeout; only an explicit cancel from the MCP client ends it (`job['cancelled']` → `terminate`, `:60`). A hung agent proc blocks that MCP worker for good.
- `lib/agent/attention/me:35,109,142`: `aos req` with no timeout, and `req()` does not catch `OSError`. `me` is run by a person, and `attention next` waits by design, so left as LOW.
Confidence: verified by reading each call.

### Swallows that are fine
`test/llm/edge.py:105` (kill cleanup in a test), `tool/lib/aostool/toolio.py:36` (the excepthook's own print), `aosaspect.py:34,61` (documented "never raises"), `mail_gate:52` (stdin that is not JSON: the hook does nothing). Listed so nobody re-checks them.

### No findings
- Mutable default arguments: **none** in the in-scope files (AST scan of every `def` and `lambda`).
- Bare `except:`: **none**. `except Exception` / `BaseException`: 50 sites. 11 only `pass`/`return` (the hook entries, `llmknote.py:141`, `aosaspect.py:61`, `mail_gate:52`, `mailgatefree.py:53`, `test/llm/edge.py:105`, `toolio.py:36`); about 15 close or unlink and re-raise; the other 24 log, reply or turn the error into a value (`internal error:` reply at `aosserve.py:195`, `self.log(f'... failed ...')`, `return []`).

## Unverified leads
- `lib/agent/attention/attention_store.py:26` `parse_ts` accepts `'%Y-%m-%d'` (date only) and returns the day's start, so a malformed stamp that happens to be a date is read as midnight; not traced to a caller where this matters.
