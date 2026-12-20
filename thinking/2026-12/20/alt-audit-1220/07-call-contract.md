Item 7, second pass on item 1: the call contract (exit codes, stream of the reason, `help`, `-j`, unknown words, flags) of every command word proto9 answers, checked word by word against its own spec page and base; summary and the worst findings here, LOW findings in -2, per-domain tables in -3.

# 07 — call contract of every command word

Scope: base `aos` subcommands and `ext`; proc, top kernel, `kernel`, `<domain> hook`, ns; llm kernel and as-llm; direct llms; webchat; agent (core words, source S, mail, timer, attention, wca, image, eca, eca kernel); peer. Method: every HELP/ROWS table was imported in-process and run through `aoshelp.answer_help`/`help_at` and the domain's dispatch with made-up argv (no socket, no `aos`). Its flags were diffed against the `add_argument` calls and the spec's usage lines. Every `return n`, `reply(out, n…)`, `fail(…, n)`, `sys.exit(n)` was grepped and the 124–127 ones were followed. The requires of all 26 decl files under `proto9/spec` were matched to handlers. Three helper agents took agent core, agent extensions and llm/webchat/peer from a shared brief; the coordinator re-read the code of every MED+ finding below. Findings already in 01-*/02-* are not repeated, for example 01-tool M1 (124/130 "agent stopped the tool"), webchat's 3 (02 H3), and eca-usage stderr (01-eca LOW-6).

## Summary

- Words checked: about 120 (see -3). decl files: 26. Every word that a require calls has a handler. The texts that requires grep for match the code: the timer `help add` line, `kernel ls -j` keys, hook `ls -a` columns, the proc `help` words, and peer's seven requires.
- Spec words with no handler: none found. Handlers or flags with no spec: `history summarize --role`, `history append --id`, `compact --who` (hidden), webchat `send/reload-page --timeout`, attention `forward`/`sweep` (impl only). argparse long forms such as `kernel ls --long/--json` are also unlisted, which kernel/main.md:76 "may take extra arguments" allows.
- Findings: **HIGH 1, MED 7, LOW 11**.
- Cross-cutting causes:
  1. `aoshelp.action_help` runs before every dispatch, so a user-chosen name equal to `help` cannot be acted on (H1, in six domains).
  2. Hand-written parsers do not follow argparse spellings (`--x=v`, prefixes, `--`), although call-abi.md:41 says they should (M7, L9, L11).
  3. Codes 124–127 are passed through from a sub-delivery (M1).

### Where the reason goes, by domain (item 3)

| Domain | Rule | Code |
|---|---|---|
| base default | stdout: `base/call.md:23` "Results and failure explanations go to stdout" | `aosserve.py:192-199`: UsageError → `error: …` on stdout, 2; any other exception → `error: internal error: …`, 1 |
| `aos` command | stderr, one line `aos: …`: `base/cmd/main.md:38` | `lib/base/cmd/aos:28-31` `say()`. ok |
| proc, kernel | stdout; "never print anything to stderr": `proc/kernel/main.md:80` | ok. `procs` forwards the proc's own `e` frames, which main-detail.md:74 allows |
| agent | "agent commands never print to stderr": `agent/main/ctl.md:70` | running agent ok; source S breaks it (L2) |
| eca-usage | stderr `error: `: `agent/eca/eca-usage.md:64` | known, 01-eca LOW-6 |
| peer | "All output is on stdout": `other/peer/main.md:52` | breaks it on a traceback (M3) |
| decl-check / aos-inst | stderr one line: `base/decl.md:75` | not re-checked (01-base F13) |

There are only two plain `argparse.ArgumentParser`s, whose own errors are two stderr lines and exit 2: `eca/claude/eca-usage` (known) and `wca/webchat-llm` (an llm, own contract). Everything else uses `aosargs.AP`, which raises UsageError, so argparse errors become one `error:` text on stdout with exit 2. That text is two lines (message + `usage:`), which base allows ("in English", no line count).

## HIGH

### H1. A name the user may choose as `help` is accepted, then `<action> help` explains the action (exit 0, nothing done); `-- help` is refused too

- Spec: `proto9/spec/base/call-help.md:22` "A user-chosen name used as a level cannot be `help`" (these names are arguments, not levels, so they are allowed); `:32` "To pass `help` as an argument instead, put it on stdin or after `--`"; `base/call.md:76` "0 | Done".
- Code: `lib/base/aoshelp.py:65-74` `action_help` takes any `<action> help` whose action is in the rows. It is called by `help_at` before the word is dispatched: `kerncalls.py:82`, `prochook.py:91`, `agenthelp.py:79`, `llmkdom.py:34`. No name check refuses `help`, and none of these words accepts `--` before the name.

| Domain | How the name becomes `help` | What then happens (verified by running unless noted) |
|---|---|---|
| kernel | `kernel exec --name help T` (`kernexec.name_why('help')` == ''), or any target whose basename is `help` (`kernlib.py:146-152` `new_id`) | `kernel kill help`, `start help`, `sleep help`, `wake help`, `rm help` print the action's help line, exit 0. `procs help state` and `rename help x` exit 2. `kill -- help` exits 2. Only `rm --kill help` reaches it |
| `<domain> hook` (llm kernel, webchat) | `--name help`, or a target named `…/help` (`prochook.py:114`) | `hook <ev> rm help` → help line, exit 0, hook stays; `rm -- help` → 2 (`prochook.py:144`) |
| agent tools, agent hook | `tools add --name help` (`aosdata.py:148` TOOL_NAME), tooldef name `help`, `S/agent/tools/help`; hook `--name help` (`agenthook.py:175`) | `tools rm/get/call help`, `hook <ev> rm help` → help line, exit 0; `-- help` → 2 (`agenttools.py:225,233,269`, `agenthook.py:185`). Same on the source `S agent tools get help` (`agent-src:68`) |
| agent timer | `timer add --name help …` (`timercmds.py:12` NAME_RE) | `timer rm help` → help line, exit 0; `rm -- help` → 2 (`timercmds.py:47`) |
| llm kernel | a preset named `help` in conf (`llmkconf.py:156`) | `llm call help` → help line, exit 0, stdin ignored, no reply JSON; `call -- help` → 2 (`llmkconf.py:208`). By reading |

- What happens: for example, a source folder `/srv/help` → `kernel exec /srv/help` prints id `help` → `kernel kill help` exits 0 with `kill <id>\tstop a proc…` and the proc keeps running. A script that checks the exit code believes it stopped. A blocking hook or timer named `help` can only be removed by editing the saved file.
- Fix options for the owner: refuse `help` as a name at every add/exec/--name/preset load, or let `--` (or a name check before `action_help`) pass `help` as an argument.
- Confidence: verified by running a snippet (kernel, prochook, agent tools/hook, timer); by reading (llm preset).

## MED

### M1. `X agent mail send` exits 124, 125, 126 or 127 from its own delivery, codes base keeps for the caller's side

- Spec: `base/call.md:81,84` "125, 126, 127 | Supplied on the caller's side"; "The called object does not return 125, 126, or 127 itself unless its spec names the case". `agent/mail/main/send.md:35` names no code ("return a non-zero exit code"). 124 is not defined by mail.
- Code: `lib/agent/mail/agentmail.py:282` `rc = r.rc if r.rc not in (3, 4) else 1` passes `mailput.py` through: `:82` 127 "nothing is at R", `:180,183,184,206` 126 busy door, `:208,216` 125 cut answer, `:201,203` 124 no answer in time.
- What happens: `aos req X agent mail send --to /no/such hi` exits 127. Per `base/cmd/req.md` 127 means "X takes no requests now", but X answered; the recipient is what is missing. A receiver's own `put` exit 2 also passes through as 2 ("your call is wrong").
- Confidence: verified by reading.

### M2. peer: `hold help` places a real hold, and `help <word>` ignores the word

- Spec: `base/call-help.md:32` "A sole `help` after any action word also explains that action"; `:15` help "change[s] nothing"; `:31` an unknown word after help → 2.
- Code: `tool/peer/peer:76` prints all of HELP for any argv starting with `help`. In `hold_or_go` (`peer:51-56`), `help` is not a time and does not start with a digit, so it becomes the reason and `peerhold.place` writes the hold and reports it to the window.
- What happens: `aos exec N/peer hold help` → exit 0, sending held, window told. `aos exec N/peer help frobnicate` → exit 0 with the full list.
- Confidence: verified by reading.

### M3. peer: a long `hold` time crashes with a traceback on stderr, exit 1

- Spec: `other/peer/main.md:52` "All output is on stdout"; `main-detail.md:65` a time is a whole number with a unit; the hold limit caps it (`main.md:89`).
- Code: `tool/peer/peerhold.py:21` allows up to 9 digits; `:116` `now + timedelta(seconds=…)`; `peer:110-115` catches only ConfError and NoInstall.
- What happens: `hold 3000000d` → `OverflowError: date value out of range`, a traceback on stderr, exit 1, nothing held, instead of a hold capped at `hold_max`.
- Confidence: verified by running a snippet (helper).

### M4. `agent ask -t nan|inf` takes the message in, then answers exit 1 "internal error"

- Spec: `agent/main/main.md:72` "Any other non-zero code: it was not accepted or not done; you may send it again".
- Code: `agentcalls.py:118` refuses only `<= 0`. `agentask.py:29-31` starts the say thread, then `th.join(max(end - time.time(), 0))`, which raises ValueError (nan) or OverflowError (inf). `aosserve.py:195-199` answers 1. On a source, `agent-src:134-138` catches only UsageError: a traceback on stderr.
- What happens: a caller following main.md:72 sends again, and the message is answered twice.
- Confidence: join(nan/inf) verified by running a snippet; path by reading.

### M5. `agent hook <ev> add -t 0` means no limit, and a negative `-t` blocks every call; the proc hook refuses both

- Spec: `proc/hook/main.md:80-82` a timeout counts as a block; "change it with `-t S`".
- Code: `agenthook.py:157` `type=float`, no check; `aoscaller.py:49` `end = … if timeout else None`. Compare `prochook.py:113` `if a.timeout <= 0: … 2`.
- What happens: `X agent hook before_tool add -b -t 0 /abs/h` gives a blocking hook with no limit; a hang stalls every tool call. `-t -1` kills it at once, so every tool call is blocked. `-t nan` also means no limit.
- Confidence: verified by reading.

### M6. `agent help history` says `append` and `set` take "JSON on stdin"; both store stdin as plain text

- Spec: `agent/main/ctl.md:79,81` "content comes through stdin … The new entry is plain text".
- Code: `agenthelpagent.py:37,39` "add one entry, JSON on stdin", "replace entry n, JSON on stdin"; `agenthist.py:82,110` store `stdin` as `text`.
- What happens: `echo '{"role":"user","text":"hi"}' | X agent history append`, done as help says, stores that JSON string as the entry's words.
- Confidence: verified by reading.

### M7. `aos exec X eca open -a --wait=5` tells the user to run what they just ran

- Spec: `agent/eca/main-screen.md:19-22`; `base/call-abi.md:41` flags follow argparse (`--wait=5` is valid).
- Code: `agenteca.py:25-42` `open_args` raises ValueError on `--wait=5` or `--wait abc`. `eca-attach:44-48` catches it, sets `att=False` and forwards `eca open -a --wait=5` as a request. `agenteca.py:74-77` then refuses `-a` over req: exit 2, "run aos exec … eca open -a".
- Confidence: `open_args` by running (helper), the rest by reading.
