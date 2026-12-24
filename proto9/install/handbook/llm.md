llm: an llm kernel L stands in front of the real models, queues the calls and keeps the keys. You ask L; L is a full path, often `$AOS_LLM_KERNEL`, and P is a preset. An agent's own model line is on page agent.

# what

## llm kernel

A running thing that takes `llm call` and sends it on to a model it has recorded, a few at a time. It is not a kernel of procs: it starts nothing. An agent can carry one at its own level; then L is that agent's root.
Spec: `spec/llm/kernel/readme.md`

## llm

Anything that takes a conversation as JSON on stdin and prints one reply. `llm call` of L is one; so is the program in an agent's model line.
Spec: `spec/llm/readme.md`

## model name

L's own name for a model, such as `smart-good`, which may say only what it can do. The real upstream name stays inside L.
Spec: `spec/llm/kernel/main.md#/Model names`

## preset

A ready set of a model and flags, called by its name. In the standard llm kernel its "model" may be a list in order: a call goes to the first one a limit does not block, and the reply says which in "model".
Spec: `spec/llm/kernel/main.md#/preset`
Spec, a list of models: `spec/llm/kernel/impl/main.md#/A preset with a list of models`

## AOS_LLM_KERNEL

The env name a model line uses for which L to call, so the same line works in any tree. Give it when the thing is started.
Spec: `spec/llm/kernel/main-detail.md#/llm call asks the model once`

## files

`L/llm/` holds the readable files `models`, `presets`, `status`, and the ledger of calls by day.
Spec: `spec/llm/kernel/main.md#/llm status`
Spec, the ledger: `spec/llm/kernel/tokens.md#/Ledger`

# req

## llm models

- See the models you may call:
  `aos req L llm models`
- See them as JSON, with what each takes and gives back:
  `aos req L llm models -j`

Spec: `spec/llm/kernel/main.md#/llm models`

## llm presets

- See the presets: name, model, flags, and what each is for:
  `aos req L llm presets`

Spec: `spec/llm/kernel/main.md#/llm presets`

## llm call

- Ask a model once:
  `echo '{"system": "be short", "history": [{"role": "user", "text": "hello"}]}' | aos req L llm call --model smart-good --from me`
- Ask through a preset:
  `echo '{"history": [{"role": "user", "text": "hello"}]}' | aos req L llm call P --from me`
- An agent needs no `--from`: it says who it is in stdin, as `"agent"`. Its line is just `aos req L llm call --model M`.

Mind: exit 1 may work later, 2 means change the call. `spec/llm/kernel/main.md#/llm call exit codes`
Mind: exit 5 means blocked, so retrying will not help: by a hook, or by a limit of ours. `spec/llm/kernel/hook.md#/Blocked` `spec/llm/kernel/impl/main.md#/When the llm kernel judges`
Spec: `spec/llm/kernel/main.md#/llm call asks the model once`
Spec, the conversation on stdin: `spec/llm/main.md#/stdin`

## AOS_LLM_KERNEL

- Start an fsm whose model line calls L:
  `aos req "$AOS_KERNEL" kernel exec --env AOS_LLM_KERNEL=L --cwd "$PWD" $AOS_HOME/src/fsm-text`

Spec: `spec/llm/kernel/main-detail.md#/llm call asks the model once`

## llm tokens

- See today's use, per model and caller name:
  `aos req L llm tokens`
- See another day's use:
  `aos req L llm tokens --day 2026-12-01`

Mind: use is recorded, not stopped; a caller name is whatever `--from` or the calling agent said. `spec/llm/kernel/tokens.md#/Usage is recorded, not enforced`
Spec: `spec/llm/kernel/tokens.md#/llm tokens`

## llm queue

- See the calls being sent and waiting, each with its number, and whether the line is held:
  `aos req L llm queue`

Spec: `spec/llm/kernel/queue.md#/llm queue lines`

## hold, go, drop, move_to

- Stop sending (calls in flight finish; waiting and new calls wait), for 10 minutes or until go:
  `aos req L llm hold 10m fixing the upstream --from <you>`, `aos req L llm go --from <you>`
- Drop call 7 (its caller gets 5 and your reason), or move it first among the waiting:
  `aos req L llm drop 7 too big --from <you>`, `aos req L llm move_to 7`

Mind: a hold stops the line for every caller; say so before you hold. A reason reaches the caller's model: keep it a short fixed sentence.
Spec: `spec/llm/kernel/queue.md`

## llm limit

- See the limits, each with its number:
  `aos req L llm limit ls`
- Set limit 2's max to 4, from the next call judged:
  `aos req L llm limit set 2 4 --from <you>`

Mind: a max is 0 or more, but a limit on `running` stays 1 or more; to stop sending, hold. `spec/llm/kernel/impl/main.md#/llm limit`
Spec: `spec/llm/kernel/impl/main.md#/When the llm kernel judges`

## notices, quiet, window letters

- When the line goes bad (a backlog, a model unreachable, failing or timing out, a hook broken, ...), L says one line, starting `[llm line]`, to the agent that carries it (from `<X>/llm`). It holds only counts, names and times, never a call's content or an upstream's words. A stand-alone L only logs it.
- Hold the notices for a while (letters to the window still go; a restart ends it):
  `aos req L llm quiet 30m reading the logs --from <you>`, `aos req L llm quiet off --from <you>`
- Thresholds are in `L/llm/notify.json`; the window that gets letters (a hold, a hold or a bad condition lasting long, a hook given the calls' content) is in `L/llm/window.json`. Unsent letters wait in `L/llm/outbox.json`.

Mind: a notice is not an order; the line keeps running. If nothing gets better, the window hears of it.
Spec: `spec/llm/kernel/impl/notify.md`

## llm reload

- Read the model list again while L runs (models, presets, keys; not `"limit"`), losing no call:
  `aos req L llm reload --from <you>`

Mind: all or nothing; exit 1 says why. Calls already in keep their model and key.
Spec: `spec/llm/kernel/impl/reload.md#/llm reload`

## llm status

- See whether L is idle, busy or stopping:
  `aos req L llm status`

Spec: `spec/llm/kernel/main.md#/llm status`

## llm hook

- Run a program before each call, able to block it:
  `aos req L llm hook before_call add -b -- <program> [argv...]`
- See the hooks:
  `aos req L llm hook ls -a`

- Give a hook the calls' content too (the whole stdin of each call):
  `aos req L llm hook before_call add --content --name <name> -- <program> [argv...]`

Mind: a hook can block a call but not change it. `spec/llm/kernel/hook.md#/Hooks block but do not change`
Mind: give `--content` only when the hook needs it; adding one is logged and the window gets a letter. `spec/llm/kernel/hook.md#/A hook that reads the content`
Spec: `spec/llm/kernel/hook.md#/Hooks are under L's llm`

## ext add llm

- Make a running agent an llm kernel too, at once (it reads `X/llm/conf.json`, else its source's `llm/conf.json`):
  `aos req X ext add llm`
- Take it off (waiting and new calls get 1, calls in flight finish, `X/llm/` stays):
  `aos req X ext rm llm`

Mind: X's own model line must not point at X; do not stop X or put it to sleep to save cost, the line stops for everyone. `spec/llm/kernel/as-llm.md#/Not stopped to save`
Spec: `spec/llm/kernel/as-llm.md#/How to carry it`
Spec: `spec/llm/kernel/as-llm.md#/Remove`

# works

## llm call

How one call goes through L, in the order it happens:

1. A call naming no known model, or a flag the model does not take, is refused with 2 at once. `spec/llm/kernel/main.md#/Which model llm call uses`
2. The `before_call` hooks run, and a blocking one stops the call with 5. `spec/llm/kernel/hook.md#/before_call`
3. The call waits in a first-come queue for a free place. `spec/llm/kernel/main.md#/Queue`
4. L sends it on with the key it keeps on its side. `spec/llm/kernel/key.md#/Keys stay on L's side`
5. One reply comes back, and L does not retry a failure. `spec/llm/kernel/main.md#/L does not retry`
6. One line goes into the ledger. `spec/llm/kernel/tokens.md#/Ledger`

Ours, not the spec's: the model list, keys and limits are in `spec/llm/kernel/impl/main.md#/Model list`

## names

How an agent ends up on a real model:

1. A shipped fsm source writes only a capability name and `$AOS_LLM_KERNEL`. `spec/llm/kernel/impl/main.md#/Model names`
2. The agent is started with that env name set to an L. `spec/llm/kernel/main-detail.md#/llm call asks the model once`
3. That L records the name with the real model behind it. `spec/llm/kernel/main.md#/Model list`
