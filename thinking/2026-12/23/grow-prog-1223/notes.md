This file holds the detail behind the grow-prog-1223 answer: which aos parts the compiled form uses, where it is new or unsure, how an edit reaches a running program, and what was rejected.

# grow-prog-1223: notes

← [README](README.md)｜[pick.md](pick.md): any_agent() and the two waits

Subject: [try-2225.txt](try-2225.txt) (sha256 `db9ca426…`, the user's file as of 22:25). Nothing was run. Spec pages are under `proto9/spec/`.

## What exists, what is new, what is unsure

| Need of try.txt | aos part | State |
|---|---|---|
| The program as a thing to start | Agent source folder, `kernel exec <S>` (`agent/source.md`) | Exists |
| `run()` | The agent's own loop | Exists |
| Not an agent: refuse | `agent-src` refuses when not started by kernel exec ("Unknown calls to the source") | Exists; its text is fixed, so line 10's string has no place |
| namespace, resources | `X/ns/list.json`: `fs`, `mem`, `cpu`, `net` (`proc/ns`), fixed at start | Exists; absent when the proc is not shut in |
| System text, tools | `S/agent/system`, `S/agent/tools/` | Exists |
| A function | "A tool is a function" (`agent/main/llm.md`); a folder with `.exec` and `tooldef.json` | Exists |
| `ask_user` | `attention ask --kind decide`, shipped tool `user_ask` | Exists; never returns the answer in the call |
| `any_agent()` | See [pick.md](pick.md) | The reads exist; the picker is new |
| Checks before `run()` | `started` notify hook that calls `ctl stop` | Exists; only notifies, and runs after the agent already accepts messages |
| Cost and effect per function | `cost.json` self-claim; `touches`, `risks` (`claim/`) | Spec exists; no program reads `touches` or `risks` yet |
| History | Events `llm` and `tool` carry `sec` and `usage`; the spec says to write your own ledger from a hook | Exists; where under `X` a hook may write is not said |
| Edit while running | `X src diff`, `X src merge`, three-way rule (`proc/updatable`) | Exists |
| `ways.planning`, `annotate` | None | New: text the compiler writes |
| `hook.after_system_prompt` | No such event. `before_llm` can block but change nothing | New reading: placement, not an event |
| Hook on a special word | No such event. A notify hook on `done` can read `"answer"`, one on `received` can read `"text"` | New: a ten-line hook, and it fires after the round |
| Hook on a plan step | None | New: needs the step kept by a program (a tool the model calls, which also emits an event) |
| `self_tools` | Words `agent tools add`, `rm` exist; no shipped tool wraps them | New if wanted |
| Based on another source | The source layout has no "based on" | Unsure: the compiler copies the base's files |
| Attention as a cost | `ask` prints `cost {chars, lines, terms, figures, options}` | Measured, but no cost type name, so a claim cannot point at it |

## Why a folder, not a generated program

The main alternative is the first kind in the user's direction notes: ordinary code in which some calls are agent calls. It fits a file with steps in sequence. This file has none: one loop, and things hung on it. A folder gives each hung thing its own item that `src merge` can take into the running agent, and a place for a claim beside each function. A generated program would have to be restarted for any edit. When a later try.txt has sequence around agent calls, those lines become one program; the rest stays a folder.

## Where this differs from the window's views

- Estimates and measurements: keep both, side by side. The claim spec says a prediction is never booked as a measurement. The gap between them shows where the author's picture is wrong.
- Cost of an endless `run()`: three timings, not one per round: at start, held while up (an eca slot, memory), and per event (a model call, a tool call, one ask, a compact). The system text is paid per model call, and a round with tools has several.
- "Lines of main that already ran cannot be rewound": in the compiled form main has no lines that ran; they are settings. Every edit is either taken at the next call or needs a restart that keeps the conversation. What cannot be rewound is the conversation (the model read the old plan), files already written, and questions already put to the user.
- The dictionary: agreed that the resolved reading is saved (`kept/words.json`). Added: a guess stays in that file and does not enter the shared word list until the user confirms it, or one wrong guess spreads to every later program.

## Edit while running: the steps

1. The compiler recompiles only the changed pieces into a folder beside `src/`.
2. It shows what differs, with the `edit` class of each piece from `map.json`.
3. On the user's word it moves the files into `src/` and calls `X src merge`.

Why step 1 writes beside: a tool's program is reached by path, so a change in `src/` is live at the next call without a merge. Unsure: whether a changed `tooldef.json` is also live or is an item.

The model is not told that its plan changed; it sees the new system text at the next model call. Telling it costs one line of `agent say`; left out.

A merge reports `conflict` when the same item was also changed on the running agent. The record shown to the user must print these lines, or an edit silently does nothing.

## The other two places to hang the function

- On a plan step: the model must report steps through a tool (say `plan_step`), which keeps the step in a file and emits an event; the function is a notify hook on that event. No model calls it then, so the job for `any_agent()` (what is being named, the context) must come from the hook's own event.
- On a special word: a notify hook on `done` that looks for the word in `"answer"`. It runs after the round is answered, so its result reaches the model in a later round.

## Rejected

- A `preflight` hook made from the comment on line 20. Comments produce nothing; when the check is written as code it becomes a `started` hook.
- A blocking `ask_user`. A tool is killed after 300 seconds.
- A program-kept plan as the default. More parts, and the user said either is fine.
- Writing running changes back into try.txt. The file is the only place to edit.

- `any_agent()` as "the calling agent itself": the user ruled it out. Also not taken: falling back to the caller, or to a poor agent, when nobody passes.

## What writing compiler.txt changed

The rule "a comment is not sent to the model" removed two lines I had put in `system.md` (a context line from line 1, and "call the tool for names") and the `preflight` hook above.
