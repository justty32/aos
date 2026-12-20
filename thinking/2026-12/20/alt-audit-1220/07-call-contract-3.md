Item 7 call-contract audit, part 3: one row per command word per domain (spec page, handler, flags only in code or only in spec, exit codes, help, -j); "ok" means nothing differs; finding ids refer to 07-call-contract.md (H, M) and -2 (L).

# 07 — call contract, part 3: per-domain tables

"code-only" lists flags the code takes but help and spec do not list. "spec-only" lists the reverse.

## base: `aos` subcommands (`lib/base/cmd/aos`, `aossubcmd.py` HELP; spec `base/cmd/main.md:15-31`)

The 17 subcommands match the spec table one to one. Usage goes on stdout for `-h` and `help`, and on stderr with exit 2 when the subcommand is missing or unknown. A misuse is one `aos: ` line with exit 2 (`aos:44-59`). Ctrl-C gives 130 (`aos:84-85`). BrokenPipe gives 141, which the table at `cmd/main.md:42-48` does not list ("anything else" is the program's code); left as a note. Earlier findings: 01-base F6, F7, F8, F13.

## base: `X ext` (`lib/base/ext/extdom.py:15-35`)

| word | help | codes | note |
|---|---|---|---|
| ls / add / rm / help | ok | 2 on a bad shape (UsageError usage) | 01-ext LOW-2 known |

## proc (`lib/proc/proclib.py:63-97`, `procown.py:69-74`; spec `proc/main.md:18-80`)

| word | handler | codes | help | note |
|---|---|---|---|---|
| ctl stop | :79 | 0 | ok | other ctl words give 2 (optional pause = unknown, `main.md:66`) |
| state / status | :82 | 0 | ok | |
| log | :89 | 1 + `error:` on stdout without a log | ok | |
| `<domain>` | :96 | the domain's | ok | |
| ext (when own list) | :76 | | ok | |
| unknown / no argv | :69,:97 | 2, stdout | ok | |

## top kernel K (`lib/proc/kernel/kerntop.py:8-96`)

| word | codes | help | note |
|---|---|---|---|
| kernel … | see below | ok | |
| ext ls | | ok | |
| state / status | 0 | ok | missing file → 1 internal (lead) |
| log | 1 without a log | ok | |
| ctl stop | 0 | ok | |
| src, cwd | 2 unknown | — | optional, allowed by `proc/decl/cwd.json` |

## kernel (`lib/proc/kernel/kerncalls.py:16-160`, `kernexec.py:33-70`, `kernrename.py`; spec `proc/kernel/*.md`)

| word | spec | flags code-only | codes vs spec | help |
|---|---|---|---|---|
| exec | main.md:36, exec.md, log.md:19 | (none) | non-zero ok; 1 vs 2 mixed (L1) | ok (6 detail lines) |
| kill / start / sleep / wake | main.md:64, main-restart.md:53-68 | — | ok | `<w> help` hides a proc named help (H1) |
| add | main.md:90 | — | ok (2 relative, 1 no requests) | ok |
| rm [--kill] | main.md:123 | `--kil` prefix | ok | H1 |
| ls [-l\|-j] [-c [-p]] | ls.md:9-38 | `--long`, `--json` | ok; -j keys = ls.md:32-39 plus `ns` | ok |
| procs | main.md:100-105 | — | 127 named by the spec; ok | H1 (`procs help x` → 2) |
| rename | rename.md:11-32 | — | non-zero ok; L1 | H1 |
| unknown / none | main.md:84 | — | 2, stdout | ok |

No reply writes to stderr (`main.md:80`), except the proc's own `e` frames forwarded by `procs`.

## `<domain> hook` (`lib/proc/hook/prochook.py:66-145`; spec `proc/hook/main.md:31-66`): used by the llm kernel and webchat

| word | codes | help | note |
|---|---|---|---|
| ls [-a] | ok | ok | |
| `<ev>` add [-b] [-t S] [--name N] [domain flags] | 2 bad id, -t ≤ 0, relative; 1 cannot call, clash | ok | `--name` is in prose (`main.md:37`), not in the usage line |
| `<ev>` rm `<name>` | 1 no such | H1 | |
| `<ev>` ls | ok | ok | extra words → 2 |
| unknown event | 2 | ok | |

## ns

There are no words. `X/ns` takes no requests (`proc/ns/decl.json` require 4). `ns-run` is the kernel's own program. Its refusals go through `kernel exec/start/wake` with 1 and stdout (`ns/kernel.md:51,65,76`). ok.

## llm kernel and as-llm (`lib/llm/kernel/llmkdom.py`, `llmkbase.py:28` HELP, `llmkline.py`; `agentextllm.py`)

All 15 words answer `help`, `help <w>` and `<w> help`. The rows match the parsers: call flags, `--day`, the hook add flags. Unknown → 2 on stdout.

| word | spec | codes | note |
|---|---|---|---|
| models [-j] | main.md:57 | ok | -j `media_out` known (01-llm MED-4) |
| presets / status / state / queue | main.md:77,30,136 | ok | |
| call | main.md:83 | 5 known (02 M18) | preset `help` unreachable (H1) |
| hold / go / drop / move_to | queue.md:38-72 | 2 bad button, 1 not queued | ok |
| quiet / limit ls\|set / tokens | impl/notify.md:56, impl/main.md:39, tokens.md:26 | ok | |
| hook … | hook.md:9 | see the hook table | H1 |
| `X llm …` on an agent not carrying llm | as-llm.md:19,48 | 2, names `ext add llm` | ok |

## direct llms (`lib/llm/*`; spec `llm/impl.md`, `base/call.md:86-96`)

| program | flags | codes | help |
|---|---|---|---|
| openai-text / openai-image | match `impl.md:25` | argparse errors on stdout, 2 | `help` → 2 (a file: the folder rule does not bind) |
| fake-llm | ok | ok | n/a |
| human-llm | `--mode=` and `--desk=` ignored (L9) | ok | `--help` → 0 |
| hu | — | `help` → 2 (L11) | |

## webchat (`lib/webchat/webchat`, `wcbase.py` HELP/SEND_HELP)

| word | spec | code-only | codes | help |
|---|---|---|---|---|
| send | main-send.md:11 | `--timeout` | 3 known (02 H3) | ok |
| ls [-j] | main.md:61 | — | ok | ok |
| rm | main.md:75 | — | can give 3 (L10) | ok |
| forget / queue / limit / status / features | main.md:86, main-queue.md | — | ok | ok |
| models | optional.md:32 | — | always 2 "has no models" (allowed) | not listed |
| reload-page | optional.md:36 | `--timeout` | can give 3, 4 (L10) | ok |
| hook | hook.md | — | — | H1 |

## agent: core words (`agentcalls.py`, `agenthelp*.py`, `agenttools.py`, `agenthook.py`, `agenthist.py`, `agent-src`)

| word | spec | code-only | codes vs spec | help / -j |
|---|---|---|---|---|
| say / chat / listen | main/main.md:17-63 | — | ok | ok |
| ask | main/main.md:25-37 | — | 124 undefined (L3); nan/inf (M4) | ok |
| ctl pause\|resume\|cancel\|retry | main/ctl.md:17-51 | — | ok | ok |
| status (state) | main/ctl.md:62 | — | ok | `state help` (L4) |
| history ls [-j] | main/detail.md:52-57 | — | ok | ok |
| history append / set / rm / summarize | main/ctl.md:79-82 | `--role` on summarize (L8) | ok | "JSON on stdin" (M6) |
| system [set], llm [set], llm timeout | main/ctl.md:90, main/llm.md, timeout.md:9 | — | ok | ok |
| tools ls / get / add / rm / call | main/llm.md:63-80, tools-call/main.md | `--desc -` | ok | H1; ls -j ok |
| hook ls / `<ev>` add\|rm\|ls | hook.md:13, proc/hook/main.md | — | -t unchecked (M5) | H1; L4 |
| emit / goal / tokens / compact | hook.md:83, goal/main.md:33, tokens.md:36, compact/main.md:33 | `compact --who` (hidden) | ok | goal extra words (L4) |
| X ctl stop / state / src / log / cwd [set] / ext | proc, cwd.md | — | ctl pause/resume → 2 ok | extra words (L4) |
| S agent … (source) | source.md:19-52 | — | traceback on nan (M4) | stderr warnings (L2); help depth (L5) |

## agent: extensions

| domain, word | spec | handler | codes | help / -j |
|---|---|---|---|---|
| mail send | mail/main/send.md:17,33-35 | agentmail.py:193 | 124–127 and receiver's 2 pass through (M1) | ok |
| mail ls [-j] / show / rm / put; mail-exec | send.md:45-54, main.md:41 | agentmail.py:63-154, mail-exec:41 | ok | -j key overwrite known (01-agent-ext L3) |
| timer add / rm / ls [-j] | timer/main.md:48-58 | timercmds.py:46-65 | ok | `rm help` (H1); decl texts match |
| attention ask, notify, check, record, listen, rm, get, ls, status, limit, readings, next, answer, drop, later | attention/main.md:27-61, main-user.md:13-31 | attention_calls.py, attention_user.py | ok (dup → 5 known) | L6, L7 |
| wca session / new | wca/main-session.md:19-45 | agentwca.py | ok | ok |
| `--image` on say/ask/history append | image/main.md:46-61 | agentmedia.py:153 | ok | hidden when not carried, ok |
| eca open / close / watch / peek | eca/main-screen.md:11-64 | agenteca.py:80-90 | ok | ok |
| eca open -a (eca-attach) | main-screen.md:17-27 | eca-attach:29 | M7 | ATTACH_ROWS ok |
| eca claude ext | eca/claude/main.md | ecaclaudelist.py:66 | ok | ok |
| eca-kernel take, adopt, queue, status, move_to, drop, limit ls/set | eca/kernel/main.md:23-60,121-132 | ecakdom.py:23, ecakline.py | ok (UsageError → 2) | ok; parser not argparse (L9) |

## peer (`tool/peer/peer`; spec `other/peer/main.md`, `decl.json`)

| word | spec | codes | help |
|---|---|---|---|
| sync | main.md:54 | ok | `sync help` → 2 "takes no words" |
| ls / status | main.md:76 | ok | — |
| hold [time] [why] | main.md:83, main-detail.md:63 | traceback on a long time (M3) | `hold help` holds (M2) |
| go | main.md:96 | ok | — |
| help | main.md:52 | always 0 | ignores the words after it (M2) |

All seven requires in `other/peer/decl.json` name words the code answers.
