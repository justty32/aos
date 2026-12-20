Item 7 of alt-audit-1220: a deeper defensive security pass, part 2 of 2 (more LOW findings, what `from` forgery can and cannot do, unverified leads, and what was checked and found clean).

# 07 — security, deeper pass (part 2)

## LOW (continued)

### D7. The eca steps masker misses common key prefixes and the most common ways keys get written (extends 04 L4)

- **Code:** `proto9/lib/agent/eca/steps/ecastepsmask.py:131-189` (`MASKS`), with the known-shape rule at `:186-187`.
- **Run:** I ran `mask_str` on a fake key `FAKEfake0123456789abcdefghijKLMN` in these forms.
  - **Masked:** `sk-ant-api03-…`, `sk-proj-…`, `AIza…`, `ghp_…`, `github_pat_…`, `export ANTHROPIC_API_KEY=…`, `--api-key …`, `x-goog-api-key:` / `anthropic-api-key:` headers, `{"api_key":…}`, `{"apiKey":…}`, and `aws_secret_access_key = …`.
  - **Left as they are:**
    - The prefixes `hf_`, `gsk_` (Groq), `xai-`, `pplx-`, `r8_`, `nvapi-` and `npm_`.
    - A bare `key=…`.
    - `echo KEY > key.txt` and `printf %s KEY > ~/.config/llm/key`.
    - `python -c "os.environ['OPENAI_API_KEY']='KEY'"`.
    - `{"key": "KEY"}`.
  - L4 already listed heredocs.
- **Effect:** the steps files are 0600, so the leak is limited to this account and to whatever reads those files.
- **Fix:** add those prefixes, and mask a long high-entropy run (≥ 32 characters of `[A-Za-z0-9_-]`) that is the argument of `echo`/`printf` redirected into a file, or the right-hand side of an `environ[...] =`.
- **Confidence:** verified by running a snippet.

### D8. Peer: a hub writer for port A can deliver letters that read as coming from machine C

- **Spec:** `proto9/spec/other/peer/main.md:43` says "`"from"` and `"reply_to"` must be agents of this machine or stubs of one of its ports", which is a check on the sending side. `:120` says "A letter that crossed counts as its sender's".
- **Code:** `proto9/tool/peer/peerunload.py:22-34` (`_sender`) refuses only `got[0] == conf.me`. It returns `stub_path(peers, <any machine>, rel)` even when `<any machine>` is not `conf.peer`, and even when this machine has no port for it.
- **Input:** a bundle in `mail/<me>/A/` holding `{"from": "C/root/main", "to": "<me>/root/x", …}`. The receiver gets `"from": "<peers>/C/root/main"`, and a reply goes into the stub for C, if one exists.
- **Effect:** a compromise of the A-B hub, or of machine A, lets the attacker speak as any agent of every other machine B is peered with. `from` is never authority (`mail/main/event.md:31`), so this matters only for rules and people who sort letters by sender: `mailgaterules`, the butler's skip list and its per-sender rate limit (`butler/mailcopy.py:53,80`).
- **Fix:** if relaying through a third machine is not meant to happen, require `got[0] == conf.peer`. Otherwise, mark relayed letters, for example with a `"via"` key set by the port.
- **Confidence:** verified by reading.

### D9. A key given to a self-run model through `key_to_env` reaches that model's own tools

- **Spec:** `proto9/spec/llm/kernel/key.md:28` says "L … passes the key in env". `:34` says "Agents, tools, and hooks using L as specified cannot access keys."
- **Code:**
  - `proto9/lib/llm/kernel/llmksend.py:70-72` sets `env[key_to_env] = key` for the model program.
  - When that program is a CLI with tools, such as `eca-llm` (`ecalib.cli_env`, `ecalib.py:43-45`, which removes only the Claude session names), every Bash call of the CLI inherits `LLM_API_KEY`.
- **Fix:** have eca's `cli_env` drop `LLM_API_KEY` and the model record's `key_to_env` name. Alternatively, have the spec say that `key_to_env` is only for programs without tools.
- **Confidence:** verified by reading. Whether anyone configures an eca model behind L with a key is unknown.

### D10. A pointer-file caller authenticates the server to nobody

- **Spec:** `proto9/spec/base/req/main-detail.md:22`: "The port is open to every program on the machine; the token shows that the caller could read the file." `:71`: an old port "possibly never" refuses from WSL.
- **Code:** `proto9/lib/base/req/aossock.py:65-113`.
  - When the pointer file is stale (the server was killed and the file was left behind), any process that has bound that port gets the token line.
  - That process answers `ok\n`, then receives the argv and stdin of the request (letters, prompts) and can answer anything with any exit code.
- **Scope:** only Windows/WSL servers write pointer files (none in this repo). The token is single-use per open, so the impostor learns nothing it can reuse, but it reads the request and forges the reply.
- **Fix:** have the server answer with an HMAC of a caller nonce under the token, or, more simply, check `st_mtime` against the server's pid file before connecting.
- **Confidence:** verified by reading.

### D11. Request callers collect a hostile server's reply without a bound

- **Code:** `proto9/lib/base/req/aosreq.py:192-262` (`capture`) appends every o/e frame to `got`, with `N_MAX` = 2³¹ per frame and no total cap. `run_capture` has `maxout`, but no caller in lib sets it (D3).
- **Who:** a proc that callers query (`aoshelpobj`'s `help`, `agentecaslot`'s `queue`, `attention_host`) can fill the caller's memory. It has to be a proc the caller asks, so this is mostly about procs started from untrusted sources.
- **Fix:** add a `most` argument to `capture`, defaulting to a few MiB, for `help`/`queue`-style calls.
- **Confidence:** verified by reading.

## What `from` forgery can and cannot do (task 6)

| Part | What the code does |
|---|---|
| **The rules** | `send` always writes the mailbox owner (`spec/agent/mail/main/main.md:13`, `agentmail.py:274`). `put` does not check `from` (`main.md:15`). `main/event.md:31`: "A letter is not authorization". `spec/agent/from.md:11`: `--from` "is not checked". |
| **What is checked** | Nothing about `from` at `put`, not even that it is a string (D2). Peer letters: `from` must be `<machine>/root/<names>`, and it is rewritten to a stub. A letter claiming this machine is dropped (`peerunload.py:27`); another machine is allowed (D8). |
| **How it spreads** | `mail_notify:46-57` passes a forged sender that starts with `/` and has no blanks to `agent say --from <that>`. The round's `from`, and therefore eca-a2a's `from-name` (`ecaa2awire.py:18-25`), become the forged root. The model sees "Message from @/…/main". This is within the spec, but it is the step where a forged letter looks like a message from the window. |
| **Terminal and tmux** | Letter text never reaches tmux as keys. eca-a2a writes JSON to the CLI's inbox socket (`ecaa2awire.py:35-61`). `send-keys` types only the fixed `/usage` and `Escape` (`ecausage.py:132`, `ecaa2aesc.py:71`). A message starting with `/` is held back on screen (`ecaa2awire.py:64-66`). Off-screen, a round's text that starts with `/` goes to `claude -p` as a slash command on purpose (`ecallmturn.py:56-58`). Newline and `\e[201~` cannot act on a screen. |
| **File names** | No file name is made from letter fields. Spool names come from the writer (`mailspool.py:141-177`). Translations are named after a number checked against `NAME_RE` (`mailtranslate.py:95-110`). Attention item ids are internal. |

## Unverified leads

- **Slash commands off screen:** a `say` whose whole text starts with `/` runs as a Claude Code slash command in `-p` mode, including any custom command file in the CLI's cwd or user folder. Which commands do something without a person present in print mode is not checked here.
- **eca-a2a tag case:** see the table in part 1. Other pseudo-tags (`<system-reminder>`) in a letter's text are not escaped either. That is ordinary prompt injection; whether the CLI treats them specially is unknown.
- **`.in`/`.out` callers:** `aosreq.inout_call` (`aosreq.py:56-117`) takes no lock. Two callers at once can interleave on `.in` (over PIPE_BUF) and read each other's reply on `.out`. The spec leaves this to the implementation (`spec/base/req/main.md:105`), and this repo has no `.in`/`.out` server.
- **Title characters outside Cc:** `title_ctl_why` checks only Cc, so bidi controls such as U+202E pass (run: `check_letter` accepted `'pay \u202egnp.exe'`). They can make a title look different in a terminal. U+2028 was not tested on its own.

## Checked and found clean

- **Webchat HTTP surface:**
  - The routes are `GET /status` and `/script/next`, and `POST /script/beat`, `/script/answer` and `/script/log`. Everything else is 404 JSON, and `OPTIONS` is 403.
  - There is no static file route and no HTML (the page script lives in another repo), so the server has no XSS surface. Replies are `application/json` with `no-store`, and no CORS header is sent.
  - A cross-origin page cannot add `X-Aos-Bridge` without a preflight, and the preflight is refused. Only the rebinding of M1 gets past this.
  - A page id from the tab is kept in `sessions.json` and never printed by `ls`.
  - `wait=nan` gives 500, and W keeps running.
- **Request socket:**
  - Requests are line framed, with a 4 MiB first line read through a counted `readline` and 60 s to send it. Bad JSON quoting, NUL and lone surrogates are refused before anything runs.
  - The reply parser caps a frame head at 32 bytes and rejects a negative or non-decimal `n`.
  - No `SCM_RIGHTS`, `sendmsg` or `recvmsg` anywhere.
  - Sockets are 0755 under this umask (run), so another account cannot `connect`.
  - `serve()` does take unlimited connections, one thread each. Only the mail door has `SockLimits(conns=…)`. A same-account DoS was not counted as a finding.
- **MCP and tool names:**
  - `aos-mcp` passes the tool name as one argv word through `argv_line` quoting.
  - The agent maps a name to a tool with a dict lookup (`agenttools.py:104,149`), never by building a path. `tools add` checks `TOOL_NAME.fullmatch`.
  - `aos-mcp` hides names outside `[A-Za-z0-9_-]{1,64}`.
- **write_file:** run against `l1 -> /abs/out`, `sub/l2 -> ../../out`, `l3 -> sub/../../out/x`, `../out/a`, `/cwd/../out/a` and `/cwd/sub/../../out/a`. Every one was refused (`LinkOutside` / `OutsideCwd`), and nothing was written outside.
- **read_file:**
  - It refuses FIFOs, devices and sockets.
  - It stops at a NUL in the first 8 KiB, which also blocks `/proc/*/environ`.
  - Long lines are read with a cap.
  - It has a 15 s limit.
- **Peer git:**
  - `core.hooksPath=/dev/null`.
  - The fetched repo's config is never read: the clone's `.git/config` is local, and the hub is GitHub over ssh (`tool/peer/README.md:30`).
  - No submodule recursion.
  - `rel_ok`/`name_ok` stop `..`, `/` and `agent` in list paths.
  - A bundle must name its folder's machines (`peerwire.py:76`).
  - Remote letters go through `check_letter` with `new=True`.
- **oaicli and L key paths:**
  - The key goes only in the `Authorization` header.
  - `key_bad` refuses keys that `http.client` would echo.
  - Error text is masked. A run showed JSON-escaped (`\/`) and HTML-wrapped keys masked.
  - L pops `key_env` names from its env and never puts a key in argv.
  - Partial, percent-encoded and upper-cased echoes stay unmasked (run). That is 04 L5 again; it meets the spec's "equal to a key".
