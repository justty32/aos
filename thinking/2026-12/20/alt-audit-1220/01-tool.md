Audit findings for item 1 (the tool subtree: base tools, aostool lib, agenttools.py, aos-mcp, p9ft, blueprint, lualib, quotes) against the English spec and the tool docs; part 1 of 2.

# alt-audit-1220 / 01 — tool subtree (part 1)

Ranked by severity. "sub-auditor" means a helper agent verified it and I spot-read the code. Snippets ran only in `mktemp -d` folders under `/tmp`, with `AOS_AGENT_SELF` unset.

## HIGH

### H1. `aos-blueprint build` writes and deletes outside `--src` through a folder link in the base, even when the destination already exists
- Contract: `proto9/tool/blueprint/README.md:38`: 「已經在的只報不一樣（`differs`），從不改、不刪」. `README.md:39`: 「夾已經在就只比對」.
- Code: `proto9/tool/blueprint/aos_blueprint_src.py:113-127`. `_copy` copies a folder link as a link, and a target outside the base becomes absolute. `make()` (`:73-86`) always runs `_write` into the temp copy before it compares. `_write` (`:89-110`) then writes into `new/agent/...` with `_put_text`, `_remove`, `os.symlink` and `_edit_ext`.
- What happens: take a base whose `agent` is a link to `/T/outside/agent`, and call `src('mine', base, system='NEW\n', ext_add={'agent':['zz']})`. After `make()`, `/T/outside/agent/system.md` is `NEW` and `/T/outside/agent/meta.json` has `"zz"` added. This happens on every run, even when `dest` is already there. `tools_rm`/`hooks_rm` would delete real files through the link. No shipped `proto9/src` folder has such a link today.
- Confidence: sub-auditor ran a snippet; I read `make`, `_write` and `_copy`.

## MED

### M1. `tools call` adds "the agent stopped the tool" to any tool that exits 124 or 130 by itself
- Spec: `proto9/spec/agent/tools-call/main.md:42`: "Return what it already printed on stdout. If agent killed it, add an English explanation on a new line afterward."
- Code: `proto9/lib/agent/agenttools.py:202-207`. The test is `if rc in (124, 130)`, not "did we end it": `ev.is_set()` or the deadline passing is never checked.
- What happens: a tool `#!/bin/sh` / `exit 124` (for example a wrapper around `timeout(1)`, or a mail_* tool that passes an `aos req` 124/130 through, `proto9/tool/lib/aostool/mail.py:86`) runs for 10 ms. Called through `tools call`, its stdout gets the extra line `tools call: the agent stopped the tool (it ran out of its time (300 s)); it may have done part of it.` That line is false. `shelltool.py:11` already works around this.
- Confidence: verified by reading.

### M2. An outside call whose tool cannot be called fires no `tool` event
- Spec: `proto9/spec/agent/hook-tool.md:56`: "When the tool cannot be called … `tool` has `"ok"` false and `"exit"` null". `proto9/spec/agent/tools-call/main.md:35`: "find the tool → check inputSchema → `before_tool` … → run → `tool` event. Skip or add no steps."
- Code: `proto9/lib/agent/agenttools.py:194-195` returns before `self.fire('tool', …)` at `:198`. The model path at `:131-138` does fire it with `exit` None.
- What happens: a tool registered as `'$AOS_FOO/x'` with `AOS_FOO` unset (`CannotCall`), or with an unusable exec metatable, called through `tools call`, runs `before_tool` hooks but sends no `tool` event. The same call from the model sends one.
- Confidence: verified by reading.

### M3. The tooldef of a folder tool comes only from `tooldef.json`; `X tooldef` is never run, even with registered argv
- Spec: `proto9/spec/llm/tooldef.md:11-13`: "Run `X tooldef` … This comes first, whether X is a file or a folder … Read [tooldef.json] only when `X tooldef` exits non-zero or prints nothing. When both give a description, `X tooldef` wins." `proto9/spec/agent/main/detail.md:76`: "With argv: the description is read by running `<target> [argv...] tooldef` … For a folder, `tooldef.json` is the fallback".
- Code: `proto9/lib/base/aosdata.py:119-126`. For a folder it checks `runnable`, then reads `tooldef.json`. `argv` is ignored.
- What happens: a folder tool whose `.exec` prints its own tooldef (for example one that depends on argv), or that has both, gets the `tooldef.json` text. The documented contract `proto9/install/handbook/tool.md:17` repeats the code's rule ("A folder tool keeps it in `T/tooldef.json`"), not the spec's. This is allowed "at its own risk" only for the order; "X tooldef wins" is still broken.
- Confidence: verified by reading.

### M4. The shipped tools rely on `pattern`, which neither the agent nor the tools check
- Spec: `proto9/spec/agent/main/llm.md:74`: "check the arguments against inputSchema. If the check fails, return the error … and do not run the tool." The impl choice `proto9/spec/agent/impl.md:33` lists the keywords it knows, and `pattern` is not among them.
- Code: `proto9/lib/base/aosdata.py:64-111` (no `pattern`). `proto9/tool/lib/aostool/toolio.py:74-88` (top level only: type, enum, minimum). The tooldefs use `pattern` at `tool/base/leave_set/tooldef.json:9`, `mail_send/tooldef.json:22,32` and `mail_ls/tooldef.json:23`.
- What happens:
  - `leave_set {"time":"help"}` passes both checks. The tool runs `lib/agent/butler/leave_set help` (`leave_set:36-38`), which prints its usage and exits 0. The model sees success and no leave time is set.
  - `mail_send` with a TAB in `title` runs and fails inside `agent mail send`. Through `tools call` that gives exit 4 ("ran but failed") instead of "did not run" (`tools-call/main.md:43`).
- Confidence: verified by reading.

### M5. `list_dir` crashes on any folder holding a file name that is not UTF-8
- Contract: `proto9/tool/docs/02-fs-tools.md:12-13` gives the error codes for list_dir; a crash is not one of them, and the docs say listing has no limits.
- Code: `proto9/tool/lib/aostool/listdir.py:41` uses `os.listdir(str)`, which gives surrogate-escaped names. `fsguard.py:54` then calls `sys.stdout.write`, and strict UTF-8 raises.
- What happens: a folder with `bad\xffname` gives `list_dir: error: Crashed UnicodeEncodeError: … surrogates not allowed` and exit 1. None of the folder can be listed, and no paging helps.
- Confidence: verified by running.

### M6. `json_get`, `json_ls` and `index_view` have no special-file check and no time limit
- Contract: `proto9/tool/docs/02-fs-tools.md:12` gives read_file and list_dir a 15 s limit and the rule "read_file 只開一般檔 (… 不會讀 `/dev/zero` 讀不完)". The three json/index tools read paths too, with none of this.
- Code: `proto9/tool/lib/aostool/jsondoc.py:47-57` does `open(file).read()` with no `S_ISREG` check and no `fsguard`. `indexmd.py:17-21` and `index.py:103` are the same.
- What happens: `json_get {"path":"ff"}` on a fifo hung until my `timeout 20` killed it (exit 124). Under an agent it hangs 300 s. `{"path":"/dev/zero"}` reads NUL characters, which are valid UTF-8, into memory without end. A multi-GB JSON file is read whole, twice for `json_ls` (`jsondoc.py:190-191`).
- Confidence: the fifo hang was verified by running; `/dev/zero` was verified by reading (not run).

### M7. `write_file` leaves folders behind when the content cannot be encoded
- Contract: `proto9/tool/docs/02-fs-tools.md:11`: 「先空走一遍全過了才真的建夾寫檔，被擋的那次什麼都不留」.
- Code: `proto9/tool/lib/aostool/writefile.py:162-177`. The dry pass never encodes `content`. The real pass `walk` makes the folders (`:84`), then `content.encode("utf-8")` at `:177` raises on a lone surrogate.
- What happens: `{"path":"newdir/x.txt","content":"\ud800"}` (valid JSON) prints `write_file: error: Crashed UnicodeEncodeError …` and exits 1, and `newdir/` stays behind, empty.
- Confidence: verified by running.
