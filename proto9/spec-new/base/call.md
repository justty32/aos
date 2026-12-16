This file is the branch "calling" of the base spec: the one form every call is written in, the order of the words, words that need the caller's side, the action words every level shares, the exit codes every call shares, `help`, and what is not called with words; details are in call-detail.md.

# base: calling

← [base](readme.md)

Object, domain, exec, metatable: see main ([main.md](main.md), [main-metatable.md](main-metatable.md)). Request, endpoint, reply: see aos-spec/base/req. `aos req`, `aos exec`, `aos call`: see the branch [cmd/](cmd/readme.md). Below, X is the object being called.

These rules bind what the aos specs define: every domain's requests, and every program a spec says is called with words. A program that is only run keeps its own habits.

## One way to call

Every call is written in one form: req or exec, the object, then the words.

```
aos req <object> <domain>… <action> [arguments]
aos exec <object> <domain>… <action> [arguments]
```

- The object is always written. It is a path. Example: `aos req X a ls`, not `aos req a ls`.
- An agent that calls itself writes its own root, which it finds in `AOS_AGENT_SELF` (see aos-spec/agent). Its cwd is the folder it works in, not its root; `.` is only the ordinary current folder.
- `req` sends the words to the object as a request; the object must accept requests. `exec` runs the object with the words.
- Input goes in through stdin. The result comes out on stdout, and so does the explanation when the call fails. The exit code says whether it worked (see "Common exit codes").
- The two do not stand in for each other. A request that cannot connect fails and does not turn into running. A run that cannot start fails and does not turn into a request.
- A request is carried out by the other side, with its env and cwd. A run is carried out by the caller, with the caller's env and cwd.
- The words are the same in both and mean the same thing. Something that can be reached both ways, for example a definition and the running thing started from it, uses the same words for the same thing.

The form is written here the way the shipped command takes it. A program that sends the request or runs the object itself gives the same object and the same words.

`aos call <object> <words>` is a simplification on top of this form: it looks at the object and picks one of the two lines for the caller (see "aos call" in the branch cmd).

## Order of words

Words go from the outside in, one level at a time. The action comes after the last level. Arguments and flags come after the action.

- A level is the object itself, a domain on it, a subdomain of that domain, and so on. Example: in `aos req X a b ls`, the levels are X, `a`, and `b`; the action is `ls`.
- A name inside a domain can be a level too, when that domain's spec says so. Example: in `aos req X a <name> rm <item>`, `<name>` is a level under `a`.
- An action word is not a level, even when words follow it. Example: in `aos req X ctl stop`, `ctl` is the action and `stop` is its argument.
- A domain is named by a word after the object, not by a path into the object. Where a domain keeps its things (`X/<domain>/`) is layout, not a way to call it.
- Arguments and flags follow "What a request is" in aos-spec/base/req, for a request and for a run alike.

## Words that need the caller's side

Some words can only be done where the caller is, for example putting the caller's terminal on something. They are called with exec: `aos exec X <domain> <action> [arguments]`.

- A domain that has such words attaches a program for them in the object, at `X/<domain>/.exec` (the exec metatable of `X/<domain>`).
- The caller's side does the routing, in `aos exec`: when X is a folder with no exec metatable of its own and `X/<domain>` has one, running X with the words `<domain> …` runs that program with the words after `<domain>`.
- The attached program does on the caller's side what must be done there. Words of its domain that need nothing there it passes on unchanged as a request to X, so `aos exec X <domain> <words>` then gives what `aos req X <domain> <words>` gives.
- A request carrying such words is refused: exit code 2, and stdout says in English to call them with `aos exec`.
- `aos call X <domain> …` looks for the attached program first, before it looks whether X accepts requests. It therefore reaches these words on a running X too, and the domain's other words still end up as requests.

## Shared action words

These words mean the same thing at every level. A level that has the thing uses the word and does not pick another word for it.

| Word | Meaning |
|---|---|
| no action | After a name that stands for one value: print it |
| `ls` | List what this level holds, one per line |
| `add` | Take one more in |
| `rm` | Take one out |
| `get` | Print one of them |
| `set` | Replace a value |
| `status` | This level's own state |
| `ctl` | Control this level |
| `ext` | What this level carries; see aos-spec/base/ext |
| `hook` | The programs run when something happens at this level; see aos-spec/base/hook |
| `help` | What this level accepts; see "help" |

- A level need not have all of them. Which ones it has, and their arguments, are in its own spec.
- A different meaning takes a different word. Example: printing one item and removing it in the same call is not `get`.

## Common exit codes

| Exit code | Meaning |
|---|---|
| 0 | Done. For a call that asks yes or no: yes |
| 1 | Not done. For a call that asks yes or no: no |
| 2 | The call is wrong: a word this level does not know, a wrong argument, or a call it refuses. Change the call before sending it again |
| 3 | Accepted, not finished yet. Do not send it again |
| 4 and up | What the domain's own spec says |
| 125, 126, 127 | Given on the caller's side: the call could not be delivered or started, or its reply was incomplete |

- A domain may give 1 a narrower meaning and may define codes from 4 up. It does not give 0, 2, or 3 another meaning.
- What is called does not return 125, 126, or 127 itself, unless its spec names the case.

## help

Every level answers `help`: it prints on stdout what this level accepts and changes nothing.

- Exit code 0. One line per word: the word, a TAB, one sentence in English.
- The lines cover this level's action words and the levels right under it. To see inside one of those levels, call its `help`.
- A word this level does not know gives exit code 2 and does nothing. stdout says in English what this level accepts, or says to call `help`. The level that was called prints this, whether it took a request or was run as a program.
- The `aos` command is the caller's side, not a called level. Its own usage errors (a subcommand it does not know, a missing object) go to stderr; its `help` goes to stdout like any other (see "Its own output and exit code" in the branch cmd).
- Every level of an object that accepts requests answers `help`. A program that is run with words answers it too when it can.
- A name that someone chooses and that is used as a level cannot be `help`.

## What is not called with words

Some programs are called by a contract of their own. They take no `<domain> <action>` words and do not answer `help`. The spec that defines each one says how it is called and how its exit code is read.

| What | How it is called | Defined in |
|---|---|---|
| A tool | Run with no words; its arguments are JSON on stdin. A file used as a tool takes the one word `tooldef` and prints its description | aos-spec/llm, the branch tooldef |
| A hook | Run with no words; the event is JSON on stdin, and env names the event | aos-spec/base/hook |
| An llm | Run with the arguments recorded for it; the conversation is JSON on stdin | aos-spec/llm |
| The target of a kernel's exec | Run with no words; env tells it where its instance is | aos-spec/proc/kernel |
| A checker, of an interface or of a spec folder | Run with one `<target>` | aos-spec/base/iface |

A checker given the single word `help` answers per "help" and checks nothing.
