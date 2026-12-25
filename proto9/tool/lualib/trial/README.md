A trial that can be deleted as one folder: one counter made three ways behind the same words (step 1), and today's agents and models as plain Lua functions (step 2).

# tool/lualib/trial

← [lualib](../README.md) | plan: [lua-plan-1225](../../../../thinking/2026-12/25/lua-plan-1225/README.md) | how to try it, in Chinese: [lua-steps-1225](../../../../thinking/2026-12/25/lua-steps-1225/README.md)

Not installed, and no finished interface: every name here is open. Nothing else in proto9 knows this folder.

## Files

| File | What |
|---|---|
| `try` | starts, uses and removes a small tree of its own: `try up`, `run FILE`, `check`, `test`, `down` |
| `check` | step 1: the three counters compared byte for byte |
| `counter-sh/`, `counter-py/`, `counter-lua/` | the counter as a script folder, on `Proc`, on `obj.lua` |
| `obj.lua` | LuaJIT only: a table of words served as a live proc |
| `client.lua` | step 2: `llm(text)`, `agent(path):ask(text)`, `open(path):call(word...)`; Lua 5.1, 5.4, 5.5, LuaJIT |
| `test`, `test.lua` | step 2 against a fake model |
| `json.lua` | JSON for both |
| `examples/` | `two.lua` and the same as `two.sh` |
| `tree/` | the sources `try up` starts: an llm kernel, the agents `bold` and `careful`, all haiku |

## What a caller may rely on (step 1)

At `aos call X counter ...` the three give the same stdout, stderr and exit code, and the same bytes in `X/counter/count` after a stop, a `kill -9` and a start.

- 0: done. 1: could not (nothing changed). 2: not a call here (nothing done). The sentence is on stdout, stderr stays empty.
- `inc` has written the file, whole, by rename, before it answers.
- A word is UTF-8 text. **This one differs and `check` says so:** a word that is not is refused by `aos` itself before a live object sees it (sentence on stderr), a script folder gets it. The exit code is 2 in both.

Not the same, measured at the end of `check`: the path (a script folder is called at its source, a live one at its instance), the top-level `help`, `aos req` and `aos exec`, a stopped object (a script folder always answers, a live one gives 126), and an edit of `count` from outside while it runs (a script folder sees it, a live one overwrites it).

## Lua objects (`obj.lua`)

An object is `function(dir) return {help = "word\tsentence\n...", word = function() ... end} end`. The words and their order come from `help`; what a word returns is printed; `error("text", 0)` is exit 1. Words take no arguments and no stdin yet. One call runs at a time; a caller that sends nothing blocks nobody.

## Agents and models as functions (`client.lua`, step 2)

`local aos = require "client"`; it runs the `aos` command, so it needs `aos` on PATH and nothing else.

- `aos.llm(text [, opts])` -> the answer. The model is `aos.model` or `opts.model` (no default), the llm kernel `$AOS_LLM_KERNEL` or `aos.llm_kernel`; `opts.system` too.
- `aos.agent(path):ask(text [, opts])` -> the answer; `:listen(id)` -> the answer to a message already taken.
- `aos.open(path):call(word, ...)` -> stdout of `aos call path word ...`.
- `opts.ok(answer)` -> true, or false and a reason; it asks again, with the reason, at most `opts.tries` times (3). `opts.timeout` in seconds, else `aos.timeout` (600).
- `aos.max_calls` (50) calls to models and agents in one run; `aos.calls` counts them. `call` is not counted.
- `aos.run(words, input, secs)` -> stdout, stderr, exit code: the one place that runs `aos`; a host may put its own there.

A failure is always an error, never nil: a table with `kind`, `code` (the exit code), `text`, `what`, sometimes `id` or `answer`; `tostring` gives one line, `aos.is_error(e)` tells it from others.

| kind | exit code | what it means |
|---|---|---|
| `bad call` | 2 or none | change the call |
| `taken` | 3 | the agent has the message (`e.id`): never asked again. The model failing behind the agent comes back like this too; `e.text` says which |
| `blocked` | 5 | a limit or a hook refused it |
| `timeout` | 124 | over the time limit |
| `cut` | 125 | half a reply |
| `not running` | 126, 127 | nothing answers there |
| `failed` | any other | the model or program failed, or the reply is unreadable (code 0) |
| `not ok` | none | `ok` accepted none; `e.answer` is the last one |
| `limit` | none | over `max_calls`, nothing sent |

Uncaught, 5.4, 5.5 and LuaJIT print that line and exit 1; 5.1 prints only `(error object is not a string)`, also exit 1.
