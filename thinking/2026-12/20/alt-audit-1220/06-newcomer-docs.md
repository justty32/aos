This file is item 6 of alt-audit-1220: the newcomer docs (install README and docs, handbook, system texts, proto9 and tool READMEs) read as a stranger and checked against the code. Part 1 of 2.

# 06 — newcomer docs vs code (part 1)

Scope: proto9/install/README.md, install/docs/01..05, install/handbook/*.md, install/*system*.md, proto9/README.md, proto9/tool/README.md + tool/docs. Checked against proto9/install/install*, proto9/lib, proto9/tool, proto9/src, proto9/spec at HEAD 01360727d. Not repeated: K1..K10 of thinking/2026-12/20/newcomer-run-1220 (trust prompt, root README, `--status` message, silent `llm set`, 02 not linked from README, "run from repo root", K7 kernel-agent, `mail send` output). A script checked every `iface/…md#/<heading>` and `doc/handbook/*.md` pointer in the handbook and system texts: all resolve, so pointer rot is not a finding.

## HIGH

### H1. Doc line to put an eca under the eca kernel drops `--dangerously-skip-permissions`; background rounds then cannot use Bash/Edit
- Docs: `install/docs/05-eca-kernel.md:22` — `aos req X agent llm set "$AOS_HOME/bin/aos-eca-llm" claude --eca-kernel $K --model sonnet`; the same line in `install/handbook/eca-kernel.md:15` (what agents read and copy) and in `spec/agent/eca/impl/main.md:11`.
- Also contradicts `install/docs/03-update-and-faq.md:15`: "eca 做事會問人嗎？不會：`agent/llm` 帶 `--dangerously-skip-permissions`".
- Code: the shipped line is `src/eca-claude/agent/llm:1` = `../../../lib/agent/eca/eca-llm claude --dangerously-skip-permissions`. `llm set` swaps in the whole line. Nothing in eca-llm puts the flag back (grep for `dangerously|permission-mode|bypassPermissions` in `lib/agent/eca/` finds nothing). The background argv is `claude -p … flags …` (`lib/agent/eca/ecaargv.py:46`), and the only tools it allows are `--allowedTools mcp__aos` (`ecaargv.py:23`).
- What happens: someone follows 05 to put their eca-claude under K. From then on, every round run outside the screen is `claude -p` with no permission bypass. Each Bash, Edit or Write call is denied (`permission_denials`), and that includes the `aos req …` calls that `install/system.md:4` tells the agent to make. In the screen, Claude Code now stops and asks for every tool. The doc says nothing about this. 03's FAQ promises the opposite. An agent that reads handbook/eca-kernel.md and "helpfully" runs that line on a sibling eca breaks it the same way.
- Fix direction: put `--dangerously-skip-permissions` in all three example lines, or say "keep your line's flags, add `--eca-kernel K`".
- Confidence: verified by reading (argv path end to end); not run against a real CLI.

## MED

### M1. Prerequisites are never listed; two of them come after the step that needs them
- Docs: `install/README.md:7-16` ("怎麼裝") and `install/docs/01-tree-and-run.md:20-30` ("起停") name no needed program or version. `docs/01:24-25` starts eca-claude and opens its screen before `docs/02-model.md:12` first says the Claude Code CLI must be "裝好、登入過".
- What the code needs, with nothing in install/README or docs/01..05 saying so:
  - python3 ≥ 3.9: `str.removeprefix` in `lib/base/cmd/aoshelpobj.py:55`, `lib/agent/mail/agentmail.py:291`. install itself runs `python3` (`install/install-end:6`).
  - tmux for `eca open`: `lib/agent/eca/agentecaopen.py:44` checks `E.found('tmux')`, and `ecascreen.py:17` runs `tmux -L …`. This is the very step at `docs/01:25`.
  - `claude` on PATH and logged in, before `docs/01:24`.
  - bubblewrap for `kernel exec --ns` (`lib/proc/ns/nsbwrap.py:25`, `shutil.which('bwrap')`). The handbook offers `--ns` at `handbook/kernel.md:34-35`.
  - `/dev/fuse` + `fusermount3` for `aos-mount` (`tool/p9ft/fuselow.py:1`). `docs/01:26` lists `aos-mount` as a basic step. Only `tool/docs/05-p9ft-and-1209.md:9`, which is not on the install path, says so.
  - zsh for bare `aos` (`tool/docs/04-aos-shell.md:25` says so, nothing in install).
  - a systemd user session with cgroup v2, for the eca kernel to "量它們的 cpu 與記憶體" (`docs/05:1`). `lib/agent/eca/kernel/ecakspawn.py:2` runs `systemd-run --user --scope`. Without it the CLI runs unmeasured (`ecakmeasure.py:78`), `queue` shows `mem -; cpu -`, and the 40 GB `mem` limit of `docs/05:14` can never fire. The doc does not say this.
- Misread: a stranger on a fresh box (WSL, minimal distro, macOS) installs fine, because install only copies. They then fail one step at a time, at `eca open`, `--ns`, `aos-mount`, or a first ask to eca-claude with no `claude`, and no page lists what to install first.
- Confidence: verified by reading.

### M2. "Copy a shipped source outside and change it there" breaks eca-claude, eca-butler, eca-translator and human, whose llm lines are relative paths
- Docs: `install/docs/03-update-and-faq.md:20` — "改了 `src/` 裡的東西？重裝會蓋回去：複製到外面再改，從那裡 `kernel exec`". `install/handbook/source.md:80-83` gives `cp -a $AOS_HOME/src/fsm-text/. S` plus a loop that re-points only the symlinks (`find . -type l`).
- Spec: `proto9/spec/agent/source.md:74` — "The path may be relative, counted from the folder holding that file."
- Code: `src/eca-claude/agent/llm` = `../../../lib/agent/eca/eca-llm claude …`. `src/human/agent/llm` = `../../../lib/llm/human-llm --mode ack`. eca-butler and eca-translator are the same kind of line. They are text, not links, so the symlink loop leaves them alone. Counted from `S/agent/` they point at `S/../../lib/…`, which does not exist. Only fsm-text and fsm-image work, because their line uses `$AOS_HOME/bin/aos`. That is exactly the one example source.md picked.
- What happens: `cp -a $AOS_HOME/src/eca-claude/. ~/my-eca` + the loop + `kernel exec ~/my-eca` starts. `handbook/source.md:106` says a line that cannot be called still starts, with a warning in status. But every ask fails. `docs/02-model.md:23` warns about this only for `src/llm` and only for `.exec`.
- Fix direction: the loop or the FAQ should also rewrite `agent/llm` (or say "replace the relative path with `$AOS_HOME/bin/aos-eca-llm`").
- Confidence: verified by reading.

### M3. tool/README and tool/docs/01 still describe tools removed today and miss five that are shipped
- Doc: `proto9/tool/README.md:1` — "最小工具包十支…加讀宣告、照宣告呼叫兩支（…安裝程式會裝）". `aos_decl` and `aos_call` were removed in 15657214b ("工具 aos_decl、aos_call 退場").
- Code: `ls proto9/tool/base` gives index_view json_get json_ls leave_set list_dir mail_ls mail_send mail_show mail_translate now read_file shell user_ask user_notify write_file. That is 15, with no aos_decl or aos_call.
- Also: `tool/docs/01-tools.md:9-21` (the "有哪幾支" table) has no rows for `user_ask`, `user_notify`, `mail_translate`, `leave_set`. `install/docs/01-tree-and-run.md:11` says `tool/ base/（十支基本工具）`. `proto9/README.md:19` says "十支工具". The tree in `tool/README.md:23-44` has no `speccheck/`, though `install/install:38` lists it as not installed.
- Misread: a stranger looks for aos_decl / aos_call to give an agent, and they are not there. The four user/butler tools can't be found from the tool docs at all.
- Confidence: verified by reading.

### M4. Key files must be mode 600; neither model page says so, and with silent `llm set` the error comes only at the first ask
- Docs: `install/docs/02-model.md:15` — "金鑰檔放 $AOS_HOME 外面". `docs/02:20` (`"key_file": "<金鑰檔>"`). `proto9/README.md:26`. None mentions file mode.
- Code: `lib/llm/oaicli.py:170-171` refuses a `--key-file` that is "open to others … it must be 600". `lib/llm/kernel/llmkconf.py:130-133` does the same for `key_file`, and also refuses a key file under the llm kernel's own root.
- What happens: `echo sk-… > ~/keys/openai.key` under the usual umask 022 makes mode 644. `agent llm set …/openai-text … --key-file ~/keys/openai.key` exits 0 and prints nothing (K4). The first `agent ask` then fails. The message is clear, but the step should be in the doc (`chmod 600`).
- Confidence: verified by reading.

## LOW

### L1. The `bin/` lists in docs/01 and docs/04 miss `aos-decl-check` and `aos-inst`, though the handbook names one of them
- Docs: `install/docs/01-tree-and-run.md:8` and `install/docs/04-files-and-texts.md:11` list the bin names without `aos-decl-check` and `aos-inst`.
- Code: `install/install-bin:6-7` also links `decl-check` and `aos-inst` (`lib/base/decl-check`, `lib/base/aos-inst`). `handbook/decl.md:18` and `:38` name `aos-inst` and `aos-decl-check X --spec Y`.
- Misread: a stranger checking "what did install give me" against 01 finds two names they can't explain.
- Confidence: verified by reading.

### L2. Shipped sources eca-butler and eca-translator, and the command `aos-me`, appear in no install doc
- Docs: the src lists in `install/docs/01-tree-and-run.md:10`, `proto9/README.md:13` and `install/handbook/source.md:12` ("holds eca-claude, fsm-text, fsm-image, human, kernel and llm") leave out eca-butler and eca-translator. source.md also leaves out eca-kernel. `docs/04-files-and-texts.md:13-14` has no row for `eca-butler-system.md` or `eca-translator-system.md`, and says system-noshell goes only to `src/fsm-text`.
- Code: `install/install-copy:28-29,39-43` copies all nine sources, writes both butler texts, and writes system-noshell into fsm-image too. `docs/01:8` lists `aos-me` in bin, but no install doc says what the user node, attention or the butler are, or how to start them.
- Also: `docs/04:19` sets the rule "一種 agent 多的那段 100 words 內，一隻拿到的合計 300 words 內". `install/eca-butler-system.md` is 1446 words and `eca-translator-system.md` is 224 (wc -w). The rule page either does not cover them or is broken by them. A stranger editing those texts can't tell which.
- Confidence: verified by reading.

### L3. The butler's system text teaches `me …`, which docs/01 says is a temporary name
- Doc: `install/eca-butler-system.md:35` — every note ends `讀原文：me mail show --keep <n>　回：me mail send --re <n> --status DONE`.
- `install/docs/01-tree-and-run.md:16`: the old names without `aos-`, `me` among them, are "過渡用、活樹換成新名字後就拿掉". `install/install-bin:15` makes `me` only as a link to `aos-me`.
- Misread: once the temporary links go, every note the butler wrote tells the user to type a command that is gone. The real name is `aos-me` (`lib/agent/attention/me:3`).
- Confidence: verified by reading.

(continued in 06-newcomer-docs-2.md)
