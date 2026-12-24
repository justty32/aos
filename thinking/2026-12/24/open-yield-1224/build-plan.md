This is the plan for the formal build line of "a person opens the screen, the agent gives way" (yield): behaviour, files, spec words, tests, checks on a real eca.

# yield: build plan

← [README](README.md) · facts: [read-round](read-round.md), [read-around](read-around.md), [trial](trial.md), [soft](soft.md), [proto](proto.md) · the three designers: `draft-*.md`, `reply-*.md`

## Words

- **yield**: an open that stops the agent's off-screen call and keeps its round. Not a cancel (nothing is dropped) and not a failure.
- **yielded round**: the kept round. Its askers still wait for it.
- **hold**: while it lasts, the agent starts no round, although its screen is open.

Trap seen in V9: messages that flow in BEFORE the yielded round get answers that also talk about the cut work. So the yielded round always goes first.

## Behaviour (part 1, Claude Code)

1. `aos call X eca open -a` sends `eca open --yield`. The bare `aos req X eca open` does as today: it refuses while a round runs, and its sentence now also names `--yield`. `--wait [S]` (with or without `-a`) keeps today's meaning and never cuts. `--yield` with `--wait` is a usage error (2).
2. Order inside `eca open --yield`. Nothing is changed before step 4.
   1. Every refusal of today (`open_line`, guard, hooks.json, fork recap not given yet).
   2. Claim `screen_opening`: from here no model call can start.
   3. The slot (below). No slot: release the claim, refuse, nothing cut.
   4. Mark the round `yield` (an event beside `cancel`), save, stop the call.
   5. Wait until the keeper, the CLI and everything below them are gone. Only then start the screen.
   6. If the screen does not start: release the claim and run the yielded round again at once.
3. Stopping the call: SIGTERM to the CLI on record (eca-run passes it on), always; after `YIELD_GRACE_S = 3`, today's kill of the tree. No interrupt request on stdin: its transcript says "rejected, interrupted by user", and the model then refused the round when `eca go` put it back (proto V3, 2 of 2; after SIGTERM or a kill it did it, 4 of 4). Cost: half-written text is lost, and the stopped call leaves no usage line, as with today's cancel (the ledger is not touched here).
4. An answer that came complete (exit 0, readable reply) before the stop took hold counts, and nothing is kept.
5. A summary call of compact is stopped the same way and ends as a failed compact. A CLI that only stays for background jobs is ended as `eca close` does; the reply lists the jobs.
6. The hold starts when the agent had unanswered work at the open: a call, a round between two calls, or a message in the inbox. An idle agent's screen never holds.
7. The hold ends at the first of:
   - the screen is gone: the yielded round runs first, alone, off screen; then the queue;
   - `eca go`: the yielded round goes into the screen as the round it is (its answer is the askers' answer), then the queue flows as in any open screen;
   - no turn ran and nothing was typed for the quiet time: the same as `eca go`.
   `eca go` returns at once. It puts in only when no turn runs in the screen; otherwise after that turn. Without eca-a2a only the first applies, and `eca go` says so.
8. A person's Escape on the yielded round put back in: it returns to held, and only `eca go` or the end of the screen starts it again (not the quiet time).
9. In front of the words at every rerun of a yielded round, only in what is sent (as CUT_NOTE): "(a person opened your screen S s into this and it was stopped; a tool shown as killed or interrupted may have run; what was asked may have been finished in the screen since: look at the conversation and the files, do not repeat what is done, then answer)".
10. Shown. `eca open` prints before the name, and the tmux status line says: `gave way: 1 round cut after 312 s, 7 messages wait; they run after /exit, "eca go", or 10 min quiet`. `agent status`: `yielded: <ids> since <T> (a person has the screen)`, not `waiting:`.
11. Askers: `ask -k` and `listen` go on waiting. A plain `ask` ends with 3 and the id, as for any stopped round.
12. Over a restart the group is kept. Started again with no screen: it runs at once (as rounds the screen blocked do today).

### The slot (only with `--eca-kernel`)

- Try `take claude --how screen --nowait`. Given: go on.
- Else, when the call holds a slot: `adopt <number> <key> --how screen` BEFORE anything is stopped. The key: eca-run writes it into `X/eca/slot` (file mode 0600). K judges the slot anew as a screen, itself not counted, and refuses without changing anything. eca-run already leaves its CLI running when its slot is adopted away (`ecakhold.keep`). The pane then adopts from the agent as today. So a cut is never followed by "no slot".
- Else (the call itself only waits in K's line, or an eca-run without a key): refuse, name the holders, cut nothing.
- No limit is changed. The host took this over `move_to 0`: two opens at the same moment could both move to the front, and one would be cut and then refused.

## Part 2 (after part 1 is in use)

- No free slot: `open -a` waits at the front of K's line, says who holds the slots; Ctrl-C leaves the line.
- codex and pi: SIGTERM then kill; a first codex turn whose thread id is not known yet is refused (use `--wait`). Until then both refuse as today.

## Files

| file (proto9/lib/agent/) | change |
|---|---|
| `eca/agenteca.py` | `open_args`: `--yield`; `eca_open`: the order above; new word `go`; help rows |
| `eca/eca-attach` | `open -a` without `--wait` sends `--yield` |
| `eca/agentecacall.py` | `screen_claim(yield)`: claim while a call runs, then stop it and wait for `llm_end` |
| `eca/agentyield.py` (new) | mark, stop, hold, quiet clock, `go`, status line; `agentscreen.py` and `agentround.py` have little room |
| `eca/ecallmkeep.py` | nothing, if SIGTERM goes from the agent to the CLI on record (the prototype's hack did it in the keeper); check that the keeper then ends the call by itself |
| `agentround.py` | the loop's wait also asks "held?" (plug point); after the call the `yield` test comes before the `cancel` test and ends in `finish(…, yielded=…)`; the retry of a yielded group takes nothing else along |
| `agent_state.py`, `agentsave.py` | the group keeps `yielded: {at, ran, escaped}`; never merged by `merge_stalled`; where = `yielded` |
| `agenttimeout.py` | the second note beside `CUT_NOTE` |
| `eca/agentscreen.py` | `screen_watch` does nothing while the screen is opening, else the round reruns before the screen exists; screen gone → yielded group first; Escape on it → held; `eca close` the same |
| `eca/eca-a2a/ecaa2arun.py` | "no inbox yet" in the first 10 s after the screen opened: wait for it instead of blocking (trial T2) |
| `mail/mailgatefree.py` | a held screen is not free |
| `eca/kernel/ecaktake.py`, `ecakhold.py`, `ecakslotfile.py`, `agentecaslot.py` | `adopt … --how`, the key, the take-over |
| `../proc/watch/` | `yielded:` is no trouble while the screen is up |

## Spec pages and tests

In [build-tests](build-tests.md).
