This file is the "door" branch of the llm kernel spec: the second, small entrance for agents shut in by a namespace list, its words, its life, and what a call through it may bring.

# kernel: door

← [kernel](readme.md)

`llm call`, `models`, `presets`, `status`, flags, exit codes: see main. Ledger: see the branch [tokens.md](tokens.md). Namespace lists: see aos-spec/proc/ns. Below, L is the endpoint of the llm kernel.

## What the door is for

A sock of L gives all of L's `llm` words, some of which run programs outside a box or act on every caller (see "The kernel is a path like any other" in aos-spec/proc/ns/kernel). The door is the folder `L/llm/door/` with its own `.sock`. It gives an agent shut in by a namespace list calls to L's models, and nothing that changes L.

## Words

```
aos req L/llm/door <word> ...
```

As on `L/llm`, no leading `llm` is needed. One leading `llm` is taken off first, so `llm call` is `call`; `llm llm call` is refused, and `llm` alone is as no word. The words are `call`, `models` (also `-j`), `presets`, `status`, and `help` (`help`, `help call`, `call help`). They answer as `L llm <word>` does.

Anything else is refused, no word at all too: exit code 2, one line, nothing done.

```
llm kernel <L>: its door <L>/llm/door takes only call, models, presets, status and help, not "hook": nothing was done
```

- L writes one line to its log for a refused word, at most one a minute; how many were left out is on the next. The line holds only the caller's box or pid and the word, no content.
- `models` with anything but nothing or `-j`, and `presets` or `status` with arguments: exit code 2, one line.

## Life

- L makes the folder when it starts. A link or a file in its place is replaced by a folder. L then opens `L/llm/door/.sock`, replacing one that a kill left. This holds for an L of its own and for an object that carries llm, also at `ext add llm`.
- A door that cannot be opened: one line in L's log, and L runs without it.
- The `.sock` of the door goes when `L/llm/.sock` goes (stop, `ext rm llm`). While L stops, calls get `stopping` with exit code 1, as on the other sock.
- The folder stays when L stops. So a list gives the folder, not the sock: the new sock after a restart is seen in the same folder.

## What a namespace list gives

- `L/llm/door` in `ro` is enough: connecting needs no write access.
- In `rw`, the boxed proc can put its own sock there and take others' calls.
- L must have started once before the list names the door: a path in `ro` must exist.

The list names the door itself: `"ro": ["L/llm/door"]`. A symlink to it, anywhere the boxed proc sees (also in its own folder), then works in the llm line.

The list may name a symlink to the door instead. ns follows it, but only a link that lies where the proc cannot write, such as beside the list file. ns refuses a listed link in the proc's own instance or cwd: the proc could turn it elsewhere (see "The kernel is a path like any other" in the details of aos-spec/proc/ns/kernel).

The llm line, with the door or a symlink to it as the endpoint:

```
$AOS_HOME/bin/aos req <door or symlink> call --model M
```

`AOS_LLM_KERNEL` may be the door itself: the line `aos req $AOS_LLM_KERNEL llm call` (see "llm call asks the model once" in [main-detail.md](main-detail.md)) works there too.

## What a call may bring

The door takes only what is listed here. L reads stdin, checks it, and writes it anew from what passed; the model behind gets only that. So a key given twice cannot be read one way by L and another way behind. Every other key is left out and not passed on.

| Where | Keys | Value |
|---|---|---|
| top | `system`, `history`, `tools`, `round`, `agent` | string or null; list of messages; list of tooldefs; list of round items; a name (see "llm call --from" in [main-detail.md](main-detail.md)) |
| message | `role` | `user`, `assistant`, or `tool`; anything else, or missing, is refused |
| message, round item | `text` | string or null |
| message | `id`, `name` | string, number, or null: text to the model |
| message, round item | `from` | string or null |
| message | `ok` | true or false |
| message | `ids` | list of message ids |
| message | `calls` | list of `{id, name, args}`; an item that is no object is left out, as L does itself |
| round item | `id` | message id |
| tooldef | `name`, `description`, `inputSchema` | string; string or null; object or null, where a `$ref`, `$dynamicRef`, or `$recursiveRef` points only into itself (starts with `#`) |

- A message id is 1 to 64 of `A-Z a-z 0-9 _ - .` and does not start with `.`: an llm behind may use it as a file name.
- The implementation limits the length of a `name`, a `from`, and a message's `id` given as a string.
- A wrong value: exit code 2, one line that names the place and the key and says that nothing was sent.
- No pictures. A non-empty `media` (in a history message, a round item, or at the top): exit code 2, nothing sent. L looks at no file, so the refusal says nothing about whether it exists.
- Flags: `--temperature`, `--top-p`, `--top-k`, `--max-tokens` take numbers. `--effort` is 1 to 32 of `A-Z a-z 0-9 _ -` and does not start with `-`. Any other flag is refused, as on the other sock.
- A preset or model is only a name in L's list. What is behind the name comes from that list alone.
- `models`, `presets`, and `status` hold nothing of other callers. `queue`, `tokens`, and `readings` do, and are not on the door.

## The caller's name

- A caller in a box is named by the box: the instance of the proc shut in, whatever `--from` or `"agent"` says. So it cannot use up another caller's limit, or appear as another caller in the ledger or the queue.
- It is `?` when the caller is in a box and nobody can say whose.
- A caller in no box is named by its own word, as on the other sock.

## What the door does not stop

- Every model and preset in L's list is open to the door. A model behind that acts by itself (a CLI with tools, eca-llm) does what the text says, with L's rights, outside the box. Do not keep such a one in the list of an L whose door is given to a proc not trusted with that.
- A boxed caller can still send many or large calls: they take places in the queue and room in the total L holds. To limit it, add a `who` limit (see "llm limit" in [impl/main.md](impl/main.md)).
- The caller sees the words of a failed model and L's path, as on the other sock.
- Images a model returns are paths outside the box: the caller cannot read them.
