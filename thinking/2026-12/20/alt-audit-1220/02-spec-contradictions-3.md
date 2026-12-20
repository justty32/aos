This file continues the reading results of item 2 of alt-audit-1220: contradictions between pages of `proto9/spec`, part 3 of 3 (LOW findings, order breaks, and unverified leads).

# 02 — spec contradictions (3/3)

Paths are under `proto9/spec/`. Each item is A vs B, then why the two conflict. Confidence is "verified by reading" unless the item says otherwise.

## LOW

- **L1 — A kernel under a kernel: impl's flat 20 s can break the "long enough" rule.**
  - A: `proc/kernel/main-detail.md:57` "must be long enough to kill those under it and then end"
  - B: `proc/kernel/impl.md:20` "A proc whose instance has a `kernel/` folder … counts as a kernel itself and gets 20 seconds."
  - A middle kernel whose child is also a kernel may need the full 20 s for the child alone. Confidence: suspected (a logical consequence; not measured).
- **L2 — Kill time: agent pages say "at most 5 seconds" with no exception; kernel gives kernels longer.**
  - A: `agent/main/restart.md:62` "SIGKILL after a kernel waits the full 5 seconds". The same phrasing is in `agent/timer/main.md:32`, `agent/tools-call/main.md:27` and `agent/mail/main/event.md:70`.
  - B: `proc/kernel/main-detail.md:57` and `proc/kernel/as-kernel.md:52` "The agent is itself a kernel too; when killed, it gets longer"
  - An agent that carries kernel gets more than 5 s.
- **L3 — The kernel exits 3 to mean "refused, another kernel serves K".**
  - A: `proc/kernel/impl.md:29` "it tries again for 2 seconds, then exits 3 with `error: kernel: K is served by another kernel already …`"
  - B: `base/call.md:79,83` (3 = accepted, not finished; it cannot be redefined)
  - This is a process exit code in an impl page, so the weight is low. `aos-boot` reads it.
- **L4 — `--log <name>` with another name is called "the optional log of proc", but proc finds only `log` and `log.*`.**
  - A: `proc/kernel/log.md:15` "This file is the optional log described in aos-spec/proc."
  - B: `proc/log.md:103` "`X log` searches only `log` and `log.*` … Other names (for example `out.txt`) are not found."
  - `proc/kernel/log.md:66` admits that `P log` does not find it, which contradicts its own line 15.
- **L5 — Who opens `X/log`: the main rule and the detail disagree.**
  - A: `proc/log.md:37` "a proc prints to its own stderr rather than opening `X/log` itself"
  - B: `proc/log.md:118` "the proc chooses whether to connect its own `X/log` or provide no log"
- **L6 — Cleanup after a forced kill: proc gives it to "what starts it", and the kernel declines it after its own death.**
  - A: `proc/main-detail.md:19` "Anything the proc had no time to remove … is cleaned up by what starts it."
  - B: `proc/kernel/main-restart.md:93` "The kernel does not sweep for it separately when it starts again."
- **L7 — 127 from the kernel itself: main names one case; the detail adds a second.**
  - A: `proc/kernel/main.md:105` "This is the case this spec names as an exception"
  - B: `proc/kernel/main-detail.md:29` "`procs` on a stopped or sleeping proc: … the exit code is the 127 … The kernel adds one English line on stdout"
  - `base/call.md:84` asks each case to be named.
- **L8 — The checker's time limit and `aos-inst`'s grace do not fit together.**
  - A: `base/decl.md:104` "N + 1000 ms. … SIGTERM to the require's process group, waits 0.5 s, then SIGKILL"
  - B: `base/decl-detail.md:63` "SIGTERM, then, after 2 s, SIGKILL"
  - `aos-inst`'s 2 s grace cannot finish inside the checker's 1 s slack. Confidence: the numbers are verified; the effect is inferred.
- **L9 — The default `use` is found "beside the checker"; the spec says a bare name is looked up in `PATH`.**
  - A: `base/impl.md:15` "The default `use` of the inst way is `aos-inst`, found beside the checker."
  - B: `base/decl.md:83` "A bare name is looked up in the `PATH` of the environment the require runs in"
- **L10 — `.decl` as a mapping key "nothing reads", while decl.md reads `Y/.decl*`.**
  - A: `base/main-detail.md:59` "`".decl"` (kept as a name; nothing in this spec reads it)"
  - B: `base/decl.md:24` "`Y/decl/*.json   Y/decl.json   Y/.decl/*.json   Y/.decl.json`"
- **L11 — A bare `aos` is listed as a usage error with no condition.**
  - A: `base/cmd/main-detail.md:9` "A usage error is `aos`'s own: no subcommand, …, and the exit code is 2."
  - B: `base/cmd/shell.md:11` "With no arguments and both stdin and stdout connected to terminals, `aos` starts an interactive sub-zsh."
- **L12 — The `aos decl` example cannot come from the real timer decl.**
  - A: `base/cmd/decl.md:14-18` `--spec /r/spec/agent/timer` … "2 passed, 1 failed, 1 files"
  - B: `agent/timer/decl.json` has 5 requires.
- **L13 — The layout checker has two names.**
  - A: `base/req/readme.md:20` "the checker layout-check"
  - B: `base/req/top.md:22` "is called aos-layout-check"
- **L14 — Two hooks ship, or one.**
  - A: `agent/compact/main.md:97` "One such hook ships as syntactic sugar."
  - B: `agent/compact/impl.md:11` "Two notify hooks ship"
  - `agent/compact/readme.md:21` also says two.
- **L15 — "Stopped round" is defined narrower than it is used.**
  - A: `agent/main/ctl.md:46` "A stopped round is a round that stopped because its llm call failed."
  - B: `agent/park.md:43` "A parked round counts as stopped: `ctl retry` reruns it"
  - C: `agent/main/restart.md:39` "it is a stopped round with the reason `the agent was cut off`"
- **L16 — llm-self says tools get "the same two extra env variables"; agent says tools get one.**
  - A: `agent/llm-self/readme.md:7` "the same two extra env variables as tools"
  - B: `agent/main/llm.md:75` "When calling a tool, env has one extra variable, `AOS_AGENT_SELF`"
- **L17 — The agent invites resending any non-zero code; base says change a wrong call first.**
  - A: `agent/main/main.md:72` "Any other non-zero code: … you may send it again if you want."
  - B: `base/call.md:78` "2 | The call is wrong … Change it before sending again"
- **L18 — eca calls exit 0 "the "not done" case" of compact.**
  - A: `agent/eca/restart.md:20` "Return exit code 0 … This is the "not done" case in "Which part is replaced" in aos-spec/agent/compact"
  - B: `agent/compact/main.md:53` has no "not done" wording, and `base/call.md:77` uses "Not done" for exit 1.
- **L19 — interrupt narrows when `eca_stop` is sent; hook.md does not say so.**
  - A: `agent/eca/claude/hook.md:39` "The CLI finishes a turn, including one ended by an error or stopped"
  - B: `agent/eca/eca-a2a/interrupt.md:28` "`eca_stop` sent, only when the mark is that turn's"
- **L20 — Smaller drifts.**
  - `agent/attention/main-user.md:16` "`--more` takes a batch three times as large" vs `agent/attention/standard.md:84` "multiplies the three by a factor (shipped: 3)". This is main fixing a shipped number.
  - `other/peer/main.md:1` "its five actions" vs `other/peer/main.md:52`, which lists six: "`sync`, `ls`, `status`, `hold`, `go`, and `help`".
  - `impl/main.md:13` puts the code for `spec/<path>` in `lib/<the same path>`, but `other/peer/impl.md:7` says "The program is `proto9/tool/peer`".
  - `impl/py/main.md:45` uses `proto9/tool/speccheck` (package `lib/aosspeccheck/`) as its example. That folder now holds only `__pycache__`; the checker is `spec/spec/.exec`.
  - `agent/wca/main.md:25` "The adapter always gives a name … `--from` to this wca's endpoint" vs `agent/wca/main.md:33`, which says that without `AOS_AGENT_SELF` "the adapter does not know which agent it works for".
  - attention pages break "What to leave out" (`spec/writing.md:37`). `agent/attention/impl.md:66` says "the user's decision of 12-17, after the first build did it against the plan". `agent/attention/readme.md:17` opens "Why" with "Before attention, …".

## Order: later words in earlier specs (by concept)

These conflict with `readme.md:18` "A later spec uses the words of earlier ones" and `spec/main.md:43` "base … tries not to mention any other spec". Mentions by `aos-spec/` path are tabled in 02-spec-consistency.md.

- `base/req/main.md:115-117` sets a rule "for a proc that accepts requests (kernel, agent) … only to running kernels and agents". That is proc, kernel and agent words inside base/req.
- `base/home/main.md:21` "kernel is a command and goes in `bin/`, as `aos-kernel`".
- `base/ext/main.md:51` "For example agent and kernel".
- `proc/kernel/as-kernel.md:27-28` builds a kernel rule on agent's timer and `started` event ("first stop the timer … send `started`, then start the timer"). Agent in turn depends on kernel, so the two depend on each other. spec/main.md:41-42 asks to pull the shared part out first.

## Unverified leads

- `proc/decl.json` asks `state`/`status` by request, so a proc with no sock can never fit `aos-spec/proc`. I did not check whether proc/readme.md limits the spec to procs that take requests.
- `proc/main-detail.md:13` removes the request entries first when stopping starts. If that holds, `X state` by request can never answer `stopping` (`proc/main.md:36`).
- `agent/timer/decl.json` require 2 pins `-t` default 60 and the `--missed` default. `test/late.sh:28-31` pins 6 TAB fields in `ls`. No timer rule page states these numbers or columns: the decl rests on facts that are only in `help`, which `agent/timer/main.md:9` hands the call shape to.
- `agent/timer/main.md:70` "Do not keep the target's stdout" vs `:85`, where `timer_failed` carries `"output"`, the last lines of stdout.
- `X/eca/busy` is used in `agent/eca/eca-usage.md:9`, `eca-a2a/events.md:21` and `interrupt.md:28`, but only `eca-a2a/impl.md` says what it holds. No rule page says who writes or removes it.
- `agent/attention/main.md:49` lists `replaced` as a `listen` outcome, yet `listen` is for asks and `--replace` is for notify only.
- `base/ext/main-detail.md:15` gives exit 1 for `ext add` of a name the level does not know. base's 2 covers "an unknown word, invalid argument", and `rm` of an unknown name is only "non-zero".
- `proc/log.md:150` quotes "belongs to the proc spec" from "Wrap the endpoint's top level". The phrase is not in `base/req/top.md`.
