Audit findings for item 7 (areas not covered yet), part 2: p9ft / aos-mount / aos-unmount, tool/lualib, tool/quotes, tool/llm/llm-setup, example and blueprints, and the file tables of proto9/README, lib/README, tool/README and test/README against the disk; checked by reading and by runs on scratch folders under /tmp.

# alt-audit-1220 / 08 — p9ft, lualib, quotes, llm-setup, README tables

p9ft findings already in 01-tool-2 (M10 stale `.pid`, M11 a mount path with a space, M12 aos-unmount on a stopped p9ft, L8 lazy `p9ft.sh down`, L6 lualib control characters, M8/M9/L7/H1 blueprint) are not repeated. Nor are the README mismatches in 06 (M3, L2, L6).

The p9ft runs used a fake tree, not a kernel: `R/kernel/procs/{a,b}`, mounted with `tool/p9ft/p9ft --root R --view tree MNT` under `timeout 120`. It unmounted itself at the end (log: `unmounted …`).

## LOW

### L1. p9ft's memory grows without bound with every new name looked up in the mount; under p9ft.sh the log does too
- Code:
  - `tool/p9ft/fuselow.py:97-109`: `ids`/`paths` are never forgotten, and FORGET/BATCH_FORGET are dropped unanswered (`:17,234`).
  - `tree.py` `top_rule`/`warn_missing`: any parseable rule name (`have=x`, `@-have=x`) is a folder. Each new interface name adds to `checked` and logs one warning line.
  - `p9ft.sh:36` appends p9ft's output to `MNT.log` forever.
- Run: 90,000 `os.stat(MNT/@-have=xN)` took p9ft's RSS from 4 MB to 27 MB (after 30,000) and to 51 MB (after 90,000), about 0.4 KB a name. The log reached 10 MB. Plain browsing of real nodes also adds an id per path, never freed.
- Who can do it: only the mounting user (no `allow_other`), which includes that user's agents with a shell. A `find` over a big tree in a long-lived mount slowly does the same.
- Fix: answer FORGET by dropping ids whose lookup count reaches 0 (the kernel sends nlookup), and log a missing name at most N times.
- Confidence: verified by running.

### L2. `@state` is cut at 64 KiB without a word, and its size says 65536
- Doc: `tool/p9ft/README.md:44`: 「`@state`（真的 `X/state` 的**唯讀副本**」 ("a read-only copy"). The cap is only in a code comment (`disk.py:24`).
- Run: a 200,000-byte `state` gave `wc -c MNT/b/@state` = 65536 and `stat` size 65536.
- Effect: a reader cannot tell a cut copy from a whole one. `meta.json` is handled better (whole or absent, `tree.py:233-240`).
- Fix: serve `@state` whole-or-absent like `meta.json`, or say "first 64 KiB" in the README.
- Confidence: verified by running.

### L3. llm-setup with `AOS_HOME` unset or relative runs `./bin/aos` from the current folder
- Doc: `tool/llm/llm-setup:19` "AOS_HOME (required): the install X runs from".
- Code: `llm-setup:230-234` checks only `os.path.isfile(os.path.join(home, 'bin', 'aos'))`. With `home=''` that is `bin/aos`, relative to the cwd. `:50` then runs it, with `AOS_HOME=''` in its env (`:48`).
- Run: in a temp folder holding `bin/aos` (a script that prints its argv), `env -u AOS_HOME llm-setup --root /tmp/nonexist-root --repo … --conf …` printed `FAKE aos ran: req /tmp/nonexist-root state`, exit 1.
- Fix: require an absolute `AOS_HOME`, as aos-boot does (`aos-boot:56`).
- Confidence: verified by running.

### L4. quotes `append` takes a quote that is only white space
- Doc: `tool/quotes/README.md` 「只有 `when`、`quote` 必填」 ("only `when` and `quote` are required"). `when` is checked with `.strip()`, `quote` is not.
- Code: `tool/quotes/lib/aosquotes/append.py:46` `if not a["when"].strip() or not a["quote"]`.
- Run (on a copy of the quotes folder under /tmp): `{"when":"12-20","quote":"  ","expect":732}` gave `appended 732`, and the part file got `- 第 732 段（12-20）「  」`. `check` reports no problem.
- Confidence: verified by running.

## Checked, no finding

### p9ft (fake tree mounted under /tmp)
- Writes: `touch MNT/x` and `echo hi > MNT/a/@state` both gave "Read-only file system". The mount is `ro,nosuid,nodev`, and every write opcode returns EROFS (`fuselow.py:16,140`). Writes reach the real tree only through `@real`, `.sock` and `.exec`, which are links into it, as documented.
- Links into the mount: `kernel/procs/loop → MNT` and `loop2 → MNT/a` were left out with one warning each, and `ls` did not hang (`disk.py:45-78`). A `.decl` link to `/etc` shows as a link only. The mount is visible to the mounting user only, so nothing is exposed to others.
- Tree removed: moving the root away while mounted gave an empty folder with `@real`, and a lookup gave ENOENT, no hang. Putting the root back restored the tree.
- aos-unmount on a busy mount: exit 1. It named a process by cwd and two by open fd: `672868 sleep (cwd), 672971 sleep (fd), 673050 python3 (fd)`.
- Control socket: made 0600 right after bind. Under umask 022 the socket gives others no write bit in the window before the chmod. Requests are a JSON list of strings, and changes run under `tree.lock`.

### lualib
- All three examples built under /tmp exactly as `README.md:48-119` shows (paths, kinds, sizes, the `.exec` link). Modes 0644/0755. Marker text present. Shell quoting goes through `q()` everywhere in `build`.
- JSON numbers were the same on lua5.4, lua5.1 and luajit. They match Python for 0.1, 1e-07, 2.5e-10, 0.30000000000000004 and 1/3. The only difference: `5e-324` prints as `4.9406564584125e-324`. It reads back the same, but is not the "shortest" form `README.md:176` promises (trivial).
- The agent source layout matches `spec/agent/source.md:36-38,58-59` (`agent/llm-timeout`, `agent/tools/`, `agent/hooks/<event>/<notify|blockable>/`, two meta levels).

### quotes
- 「」 inside the quote, and `，`/`。` inside `when`, both read back unchanged with `get -j`. Parts are split on `\n` only (`store.py:112`), so U+2028 in a quote stays in its segment.

### llm-setup and keys
- llm-setup reads and writes no key at all. It links `X/llm/conf.json` to the node's own list, and its `--env` values go to `kernel exec --env`, which keeps them in the 0600 registry and never in a log line. Nothing is echoed and nothing is written to the shell. A key passed as `--env NAME=sk-…` would sit in the command line and shell history. The README suggests only `CLAUDE_CONFIG_DIR`, so that is a user choice, not a finding.

### example, blueprints
- No broken links under `example/`, `blueprints/`, `src/`, `install/`, `tool/` or `lib/`. `aos-blueprint show` of `llm-kernel.py` and `minimal.py` prints what `blueprints/README.md` says. `team.py` asks for `--src`, as documented. `example/` has no README of its own; `proto9/README.md:14` describes it.

### README tables (scripted: every Markdown link and every backticked path checked)
- No broken links in `proto9/README.md`, `lib/README.md`, `tool/README.md`, `test/README.md`, `test/fit/README.md`, `test/eca/README.md`, `install/README.md`, `install/docs/*.md`, `tool/docs/*.md` or the READMEs of p9ft, lualib, quotes, llm and blueprint.
- `lib/README.md`: the folder table and every module it names exist: `base/*.py`, `base/ext/extdom*.py`, `base/iface/aosiface.py`, `proc/proclib.py`, `procown.py`, `proc/hook/prochook.py`, `agent/image/agentmedia.py`. Nothing on disk is missing from it.
- `test/README.md`: the harness names match `test/run:8-10` (`HARNESSES`, 11 names) and the files under `decl/ ns/ eca/ llm/ fit/ mail/`. `test/fit/README.md:5` lists only the core builder and table, but `:17-32` documents the `tree-*.sh`/`kinds-*.tsv` pattern the six others follow.
- `tool/README.md`: the `lib/aostool` tree lists all 15 modules on disk. The rest are known from 06: `:1` names `aos_decl`/`aos_call`, which are gone; `speccheck/` is missing from the tree. `proto9/README.md:13` lists 7 of the 9 `src/` folders (no eca-butler, eca-translator), and `:19` says 「十支工具」 ("ten tools") where `tool/base` has 15.

## Unverified leads
- `ctl.serve` checks for a stale `MNT.ctl` with `call()`. Only OSError is caught (`ctl.py:68-75`, `p9ft:169-172`), so a socket there that answers with something other than JSON would end p9ft with a traceback right after mounting. The watchdog would then unmount it.
- A bind mount of p9ft's own mount folder seen under another path is not caught by `disk.inside` (`disk.py:41-43`, a string compare on the real path). A link to it would make p9ft wait on itself.
