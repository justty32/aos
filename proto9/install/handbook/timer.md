Timer: an agent X runs a program for itself when it is due, once or again and again. You ask X's root; to set one on yourself, X is `$AOS_AGENT_SELF`. After `--` comes a program by its full path, never a bare request.

# what

## timer

A list of programs X runs when due, kept with X and carried over a restart. It runs only while X runs.
Spec: `spec/agent/timer/readme.md`

## missed

A run that came due while X was stopped or the machine slept. `--missed once` makes up one run on return, `--missed skip` none.
Spec: `spec/agent/timer/main.md#/Missed`

# req

## timer add

- Run a program once, ten minutes from now, named check:
  `aos req X agent timer add --name check --after 10m -- <program> [argv...] < /dev/null`
- Have X told something every hour:
  `aos req X agent timer add --every 1h -- $AOS_HOME/bin/aos req X agent say --from X 'look at the build' < /dev/null`
- Run a program every day at nine:
  `aos req X agent timer add --at 09:00 --every 1d -- <program> [argv...] < /dev/null`
- Wake sleeping agent 3 at nine, from P, the agent that is its kernel:
  `aos req P agent timer add --at 09:00 -- $AOS_HOME/bin/aos req P kernel wake 3 < /dev/null`

Mind: `add` reads stdin to its end and gives it to each run. Leave out `< /dev/null` only to pipe something in: with a stdin left open, as in some CLIs' shell tools, it waits. `spec/agent/timer/main.md#/timer add`
Mind: to send a request, run `aos req` as in the second line, with X as a full path.
Mind: a timer stops while X is stopped and cannot wake it; wake X from its kernel, as in the last line. `spec/agent/timer/main.md#/It cannot wake itself`
Spec: `spec/agent/timer/main.md#/timer add`
Spec: `spec/agent/timer/main-detail.md#/timer add`

## timer ls

- See the timers, when each runs next and how it last ended:
  `aos req X agent timer ls`

Spec: `spec/agent/timer/main-detail.md#/timer rm and ls`

## timer rm

- Take the timer named check out:
  `aos req X agent timer rm check`

Mind: a run going on is not killed. `spec/agent/timer/main.md#/timer rm and ls`
Mind: a timer from X's source stays removed at later starts; `timer add --name <name> ...` and a restart bring the source's back. `spec/agent/timer/main.md#/Timers from the source`
Spec: `spec/agent/timer/main.md#/timer rm and ls`

# works

## timer

How a timer runs, in the order it happens:

1. X runs timers in a proc of its own, not one the kernel lists, and only while it has timers. `spec/agent/timer/impl.md#/No timers, no timer proc`
2. When due, the program runs in X's cwd with `AOS_AGENT_SELF` and `AOS_TIMER` in its env, and its stdin is what `add` got. `spec/agent/timer/main.md#/Due`
3. If the run before has not ended, this run is skipped. `spec/agent/timer/main.md#/Due`
4. Only the exit code counts; a failure fires `timer_failed` and waits for the next time. `spec/agent/timer/main.md#/Failure`
5. It keeps running while X is busy or paused; a `say` it sends joins the round. `spec/agent/timer/main.md#/Calls go on when agent is busy`
6. When X stops, its timers stop; when X starts, missed runs are made up per `--missed`. `spec/agent/timer/main.md#/timer when agent stops and starts`

Ours, not the spec's (the timer proc, its numbers, its log lines, where the list is kept): `spec/agent/timer/impl.md`
