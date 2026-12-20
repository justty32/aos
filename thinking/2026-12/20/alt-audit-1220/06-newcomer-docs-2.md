This file is part 2 of item 6 of alt-audit-1220 (newcomer docs vs code): the remaining LOW findings and unverified leads.

# 06 — newcomer docs vs code (part 2)

### L4. The first eca start uses the author's repo path for `--cwd`, and the "it can do anything" warning sits only in the FAQ
- Doc: `install/docs/01-tree-and-run.md:24` — `aos req ~/aos/run/root kernel exec --name eca-claude --cwd ~/repo/aos $AOS_HOME/src/eca-claude`. `install/README.md:14` lists `~/aos` and `~/aos/run/root` as changeable, but not `~/repo/aos`, and never says what `--cwd` is.
- Code: `lib/proc/kernel/kernexec.py:51-56`. A `--cwd` that is not a folder gives exit 1, `kernel exec --cwd: … is not a folder`.
- Misread: someone who cloned elsewhere gets the error, or worse, has a `~/repo/aos` and points the agent at it. The line starts an agent with `--dangerously-skip-permissions` on that folder (`src/eca-claude/agent/llm`). Only `docs/03:15` says so, two pages later.
- Confidence: verified by reading.

### L5. The upgrade steps tell a user to run a tool that is not in proto9 and to edit the installer
- Doc: `install/docs/03-update-and-faq.md:11` — "照訊息補進 `install` 的 `tool_installed` 或 `tool_not_installed`；再跑 `wf/tools/waiting-reinstall` 列出標了「等換版：」的進度條".
- Fact: `wf/tools/waiting-reinstall` is in the dev repo's `wf/`, outside `proto9/`. "進度條" is this team's progress board. Exit 3 (`install/install:90-93`) is a check for whoever maintains the repo.
- Misread: a stranger upgrading reads these as their own steps, looks for `wf/`, and edits the installer.
- Confidence: verified by reading.

### L6. Stale pointers and descriptions in proto9/README and the eca-kernel by-hand page
- `proto9/README.md:29`: "指令一行一行寫在 install/README.md 的「先接一個模型」". That anchor (`install/README.md:30-31`) is now a single sentence pointing on to `docs/02-model.md`. The click lands on a redirect.
- `proto9/README.md:17`: test/ is "`aos decl` 的回歸測試". `proto9/test/` now holds `decl/ eca/ fit/ llm/ ns/` (see `test/README.md:3`).
- `lib/agent/eca/kernel/docs/03-by-hand.md:29` (linked from `docs/05:31`): "整套自動檢查…沒進 repo（repo 不放 proto9 的測試）". That is stale since 1f36051b2 moved the tests to `proto9/test/` (`proto9/test/eca/` exists).
- `install/docs/04-files-and-texts.md:15`: "十三個對象一個一頁". The handbook has 17 object pages plus readme and kernel-agent (`ls install/handbook | wc -l` = 19).
- Confidence: verified by reading.

### L7. The handbook's "how" lines read like shell commands, but `json_ls` and `json_get` are tools only
- Doc: `install/handbook/readme.md:7-12` — `json_ls $AOS_HOME/doc/handbook/mail.md`, `json_get $AOS_HOME/doc/handbook/mail.md#/req/mail send`. Only the grep line (`:13`) says "with a shell".
- Code: there is no `json_ls` or `json_get` in `bin/` (`install/install-bin:6-7`). They are tool folders `tool/base/json_ls` and `tool/base/json_get` that take one JSON object on stdin (`tool/docs/01-tools.md:23`). An eca reaches them as MCP tools.
- Misread: an eca-claude with a shell types `json_ls …` in Bash and gets "command not found". Or it runs `$AOS_HOME/tool/base/json_ls/.exec <path>` with an argument, but these tools read only JSON on stdin (`tool/README.md:46`, "參數只走 stdin").
- Confidence: verified by reading (did not run the tool).

## Unverified leads

- `install/docs/02-model.md:12` says codex and pi ecas are made from `src/eca-claude` by swapping the llm line. Two problems are likely. The system text the eca keeps (`install/eca-claude-system.md:3`) points to `iface/agent/eca/claude/readme.md` and talks about Claude Code. And `codex exec` gets no approval or sandbox flag from `lib/agent/eca/ecaargv.py:59-60`, so whether a codex eca can run `aos req` depends on codex's defaults. Not checked against codex.
- `install/docs/02-model.md:12` sends agy users to `proto9/example/agy`, which is not installed. Its `.exec` and llm line are relative into the repo's `proto9/lib` (`example/agy/.exec -> ../../lib/agent/agent-src`). Started that way, it runs repo code, not the install, which goes against `install/README.md:16` "裝完 repo 拿掉也能跑". Whether that matters for agy users is unclear.
- `tool/docs/03-add-to-agent.md:12` says `agent tools add` "只收絕對路徑". `handbook/tool.md:46,51` says a quoted `'$AOS_HOME/…'` word is kept as written. The code goes through `L.later_words` (`lib/agent/agenttools.py:245`), which seems to accept the `$AOS_HOME` form, so tool/docs/03 is likely the stale one. Not traced into `later_words`.
