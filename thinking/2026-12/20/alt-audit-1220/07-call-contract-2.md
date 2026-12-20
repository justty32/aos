Item 7 call-contract audit, continued: the LOW findings and the unverified leads (summary and HIGH/MED findings in 07-call-contract.md, per-domain tables in 07-call-contract-3.md).

# 07 — call contract, part 2: LOW findings

## L1. `kernel exec` refuses malformed arguments with 1 or 2, depending on the flag

- Spec: `base/call.md:77-78` "1 | Not done"; "2 | The call is wrong: an unknown word, invalid argument…". The kernel pages say only "non-zero" (`proc/kernel/exec.md:53,67`, `main.md:61`), so base decides.
- Code: `lib/proc/kernel/kernexec.py:33-70`. Run in-process (`kernexec.parse`):
  - `--log a/b` gives 2.
  - A relative `--cwd rel` gives 2.
  - A relative target gives 2.
  - `--name a/b` gives 1.
  - `--env FOO` (no `=`) gives 1.
  - A reserved `--env AOS_PROC_SELF=x` gives 1.
  - A relative `--ns rel.json` gives 1.
  - `kernel rename x a/b` gives 1 (`kernrename.py:25`).
- What happens: a caller that retries on 1 ("not done") and fixes the call on 2 retries a call that can never pass.
- Confidence: verified by running a snippet.

## L2. The source `S agent …` prints `warning:` lines on stderr

- Spec: `agent/main/ctl.md:70` "agent commands never print to stderr … Warnings go in status". `agent/source.md:21`: S answers with the same names.
- Code: `lib/agent/agent-src:48-52` `warn()`, called at `:93,98` for `S agent ask|llm|system|tools|hook`. It prints one line per broken tool or hook link.
- Confidence: verified by reading.

## L3. Exit 124 for a withdrawn `ask`, a code no agent page defines

- Spec: `base/call.md:80` "4 and up | Defined by the domain's spec". `agent/main/main.md:33` says only "not 3". `tools-call/main.md:49` defines 4 only.
- Code: `agentbaseconst.py:23` `TIMED_OUT = 124`, used at `agentask.py:35,63` and `agent.py:136`.
- Confidence: verified by reading. Either the spec names 124, or the code uses 1.

## L4. Words that ignore extra words, or do not explain themselves after a sole `help`

- Spec: `base/call-help.md:32` "A sole `help` after any action word also explains that action"; `proc/main.md:66` an unknown call → 2.
- Code and result:
  - `X agent state help`: `state` is a hidden alias (`agenthelpwords.py:35`), so `action_help` does not find it. The status is printed, exit 0. `status help` explains correctly.
  - `X src junk`, `X state junk` (`agentcalls.py:71-76`), `X agent goal done junk`, `goal clear junk` (`agentgoal.py:121-132`), `X agent hook ev ls junk` (`agenthook.py:150`): the extra words are ignored, exit 0. The proc hook refuses the same `ls junk` with 2 (`prochook.py:143`).
- Confidence: `state help` by running a snippet (helper), the rest by reading.

## L5. The source's `help` stops at `agent hook`; a running agent goes down to the event

- Spec: `agent/source.md:28` "Words after `help` should look deeper, as on the running agent".
- Code: `lib/agent/agentsrc.py:22-23` has no `<event>` level. `S agent hook ev help` falls to "unknown call", 2. `S agent hook help ev` gives unknown_word, 2. A running agent answers both with 0 (`agenthelpwords.level_of`).
- Confidence: verified by reading.

## L6. `attention forward <bad>` and `attention sweep <args>` say the word is unknown, then list it

- Spec: `base/call-help.md:19`: an unknown word explains what this level accepts.
- Code: `attention_core.py:139-148`. A bad argument leaves the row lookup at None, and `unknown_word(w…)` is raised. `X attention forward x` → exit 2 "attention forward: not a word this level takes… It takes: …, forward, sweep". The fault is the argument, not the word.
- Confidence: verified by running `unknown_word` (helper) and reading.

## L7. attention `help` leaves out flags that the spec and the code take

- Spec: `agent/attention/main.md:29` `--origin R` on ask and notify. `main-user.md:24` `answer [--via <way>] <id> <words>`.
- Code: `attention_help.py:3-4,15` has no `--origin` and no `--via`. The parsers take both (`attention_calls.py:33`, `attention_user.py:130`). No row has detail lines, so `attention help ask` repeats only the list line.
- Confidence: verified by reading and running.

## L8. `history summarize --role` is accepted but in neither help nor spec

- Spec: `agent/main/ctl.md:82` "`summarize <range>` … content comes through stdin" (no flag).
- Code: `agenthist.py:118` takes `--role`. `agenthelpagent.py:40` does not list it. `history append --id` is in help but not in `ctl.md:79`.
- Confidence: verified by reading (helper).

## L9. Hand-written flag parsers do not take argparse spellings

- Spec: `base/call-abi.md:41` "Their spelling and order follow python's argparse"; `base/req/main.md:14`.
- Code: the exit is 2 in each case, so only the wording and what is accepted differ.
  - eca `open_args` refuses `--wait=5` (M7).
  - `ecakbase.py:50-79` `parse` (take, adopt, drop, move_to, limit set) takes no prefix.
  - `attention get` (`attention_calls.py:195-199`) knows only `-j`, so `get --json u3` → 2.
  - `timer rm`, `mail rm` and `attention rm` do not take `--`.
  - `human-llm` (`lib/llm/human-llm:20-27`) matches only the token `--mode`: `--mode=park` and a typo such as `--mdoe park` run in ack mode with exit 0, nothing parked (`llm/impl.md:57`).
- Confidence: verified by reading.

## L10. webchat `rm` and `reload-page` pass the tab's code through, so they can exit 3 or 4

- Spec: `webchat/main-send.md:110` "Other subcommands use the same codes, except 3 and 6". `webchat/optional.md` (reload-page) allows 0, 1, 2, 5.
- Code: `wcpage.py:181` `rc = CODES.get(code, 3 if j.phase == 'sent' else 1)` for every job type. `wcsession.py:258` maps only 4 → 0 for rm. `wcreload.py:56` returns `r['rc']` as it is.
- What happens: a tab answering a reload with `gone` → `reload-page` exits 4. An rm answered with phase `sent` → `rm` exits 3.
- Confidence: code by reading. Whether the page script ever sends these is not checked (the script is not in the repo).

## L11. `hu help` exits 2, and only after X is set

- Spec: `base/call-help.md:21` "A program run with words also answers when it can".
- Code: `lib/llm/hu:13` exits 2 first when X is unset. The default branch at `:60` prints the usage and exits 2.
- Confidence: verified by reading.

## Unverified leads

- `X agent timer help` / `X agent help timer` on a one-shot agent: `agenthelp.level_here(('agent','timer'))` is false, so the call reaches `agentcalls.py:237-238` and exits 1 "has no timer proc" instead of answering help or exiting 2.
- `X eca claude` with no more words, on an eca that carries claude, falls into `h_eca` and prints eca's usage (open|close|watch|peek), not the claude level's words (`agentcalls.py:86-92`).
- `mail-exec:59`: if the socket goes between `running()` and `req_stream`, the delivery program returns the caller-side 125–127 as its own.
- Top kernel `K state` with `K/state` missing → `FileNotFoundError` → exit 1 "internal error" (`kerntop.py:79-82`). Reached only in the window where the state file is gone and the sock still answers.
- `TIMER_WAIT=15` (`agentbaseconst.py:29`) answers 1 after 15 s, where `timer/main.md:34` says to hold the request until timer is ready.
