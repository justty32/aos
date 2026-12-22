This report checks resource-framework Step 1 against the current proto9 library and specs.

## 1. Limits

`proto9/lib/base/aos_limit.py` is current; `aoslimit.py` not found on recheck. Functions: `num(v)` 13, `to_num(s)` 22, `fmt(v)` 32, `keys_why(row, more)` 39, `write_atomic(path, text)` 51. `LimitTable` (69): `__init__(self, folder)` 76, `row_why(self, row)` 80, `raw(self)` 83, `table(self)` 97, `snapshot(self)` 109, `ls_text(self)` 116, `set_max(self, number, value)` 129. `Broken` is the exception (9-10).

- Lines 5-6,39-47,97-107: `KEYS = ('cost', 'who', 'per', 'max', 'then')`; a row is "a JSON object with exactly the keys KEYS (and some of more)". The array is checked by `self.row_why(row)`. `proto9/spec/impl/std/limit/main.md:44-57`: `[{"cost": "out", "who": "each", "per": "day", "max": 200000, "then": "refuse"}]`. Extras: `MORE = ('model',)` in `proto9/lib/llm/kernel/llmklimit.py:14`; `MORE = ('cli', 'how')` in `proto9/lib/agent/eca/kernel/ecaklimit.py:10`.
- Shared selector: not found. `proto9/lib/agent/eca/kernel/ecakjudge.py:26-32`: `reading(row, e, held)` filters slots, then `return len(xs) + 1` for `running`, else `return sum(x[row['cost']] or 0 for x in xs)`. `proto9/lib/llm/kernel/llmklimit.py:91-109`: `Limits.judge` uses `self.running(row.get('model'), who) + 1`, `stdin_size`, or `self.used(row, who, now)` for held, per-call, or used. `proto9/lib/agent/attention/attention_limit.py:68-79`: `judge` uses `total = used if KIND[row['cost']] == 'used' else used + add`.
- **Same arithmetic, not a drop-in.** `thinking/2026-12/22/resource-framework-1222/design.md:158` says `limit_reading(row, used, cand=None)` is "as on 12-21". `thinking/2026-12/21/resource-framework-1221/design.md:137`: "the field named by the row's `"cost"` in `used`, plus the same field of `cand` when the caller passes it." Caller scopes operands and omits `cand` for used rows (cf. `proto9/spec/impl/std/limit/main.md:65`: "A held or per-call reading is over when its value including this call is over `max`").

## 2. Limit wording

`proto9/spec/impl/std/limit/main.md:13`: "Each cost keeps its own unit; do not combine costs into one number."

`proto9/spec/impl/std/limit/ways.md:25-35`:

> ## A cost interface
>
> An object can report readings by answering `readings` with one JSON line on stdout: keys name readings; values give numbers so far.
>
> ```
> {"calls": 12, "in": 48000, "out": 3100}
> ```
>
> - Cost between two moments is the difference between two answers. Subtract numeric readings; a nonnumeric reading defines how to compare two values.
> - Reported readings are unverified. A manager needing a reliable number measures it itself.
> - A program can supply a reading: run it without words, taking one number from stdout's last line. This covers costs that pass through no manager (reading time for text, the share of an account's quota used).

## 3. Common exit codes

`proto9/spec/base/call.md:72-84` (3 at line 79):

| Exit code | Meaning |
|---|---|
| 0 | Done. For a yes-or-no call: yes |
| 1 | Not done. For a yes-or-no call: no |
| 2 | The call is wrong: an unknown word, invalid argument, or refused call. Change it before sending again |
| 3 | Accepted, not finished yet. Do not send again |
| 4 and up | Defined by the domain's spec |
| 125, 126, 127 | Supplied on the caller's side: delivery or startup failed, or the reply was incomplete |

> - A domain may narrow the meaning of 1 and define codes from 4 upward. It cannot redefine 0, 2, or 3.
> - The called object does not return 125, 126, or 127 itself unless its spec names the case.

## 4. Code rules

`proto9/spec/impl/main.md`:
- 11-33: "One folder per program": entries, modules, run README; mirror spec paths. Thin entry: argv/stdin/env, call modules, print, return code. One job per module; imports down only, no entry imports/cycles. Host knows no plug; plug declares constant; top assembles. Find/reuse helpers; plan jobs/dependencies first.
- 37-53: "900 lines and 24 KB" including blanks/comments; split oversized changed files. Max 200 chars/line, no packing. Split by job, update callers, remove copies. Chinese docs: README 4 KB, others 8; agent-only English 12/24. Oversized docs: folder plus README with intro/parts table. Specs have own sizes.
- 57-66: "lowercase English, family prefix first"; hyphenated `aos-` commands; env uppercase with `_`, aos vars `AOS_`; use spec terms.
- 69-103: "Define every exit code used as a named constant, once." Zero succeeds; preserve fixed meanings. English messages, usage, logs, written text. Failure on spec's stream (proc stdout, `aos` one stderr line); name failure, value and remedy, not secrets. Validate argv/stdin/files once before changes; refusal changes nothing and says so. Explain expected failures with codes; traces/aborts for bugs. No silent substitution, dropping input or special-value fallback.
- 105-124: "Replace, do not overwrite in place": same-folder temp then rename. No installed-tree writes; cap append-only files. Stdlib first; look for open source before substantial code; MIT-compatible licenses (MIT/BSD/Apache), dependencies/reasons in README. Run success/failure, inspect codes/output, run available spec checker.
- 127-134: "Start every file with one sentence describing it (after `#!` in scripts)." Within 200 chars; update when job changes. Comments explain why, not work history; cite rule headings.

`proto9/spec/impl/py/main.md`:
- 11-23: executable entry named for command "without `.py`", optional leading `aos-`, `#!/usr/bin/env python3`. Modules `.py`, shared prefix; text says "using lowercase letters and digits without `-`"; current `aos_` practice in 5. Use real path, not cwd/`PYTHONPATH`.
- 25-45: `main(argv)` returns code; guard `sys.exit(main(sys.argv[1:]))`; no exit below main. "Importing only defines names": no argv/files/threads/output. Optional `__init__.py` package; entry outside.
- 47-75: installed `python3`, no venv/pip; explicit imports, wildcard only for re-export modules. Docstring states failure style: `(value, '')` / `(None, why)` (English), or module exception; entry/handler converts. "Catch the class you expect"; no bare catch or continuing after `except Exception:`. Let bugs leave traces; handlers/libraries do not exit.
- 79-112: subprocess argv list, no shell strings/`shell=True`; check codes, time out hangs. Explicit UTF-8; socket/pipe bytes until known text. Same-folder `os.replace`. `snake_case`, `CapWords`, `UPPER_CASE`, private `_`. Cross-module docstrings state "inputs, return values, and failures". Name meaningful constants at top with unit/reason. `python3 -m py_compile <file>` before checks.

## 5. Imports and inventory

`proto9/lib/README.md:11-20`: bare-name imports; add `aos_stat` to the documented `base/` row. Runtime module registry: not found. `proto9/lib/llm/kernel/llm-kernel:12-18`: entry walks up from its real path, runs `sys.path.insert(0, os.path.join(_L, 'base'))`, then `import aos_path`. `proto9/lib/base/aos_path.py:15-21,56-57`: `DIRS = ('base', ...` supplies folders prepended to `sys.path`; `PROGS` lists programs. `proto9/lib/llm/kernel/llmkused.py:5`: `from aos_limit import num`. `proto9/lib/base/aos_lib.py:1-4` re-exports names, not a registry.

## 6. Search

Targeted reads only; tree-wide first 20 not verified. `cost.json`, `aosstat`, `aos_stat`: not found in inspected paths.

`.cost`:

proto9/lib/agent/attention/attention_calls.py
proto9/lib/agent/attention/attention_fwd.py

`readings`:

proto9/lib/agent/attention/attention_calls.py
proto9/lib/agent/attention/attention_core.py
proto9/lib/agent/attention/attention_help.py
proto9/lib/agent/attention/attention_limit.py
proto9/lib/agent/eca/kernel/ecakjudge.py
proto9/lib/base/aos_limit.py
proto9/lib/llm/kernel/llmklimit.py
proto9/lib/llm/kernel/llmkused.py
proto9/spec-zh/agent/attention/main.md
proto9/spec-zh/impl/std/limit/ways.md
proto9/spec/agent/attention/main.md
proto9/spec/agent/eca/kernel/impl/main.md
proto9/spec/impl/std/limit/main.md
proto9/spec/impl/std/limit/ways.md
proto9/spec/llm/kernel/impl/main.md
