Audit findings for item 1 (the tool subtree), part 2 of 2: the rest of the MED findings (p9ft, blueprint), the LOW findings, and unverified leads.

# alt-audit-1220 / 01 — tool subtree (part 2)

## MED (continued)

### M8. Blueprint name checks accept a trailing newline
- Contract: `proto9/tool/blueprint/aos_blueprint.py:21-26`. NAME_RE and the other patterns stand for "letters, digits, _ - .".
- Code: the same lines. Each pattern ends in `$` and is used with `.match`, and in Python `$` also matches before a final `\n`.
- What happens: `src('evil\n', base)` makes a folder literally named `evil\n` under `--src`. Ext and env names such as `'k\n'` reach `aos` as argv.
- Confidence: sub-auditor ran a snippet.

### M9. A runtime error inside a blueprint exits 1 with a traceback, which means "build stopped part way"
- Contract: `proto9/tool/blueprint/aos-blueprint:17` ("1 build stopped part way … 2 bad use, bad blueprint"), `aos_blueprint.py:213-215` (load "never raises for a mistake in the file"), `README.md:37`.
- Code: `aos_blueprint.py:225` catches only `TypeError, NameError, ImportError, KeyError, AttributeError, ValueError`.
- What happens: a blueprint containing `x=1/0`, run with `aos-blueprint show bp.py root`, gives a `ZeroDivisionError` traceback and exit 1. A blueprint that calls `sys.exit(0)` gives exit 0 with nothing done.
- Confidence: sub-auditor ran it.

### M10. `p9ft.sh up`/`down` trust a stale `.pid`
- Contract: `proto9/tool/p9ft/README.md:22` 「已經掛著時：`up` 不帶選項＝印 `already up`」; `README.md:90`.
- Code: `proto9/tool/p9ft/p9ft.sh:17`. `alive()` is only `kill -0 $(cat $PIDF)`. Only `down` and a failed `up` remove the pid file.
- What happens: p9ft can end without `down` (SIGTERM, `fusermount3 -u`, kill -9) and the pid file stays. Once that pid is reused:
  - `up` prints `already up` and mounts nothing.
  - `down` SIGTERMs an unrelated process.
- Confidence: sub-auditor, by reading.

### M11. The p9ft watchdog never unmounts a mount point whose path has a space
- Contract: `proto9/tool/p9ft/README.md:90`: 「只砍 p9ft 本身的話，看門行程會自己卸」. `p9ft.sh:12-16` supports such paths.
- Code: `proto9/tool/p9ft/fuselow.py:53-58`. `is_mounted` compares the raw `/proc/mounts` field, still escaped as `\040`, to `mnt`. `mntinfo.unescape` exists but is not used. The same check is used at `p9ft:130`.
- What happens: `P9FT_MNT="/tmp/a b/mnt"`, then kill -9 p9ft. The watchdog decides "not mounted" and exits, leaving a dead mount (ENOTCONN).
- Confidence: sub-auditor, by reading.

### M12. `aos-unmount` hangs on a stuck (alive but not answering) p9ft and holds the folder lock while it does
- Contract: `proto9/tool/p9ft/README.md:86-88`. The fix it gives for "stuck" is `aos-unmount <掛載點>`.
- Code: `proto9/tool/p9ft/aos-unmount:189-194` takes a `flock`, then `mntinfo.py:43-44` runs `os.stat(mnt)` with no time limit. Attributes have a 0 s timeout (`fuselow.py:9`), and p9ft answers on one thread (`fuselow.py:218`).
- What happens: with p9ft stopped (Ctrl-Z, SIGSTOP), `aos-unmount`, even with `--lazy`, blocks before `fusermount3`. Every later `aos-mount`/`aos-unmount` in that folder waits on the lock.
- Confidence: sub-auditor read the code; the kernel's FUSE stat behaviour was not tested.

## LOW

### L1. `read_file` adds a newline the file does not have
- Contract: `proto9/tool/docs/01-tools.md:18` 「原樣印一個文字檔」; `proto9/tool/lib/aostool/readfile.py:6` 「印出來的就是檔案本身，不多一個字」.
- Code: `proto9/tool/lib/aostool/fsguard.py:54`.
- What happens: a 3-byte file `abc` prints `abc\n`. The model cannot tell whether the file ends with a newline, which matters before `write_file` append.
- Confidence: verified by running.

### L2. `list_dir` prints names with TAB or newline raw, which breaks its line format
- Contract: `proto9/tool/docs/01-tools.md:19`: 一行「名字 TAB 種類 TAB …」.
- Code: `proto9/tool/lib/aostool/listdir.py:16-36`.
- What happens: a file `a\nb` lists as two lines, `a` and `b<TAB>file<TAB>0 bytes`. The `N entries` count and offsets then no longer match the lines.
- Confidence: verified by running.

### L3. A `tools call` that starts just before `ctl stop` is not ended as stop says, and gets no explanation line
- Spec: `proto9/spec/agent/tools-call/main.md:27`: "Kill running tools, return 4 …". `:42`: "If agent killed it, add an English explanation".
- Code: `proto9/lib/agent/agenttools.py:146-169`. `stopping` is checked at `:147`. The cancel event goes into `self.ext` only at `:169`, after `tool_def`, which for a file tool runs `X tooldef` for up to 10 s, and `stopping` is not checked again. `agentctl.py:20` sets only the events already in `self.ext`.
- What happens: stop arrives inside that window. The tool still starts and is ended later by `kill_children` (`agenthook.py:206`) with a negative rc, so it returns 4 with no explanation line. Or it outlives the stop's own cancel.
- Confidence: verified by reading (timing-dependent).

### L4. The inputSchema check rejects `1.0` for `"integer"`
- Spec: `proto9/spec/agent/main/llm.md:74` (check against inputSchema; in JSON Schema, 1.0 is an integer).
- Code: `proto9/lib/base/aosdata.py:59`, and the same at `proto9/tool/lib/aostool/toolio.py:52-53`.
- What happens: `read_file {"path":"x","start":2.0}` gives `invalid arguments: $.start: expected integer`.
- Confidence: verified by reading.

### L5. aos-mcp's tool result is not only the call's stdout
- Spec: `proto9/spec/agent/aos-mcp/readme.md:42`: "In both cases, the content is stdout from the call."
- Code: `proto9/lib/agent/aos-mcp/aos-mcp:54-55` runs `aos req` with `stderr=subprocess.STDOUT`. `:125-126` puts its own line in when stdout is empty.
- What happens: `aos req`'s own stderr (for example "aos: … takes no requests" while X is stopped) and the replacement line end up in the MCP `content`.
- Confidence: verified by reading.

### L6. lualib accepts control characters it says it refuses
- Contract: `proto9/tool/lualib/README.md:175`: 「拒絕的字：…`aos.cmd` 字串、一行檔裡的控制字元（換行等）」.
- Code: `proto9/tool/lualib/aos.lua:88` and `:365-368` reject only `[\r\n%z]`.
- What happens: `aos.agent{llm="fake\027[31m\tx"}` is accepted, so ESC and TAB get into `agent/llm`.
- Confidence: sub-auditor ran `aos-lua --show`.

### L7. A blueprint hook name can climb out of `agent/hooks/`
- Code: `proto9/tool/blueprint/aos_blueprint.py:26` (`[A-Za-z0-9_.-]+` allows `..`); `aos_blueprint_src.py:101-108`.
- What happens: `hooks_add={'../notify/x': '/bin/true'}` writes `<src>/agent/notify/x`, and `hooks_rm` would delete there. Combined with H1 it reaches outside `--src`.
- Confidence: sub-auditor ran a snippet.

### L8. `p9ft.sh down` on a busy mount detaches it lazily, unlike its documentation and `aos-unmount`
- Contract: `proto9/tool/p9ft/README.md:89`: 「`p9ft.sh down` 卸不掉 …；有殼站在裡面時加 `-z`」.
- Code: `proto9/tool/p9ft/p9ft:154-161`, `fuselow.py:84` (`-u`, then `-u -z`).
- What happens: a shell standing inside is left in a dead folder, with no "busy" refusal.
- Confidence: sub-auditor, by reading.

## Checked, no finding
- write_file's path walk: `..`, absolute links, link chains, a link as the last part, hard links on append, and OwnBody. The dry walk blocks these before anything is made (except M7).
- shell: the env whitelist matches `01-tools.md:21`; `timeout` > 290 is refused; the signal exit code (`128 - rc`) is right.
- The quotes tools: one fixed root, `\r`/`\n` refused, and parts split only on `\n`.
- The tooldef `name` check, `--name` and `tools ls -j` leaving tools out; before_tool `-b` handling of `{"args"}` and its warning.

## Unverified leads
- Two p9ft mounts that hold links into each other could deadlock (each is single-threaded; `disk.py:41-43` avoids only its own mount).
- `disk.py:124-127`: there is a gap between the `S_ISREG` check and `open()` without `O_NONBLOCK`. A fifo swapped in at that moment would block p9ft's only thread.
- `tool/speccheck/lib/aosspeccheck/` holds only `__pycache__` and nothing under it is tracked by git, so there was no source to audit.
