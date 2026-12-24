argon's text of round 1 of judging the sort of hardrules-1224 (ids: the list as it stood then; the final sort is in ../findings.md).

## 1. `C` items that are fixed choices, not promises

- **C11** ("only an agent can carry a kernel"): fixed choice. A non-LLM supervisor or blueprint proc legitimately hosts child procs; `meta.json` `ext` should decide.
- **C13** ("only Claude gives way to a screen"; "forks only with a recap"): `codex`/`pi` can yield via `SIGINT`/`SIGTERM`, and `agentfork.py:151` blocks forking an ECA with a clean empty context; CLI capability flags and an optional `--recap` should decide.
- **C19** ("install only into an empty folder"): safety default; in-place upgrades or overlays need an explicit `--force` flag.
- **C21** ("webchat listens on this machine only"; "weak-model helper cannot delete"): safe defaults; LAN/Tailscale binds and scratch cleanup legitimately override them via `conf.json` `host` and a tool flag.

## 2. `A`/`B` items that open security holes or break promises

- **A1** (`aos_box.py:39-57`, `kernns.py:137-146`): dropping box guards whenever `fs` is absent or `rest: open` lets a `net: off`, `env`-stripped, or `hide`-restricted proc write `P/agent/mail/.exec` or `P/.exec`; an outside caller then runs it with full network, env, and hidden paths. *Close:* skip box guards only for pure `mem`/`cpu` scopes with no `fs`, `net`, or `env` limits.
- **A2** (`nsinner.py:25-44`, `shelltool.py:130-152`): giving model-run shell commands the agent's full `ns` list exposes parent kernel sockets (`K/.sock`, full kernel control per C9), source folders (`S`, hijacking next restart), and `net` to prompt-injected commands. *Close:* keep `nsinner` minimal (`cwd` + fresh `/tmp`, no sockets/net) by default; opt in extra paths/net explicitly via `tools add shell`, excluding `P`, `S`, and `K/.sock` unless named.
- **A4** (`kernexec.py:72-86`, `kernnsrec.py:51-65`): `kernel set` removing `--ns` on a stopped boxed proc leaves `P/ns/list.json` until start, and restarting unboxed trusts Trojan `.exec`/`.aosm` files the proc wrote while boxed; pointing `--cwd` at a sensitive dir mounts it `rw` (`kernns.py:125`). *Close:* run full `exec` + `widen_why` checks, always keep shared `ns.json`, and require `--allow-unbox` (or refuse if `.exec`/`.aosm` exist in `P`) when loosening `fs`.
- **A7** (`nslist.py:154-174`, `kernns.py:98-112`): `merge()` flattens all files into one `hide` list, so checking depth after merge lets `--ns` repeat a shared `hide` and re-open a subfolder inside it (breaking C5). *Close:* resolve deeper `ro`/`rw` overrides within each file *before* merging, so any other file's `hide` still wins; have `pin_ways` pin ancestors of exposed subfolders.
- **A8** (`nsbwrap.py:167-169`): mounting listed `/tmp` itself over private `/tmp` exposes outer tmux/temp sockets; following links in sticky `/tmp` risks redirection. *Close:* mount listed `/tmp/<subpath>` inside the sorted loop after `/tmp`, refuse `/tmp` itself under `rest: hidden|ro`, and reject symlinks or foreign-owned dirs in `/tmp`.
- **B2** (`attention_core.py:128-154`): exposing all of `attention_calls.py` on the asker socket still lets a boxed agent run `ls`/`get` (read others' questions), `rm` (delete them), `limit set`, and `record` (spoof `--from` quotas). *Close:* restrict the second socket strictly to `ask, notify, check, listen, status`.
- **B5** (`ecaopts.py:6-87`): `--env NAME=VALUE` on `agent llm` lets anyone calling `agent llm set` inject `LD_PRELOAD`/`PATH`/`BASH_ENV`/`CLAUDE_CONFIG_DIR` (host RCE or guard bypass) and leaks secret values in `agent llm` and `save.json` (breaking `kernenv.py:2`). *Close:* block loader/shell/AOS vars (or allow only `CLAUDE_CONFIG_DIR`), never override `CLAUDE_CODE_DISABLE_CRON`, and redact values or pass via kernel `--env`.
- **B9** (`kerncalls.py:267-325`, `aos_box.py:12`): `aos_box.py:12` matches `*/kernel/procs/*` only; `rm --keep` moving a boxed proc outside `kernel/procs/` strips box protection, so running `aos exec`/`call` on the archived folder runs its Trojan `.exec` outside. *Close:* stop and verify zero live procs (`kernold.procs_under`), refuse overwriting existing targets, and either strip exec stubs on archive or detect `ns/list.json` outside `kernel/procs/`.

## 3. `D` review and misclassified owner items

- **D1** (`aos_srv.py:6`): settles as **B**, not D -- accept any `NAME_RE` role name with the three current names as documented defaults so sub-trees can name their own roles.
- **D2** (`kernsrv.py:19,108`): stays **D** -- global `top_of` vs sub-tree-scoped service resolution changes the addressing promise.
- **Misclassified as A/B:** **A11** (`mailtranslate.py:111`) weakens an untrusted-text guard and belongs in **B** (opt-in in `translate.json`, default reject); **B6** (`ecaclaudellm.py:63`) reverses an explicit spec promise ("user's `--settings` left alone") and needs opt-in or owner approval.

## 4. Not worth his time, and factual errors

- **Skip for now:** **A14** (`~/` in `--env`, abs `AOS_MTPP`), **A15** (probe cache), **B16** (`$$ARGS`), **B20** (non-ASCII ids, zsh words, spaces in `AOS_HOME`), **A16** (custom webchat features).
- **Wrong in fact:** **A16** cites `wcconf.py:195` (file has only 84 lines; `features` check is `wcconf.py:62-63`) and `llmkconf.py:111` (validates `flags` against `llmkbase.FLAGS`, not `openai-text` failing). **A11** cites `mailtranslate.py:95,114` (`runs_in_tree` is line `111`; `114` is `is_zh`). **B7** cites `ecaguard.py:21` (that is `RULES`; `SCRATCH`/`REPOS` are `:22-23` and already overridable via `conf.json`), and `ecaagy.py:133-138` permits tools because refusal makes `agy` abort the round. **A1** cites `kernns.py:144` (record write; `mail_guard` is `:137-138`, bwrap check is `nsbwrap.py:86-93`).

## 5. Five to do first (shut-in grown trees, own user node)

1. **B1** (`userask.py`): lets each grown sub-tree reach its own `attention` user node under any name.
2. **B2** (`attention_core.py`, locked to `ask/notify/check/listen/status`): lets boxed trees ask their user node without answering as the user.
3. **A12** (`aos-blueprint`): lets blueprints build and destroy shut-in (`ns=`) and logged (`log=`) trees.
4. **A3** (`writefile.py`, keeping `OwnBody` check): lets boxed agents write to `rw` folders their list grants.
5. **B3** (`shelltool.py`): passes `AOS_KERNEL` and `AOS_USER_KERNEL` so boxed agents with a shell can spawn children and ask their sub-tree's user node.
