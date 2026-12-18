This file covers the branch "calling" of the base spec: call format, word order, caller-side words, shared actions and exit codes, and programs called without words; `help` is in call-help.md; details are in call-detail.md.

# base: calling

← [base](readme.md)

Object, domain, exec, metatable: see main ([main.md](main.md), [main-metatable.md](main-metatable.md)). Request, endpoint, reply: see aos-spec/base/req. `aos req`, `aos exec`, `aos call`: see the branch [cmd/](cmd/readme.md). Below, X is the object being called.

These rules bind calls defined by aos specs: every domain's requests and every program a spec says takes words. Programs that are only run keep their own conventions.

## One way to call

Write every call in one form: req or exec, the object, then words.

```
aos req <object> <domain>… <action> [arguments]
aos exec <object> <domain>… <action> [arguments]
```

- Always write the object as a path. Example: `aos req X a ls`, not `aos req a ls`.
- An agent calling itself writes its own endpoint, found in `AOS_AGENT_SELF` (see aos-spec/agent). Its cwd is its working folder, not its endpoint; `.` means only the current folder.
- `req` sends words as a request; the object must accept requests. `exec` runs the object with those words.
- Input comes through stdin. Results and failure explanations go to stdout. The exit code indicates success (see "Common exit codes").
- Neither substitutes for the other. A request that cannot connect fails, without running the object. A run that cannot start fails, without sending a request.
- A request runs on the other side with its env and cwd. A run is carried out by the caller, with the caller's env and cwd.
- Both use the same words with the same meanings. Something reachable both ways, for example a definition and the running thing started from it, uses the same words for the same thing.

This format matches the shipped command. Programs sending requests or running objects themselves use the same object and words.

`aos call <object> <words>` simplifies this format: it inspects the object and, when only one of the two forms can be called, chooses it for the caller; when both can, it chooses neither and reports an error asking for an explicit form (see "aos call" in the branch cmd).

## Order of words

Words go from the outside in, one level at a time. The action follows the last level; arguments and flags follow the action.

- A level is the object, a domain on it, a subdomain of that domain, and so on. Example: in `aos req X a b ls`, the levels are X, `a`, and `b`; the action is `ls`.
- A name within a domain can also be a level if its spec says so. Example: in `aos req X a <name> rm <item>`, `<name>` is a level under `a`.
- An action word is not a level, even with words after it. Example: in `aos req X ctl stop`, `ctl` is the action and `stop` its argument.
- Name a domain with the word after the object; this is the canonical spelling. The path of its aspect folder (`X/<domain>`) is another spelling of the same call: see "Two spellings of one call" in aos-spec/base/ext.
- Arguments and flags follow "What a request is" in aos-spec/base/req for both requests and runs.

## Words that need the caller's side

Some words require work on the caller's side, for example attaching the caller's terminal. Call them with exec: `aos exec X <domain> <action> [arguments]`.

- A domain with such words attaches a program at `X/<domain>/.exec` (the exec metatable of `X/<domain>`).
- `aos exec` routes the call on the caller's side: if X is a folder without its own exec metatable but `X/<domain>` has one, running X with `<domain> …` runs that program with the words after `<domain>`.
- The attached program performs the necessary caller-side work. It forwards words needing no such work unchanged as requests to X, so `aos exec X <domain> <words>` gives the same result as `aos req X <domain> <words>`. `help` is the exception: the program should answer it itself (see "help of an attached program" in [call-help.md](call-help.md)).
- Refuse requests carrying caller-side words: return exit code 2 and explain in English on stdout that they require `aos exec`.
- While X runs, both its attached program and its request entry exist, so `aos call X <domain> …` can call both ways and therefore chooses neither and reports an error (see "aos call" in the branch cmd). Type these words as `aos exec X <domain> …`.

## Shared action words

These words mean the same thing at every level. A level with that feature uses the shared word, not another.

| Word | Meaning |
|---|---|
| no action | After a name representing one value: print it |
| `ls` | List what this level holds, one per line |
| `add` | Take one more in |
| `rm` | Take one out |
| `get` | Print one of them |
| `set` | Replace a value |
| `status` | This level's own state |
| `ctl` | Control this level |
| `ext` | What this level carries; see aos-spec/base/ext |
| `help` | What this level accepts; see "help" in [call-help.md](call-help.md) |

- A level need not have every action. Its spec defines which ones it has and their arguments.
- Different meanings require different words. Example: printing and removing an item in one call is not `get`.

## Common exit codes

| Exit code | Meaning |
|---|---|
| 0 | Done. For a yes-or-no call: yes |
| 1 | Not done. For a yes-or-no call: no |
| 2 | The call is wrong: an unknown word, invalid argument, or refused call. Change it before sending again |
| 3 | Accepted, not finished yet. Do not send again |
| 4 and up | Defined by the domain's spec |
| 125, 126, 127 | Supplied on the caller's side: delivery or startup failed, or the reply was incomplete |

- A domain may narrow the meaning of 1 and define codes from 4 upward. It cannot redefine 0, 2, or 3.
- The called object does not return 125, 126, or 127 itself unless its spec names the case.

## What is not called with words

Some programs follow their own calling contract. They take no `<domain> <action>` words and do not answer `help`. Each program's spec defines its calls and exit codes.

| What | How it is called | Defined in |
|---|---|---|
| A tool | Run with its recorded arguments (usually none); the arguments JSON goes on stdin. A file used as a tool also takes the single word `tooldef` after those arguments and prints its description | aos-spec/llm, the branch tooldef |
| An llm | Run with its recorded arguments; the conversation is JSON on stdin | aos-spec/llm |
| A kernel exec target | Run without words; env gives its instance location | aos-spec/proc/kernel |
| An interface or spec-folder checker | Run with one `<target>` | aos-spec/base/iface |

Two cases still answer the single word `help` by printing only:

- A checker answers per "help" in [call-help.md](call-help.md) without checking anything.
- Any other program in the table above that is a folder run as a program, except a tool, follows "A folder run with help only prints" there.
