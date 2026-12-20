This file is item 3 of alt-audit-1220: what proto9/test covers, rule counts vs tests per domain, findings, and the top 15 missing test cases (rest in -2/-3/-4.md).

# Test gaps in proto9 — overview and top 15

## What is tested today (committed HEAD 01360727d)

- `check` (decl/, ~40 exact-output cases): `aos decl --check`, `aos-decl-check`, `aos-inst` — ways, places, bad files, `use`, `$ref`, cycle, time limit, signals, `--test`, `-v`, exit codes.
- `ns-exec-link` (5), `ns-sock` (3), `ns-nest-ro` (2): `.exec` given as a link; a socket inside another instance is given, while the instance and a FIFO are refused; a nested kernel under `rest` ro/hidden.
- `eca-peek-llm` (4): the a2a line when eca-llm is missing → `waiting: … llm failed`, and the stub CLI is not run.
- `llm-edge` (4, python, no kernel): `oaicli.body_text` masks the key even when it is `\u`-escaped UTF-16; `hook_seal` does not hang.
- `fit` / `fit-test`: decl.json of `proc` (state, status), `base/req` (help), `base/ext` (ext ls) and `agent/timer` (help text, exit 2 without `--`, `ls -j`). These run against six fixture objects, and every unlisted pair must not fit. `spec/agent/timer/test/late.sh` checks that a timer fires within 2 s. Fixture smoke: boot, exec, `llm set`, `ctl stop`.
- No self-tests in `lib/` or `tool/`. `lib/llm/fake-llm` (park, slowonce, llmfail, use, usage, sum*…) is the fake model below.

In flight (uncommitted, other lines): `eca-kernel-line` now listed in `test/run` (at HEAD it never ran); a `mail` harness (18 letter-shape checks); read-only decl files + fit trees for base, cmd, ext, home, req, proc, hook, kernel, ns, peer. They check help/usage/exit 2/formats, never behaviour over time (restart, kill, concurrency, limits, mid-call failure) — every case below is outside them.

## Rules found vs rules with a test (rough)

Rule = a checkable must/never/only or present-tense sentence; impl pages weigh less.

| Domain | Rules | With a test (HEAD) |
|---|---|---|
| base (req, ext, home, cmd, call*, main*, decl*) | ~590 | ~75 (~60 of them the decl checker) |
| proc (core, hook, kernel, ns) + impl/std/limit | ~515 + ~30 | ~14 (7 ns, 3 proc words, 4 kernel smoke) |
| llm interface | ~75 | 2 (key masking) |
| llm kernel | ~230 | ~1 (hook_seal) |
| webchat | ~140 | 0 |
| other/peer | ~105 | 0 (7 read-only in flight) |
| agent core (main, park, timeout, tokens, hook, source, tools-call, compact, goal, image, llm-self) | ~375 | ~6 |
| agent mail | ~85 | 1 at HEAD (+18 in flight) |
| agent timer | ~50 | ~6 |
| eca (+kernel, claude, a2a) | ~520 | ~4 at HEAD (+7 with kernel-line) |
| attention, wca, aos-mcp | ~255 | 0 |
| **Total** | **~2,950** | **~110 (~4%)** |

## Findings seen while checking (ranked)

1. **HIGH** — A message accepted by `say` but not yet taken into a round is lost on `kill -9`, and `listen` on its id then waits forever.
   - Spec: `proto9/spec/agent/main/restart.md:27` "messages not yet taken into the round at stop … send them all with the next message"; `:37` "Treat it as stopping at the moment of the last save".
   - Code: `lib/agent/agentsave.py:16` (`SAVED` has no `inbox`) and `:49`. `save()` writes `known` (the id) but not the inbox. Each request ends in `save()` (`agentcalls.py:26`), so the id is on disk without its text. After restart, `listen` (`agenttalk.py:55-66`) finds the id known, never answered and not `down`, and blocks. Clean `ctl stop` is safe (`agentround.py:52-58`).
   - Confidence: verified by reading. Test: top case 1.
2. **MED** — A proc shut in without `ps` (no pid namespace) leaves a `setsid`'d child running after it ends or is killed.
   - Spec: `proto9/spec/proc/ns/main.md:148-149` "can kill it and its entire process tree inside … When the target ends, kill remaining processes inside".
   - Code: `lib/proc/ns/ns-run:106-108` only does `killpg(bwrap's group)`. `--die-with-parent` covers only bwrap's direct child, not the setsid'd grandchild. A systemd scope, when used, may cover this; I did not check that path.
   - Confidence: verified by reading (no-scope path). Test: top case 7.
3. **LOW** — A folder symlink named `<name>` is never found as a node interface definition.
   - Spec: `proto9/spec/base/home/main-detail.md:25` "A folder symlink counts as that folder".
   - Code: `lib/base/iface/aosiface.py:37-40`. `os.walk` without followlinks never yields the symlink as `d`.
   - Confidence: verified by reading. Test: in -2.md.
4. **LOW** — `aos-mcp` puts the tool's stderr into the MCP content.
   - Spec: `proto9/spec/agent/aos-mcp/readme.md:42` "the content is stdout from the call".
   - Code: `lib/agent/aos-mcp/aos-mcp:55` (`stderr=subprocess.STDOUT`).
   - Confidence: verified by reading.

Unverified leads:
- A proc under `rest` ro/open reaching the kernel's `.sock` through `/proc/<kpid>/root` (`nsbwrap.py:112-113`). I tried a bwrap approximation in /tmp and the kernel refused it (EACCES), so this is probably not a hole. It is kept only as a regression case in -2.md.
- `--log x.sock` names a log file that `kernclean._goes` (`kernclean.py:14-16`) deletes on every stop: `proc/kernel/log.md:54` vs `main-restart.md:83`.
- With no `token_file`, webchat accepts any non-empty `X-Aos-Bridge` (`wcpage.py:222-224`, `wcbase.py:54`); the spec says nothing.
- `attention_fwd.py:268` counts a cancelled spoken round as answered (`as-attention.md:41`).

## Shared setup for every case (here and in -2/-3/-4)

The harness style follows `test/eca/peek-llm.sh`:
- It sources `decl/lib.sh` and calls `init`, with `R=$W/r`, `aos-boot "$R"` and `trap 'aos-shutdown "$R"' EXIT`.
- It uses `chk NAME REGEX GOT` or `t NAME RC OUT ERR CMD`, and a `waitfor SECS CMD` 0.1 s poll.
- `FAKE=$H/lib/llm/fake-llm`.
- Agent:
  - `A=$(aos req "$R" kernel exec --log a.log "$H/src/fsm-text")`, `P=$R/kernel/procs/$A`
  - `q(){ aos req "$P" agent "$@" </dev/null; }`, then `q llm set $FAKE fake`
  - `rs(){ aos req "$P" ctl stop; waitfor 10 test ! -S $P/.sock; aos req "$R" kernel start $A; waitfor 10 q status; }`
  - `pid9`: pid with `AOS_PROC_SELF=$P` in its environ.
- Stub CLIs (`claude`, `pi`) are small sh scripts first on `PATH`. They append their argv to `$W/<cli>.log` and print a canned answer; a real CLI is never run.
- `tick NAME` is a script that appends NAME to `$W/ticks`.
- No case needs a real model.

## Top 15 cases (most valuable first)

1. **agent-k9-queued-kept** — `agent/main/restart.md:27,37`.
   - Steps: `q say "slowonce $W/o 30 a"`; wait for status `busy`; `b=$(q say b | tail -1)`; `kill -9 $(pid9)`; `aos req $R kernel start $A`; `q say c`; `timeout 10 aos req $P agent listen $b`.
   - Expected: rc 0, answer has `a`, `b`, `c`. Today 124 (finding 1).
2. **peer-letter-survives-failed-push** — `other/peer/main.md:62` "A letter leaves its stub only after the push succeeded".
   - Setup: two roots, a bare hub `git init --bare $W/hub.git`, and ports per -4.md.
   - Steps: send a→b (`agent mail send --to $W/pa/b/root/main hi`); `mv hub.git off`; `pa sync`; `pa ls`; `mv off hub.git`; `pa sync`; `pb sync`.
   - Expected: the first sync gives rc 1 `failed (1 in a row)` and `ls` still counts 1. Afterwards `sent 1`, `received 1`, and the letter is in b exactly once. fake-llm.
3. **llmk-key-never-leaks** — `llm/kernel/key.md:18` "Never include keys in argv, stdin, stdout, state, log, or files under `L/llm/`".
   - Setup: llm kernel L (see -4.md) started with `--env TK=sk-test4242abcd`; model `leak` → stub `echo "up: $LLM_API_KEY"; exit 1`, with `key_env TK`; a before_call hook that touches `$W/saw` if `$TK` is set.
   - Steps: call `leak`, then `grep -rF sk-test4242abcd $L/llm $L/log`.
   - Expected: rc 1, `up: ***`, grep finds nothing, no `$W/saw`.
4. **eca-cancel-returns-slot** — `agent/eca/kernel/main.md:71` "However the holder ends (cancelled, timed out, killed) … the slot is returned".
   - Setup: eca-kernel K with `pi` max 1; `src/eca-claude` E with llm `eca-llm pi --eca-kernel K`; stub `pi` sleeps 30.
   - Steps: `agent say hi`; wait for `running 1`; `agent ctl cancel`.
   - Expected: within 5 s, `eca-kernel queue` line 1 is `running 0 waiting 0`, the stub pid is gone, and the ledger has a line with `"rc": null`.
5. **kernel-sigkill-reboot-no-double** — `proc/kernel/main-detail-restart.md:23` "If the old process … is still alive, do not start a second one".
   - Steps: proc `s` (`echo $$ >$AOS_PROC_SELF/pid; exec sleep 300`); `kill -9 $(cat $R/kernel/pid)`; `aos-boot $R`; `kernel start s`.
   - Expected: `ls -l` shows `s` `sleeping`; start rc≠0 matching `still running from before`; exactly one process has `AOS_PROC_SELF` = that instance.
6. **kernel-shutdown-boot-keeps** — `proc/kernel/main-restart.md:72-73`, `exec.md:30,41`.
   - Steps: `exec --name a --env TOK=v1 --cwd $W/cw --log a.log`; `exec --name b`, then `kill b`; `aos-shutdown`; `aos-boot`.
   - Expected: a running, b stopped; a sees `v1 $W/cw` again; `a.log` has 2 `kernel: starting` lines; `registry.json` mode 600 and no `v1` in it.
7. **ns-tree-killed** — `proc/ns/main.md:148-149`.
   - Steps: list `{"fs":{}}`; stub `setsid sleep 300 & echo $! >$AOS_PROC_SELF/child; exec sleep 300`; `kernel kill t`. A second stub exits while its setsid child lives.
   - Expected: `kill -0 $(cat child)` fails within 6 s in both. Expected to fail today (finding 2).
8. **agent-ask-at-stop** — `agent/main/restart.md:56` "reply immediately to an ask still waiting … with exit code 3".
   - Steps: `q ask "slowonce $W/s 30 q" &`; wait for busy; `aos req $P ctl stop`; `rs`; `q say n`; `q listen m1`.
   - Expected: ask rc 3 within 7 s, last line `m1`; after restart status line 2 `^waiting: m1`; listen rc 0 with both lines.
9. **timer-missed-once-skip** — `agent/timer/main.md:77-78`.
   - Steps: `q timer add --name o --every 6 --missed once -- $W/tick o`, and the same with `s`/`skip`; wait for the first ticks; `ctl stop`; sleep 13; start; sleep 2.
   - Expected: `o` ticked exactly 2 times, `s` exactly 1. No model.
10. **compact-fail-intact** — `agent/compact/main.md:82` "leave history entirely unchanged".
    - Steps: 8 says (16 entries); `q history ls -j -a >b`; `q compact sumfail`.
    - Expected: rc 1 `^error: compact failed:`; history equals `b`; status `idle`; a `compact_failed` event. fake-llm `sumfail`.
11. **llmk-stop-answers-stopping** — `llm/kernel/main.md:142` (queued calls get `stopping`, exit 1; sent calls are waited for).
    - Steps: `limit 1`; call `slow 3` &; call `hi` &; `ctl stop`; one more call.
    - Expected: the first gives rc 0; the other two give rc 1 `llm kernel $L: stopping`; `$L/llm/status` is gone after.
12. **req-incomplete-125** — `base/req/main.md:88` "The caller supplies exit code 125".
    - Setup: a python AF_UNIX stub replying `o 3\nhi\n` (no end frame), and `…x 0\nzz` (trailing bytes).
    - Expected: `aos req` rc 125 for both, stdout `hi`, and a stderr line explaining the incomplete reply. No boot.
13. **kernel-log-not-through-link** — `proc/kernel/log.md:57` "if `P/<name>` is a link … do not open it".
    - Steps: proc with `--log l.txt` whose first run does `ln -sf $W/victim $AOS_PROC_SELF/l.txt; exit 0`; then `kernel start v`.
    - Expected: start rc≠0 naming the link; `$W/victim` byte-identical (`cmp` with a copy); `ls -l` `stopped`.
14. **attention-letter-answer-once** — `agent/attention/as-attention.md:23-34`, `main-user.md:40-45`.
    - Setup: U and A are `src/human`; `aos req $U ext add attention`.
    - Steps: A mails U; replay the same `new_mail` through `attention forward mail`; `attention answer u1 yes`.
    - Expected: one item only; A gets exactly one letter with `re` = its letter; `attention ls` is empty. No model.
15. **eca-guard-hook-verdicts** — `agent/eca/guard.md:22-48`. No boot.
    - Setup: `$W/x/eca/guard/conf.json` `{"scratch":["$W/s"]}`.
    - Steps: pipe a PreToolUse Bash `rm -rf /home/u/x` into `eca-guard-hook $W/x --mode block`, then `--mode log`, then the same `rm` on `$W/s/a`, then `notjson`.
    - Expected:
      - block: a `permissionDecision` `deny` JSON, exit 0, one `deny` log line;
      - log: no stdout, one line;
      - scratch path: nothing;
      - bad input: exit 0, verdict `error`.
