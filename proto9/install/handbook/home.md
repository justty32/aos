Home: what is installed at `$AOS_HOME`, and the `aos` command you type. The `aos` lines are under `exec` because you run them yourself; the words after `aos` are the headings.

# what

## home

The installed tree: commands, programs, shipped sources, tool packs, the specs, documents. aos never writes into it, and nothing running lives there.
Spec: `iface/base/home/main.md#/What each folder holds`
Spec, the `aos` command: `iface/base/cmd/readme.md`

## AOS_HOME

The env name whose value is the installed tree; every process gets it from the one that ran it.
Spec: `iface/base/main-metatable.md#/AOS_HOME`

## AOS_KERNEL

The env name a kernel gives each proc it starts: that kernel's root, to start another thing or to manage yourself.
Spec: `iface/proc/kernel/main.md#/AOS_KERNEL`

## AOS_AGENT_SELF

The env name of an agent's own root, given to its tools and to you. Use it, not your cwd, to find yourself.
Spec: `iface/agent/main/llm.md#/The agent itself is found by AOS_AGENT_SELF`

## exit codes

The codes every call shares; `aos` itself adds 125, 126 and 127 when a request cannot be sent or answered.
Spec: `iface/base/call.md#/Common exit codes`
Spec: `iface/base/cmd/main.md#/Its own output and exit code`

## code and specs

To write aos code, read the implementation spec; to write a spec, the spec on specs.
Spec: `iface/impl/main.md`
Spec: `iface/spec/main.md`

# exec

## help

- See what X takes, both by request and by running:
  `aos help X`
- See the flags of some words:
  `aos help X agent mail send`
- See the subcommands of `aos` itself:
  `aos help`

Mind: help only says; it starts and changes nothing. `iface/base/cmd/help.md#/aos help starts nothing` When X is not running, its request side comes from its declaration, and the header says so.
Spec: `iface/base/cmd/help.md#/aos help`

## req

- Ask a running thing X, stdin going along:
  `echo 'the input' | aos req X <words...>`

Mind: 127 means X takes no requests, 126 it could not be reached, 125 the reply broke off. `iface/base/cmd/req.md#/When aos req fails`
Spec: `iface/base/cmd/req.md#/aos req`

## exec

- Run a program or a runnable folder X yourself:
  `aos exec X <words...>`

Spec: `iface/base/cmd/main.md#/aos exec`

## call

- Let `aos` look once and then ask or run:
  `aos call X <words...>`

Mind: X's declaration comes first; when it (or, with none, the files) shows both sides, e.g. a running X with an attached program `X/eca/.exec`, it does neither and exits 2; type `aos exec` or `aos req` yourself. `aos which call X <words...>` says beforehand which side it would take.
Spec: `iface/base/cmd/req.md#/aos call`

## cost

- See what X says a request costs, calling nothing:
  `aos cost X req agent say hello`

Mind: it is X's own claim, and X may declare nothing. `iface/base/cmd/cost.md#/aos cost calls nothing` With no `.cost`, the `"cost"` in X's declaration answers.
Spec: `iface/base/cmd/cost.md#/aos cost`

## decl

- See how X declares it can be called, calling nothing:
  `aos decl X agent mail`
- See which interfaces X includes, one a line, calling nothing:
  `aos decl --claims X`
- Check a declaration against X: its help, its metatable files, its includes (the request side needs X running):
  `aos decl --check X`

Mind: it is X's own claim, and X may declare nothing; nothing declared does not mean X takes nothing. `iface/base/cmd/decl.md#/aos decl calls nothing`
Spec: `iface/base/cmd/decl.md#/aos decl`

## which

- See which program would run, running nothing:
  `aos which exec X`
- See every place it looked:
  `aos which -a exec X`

Spec: `iface/base/cmd/which.md#/aos which`

## ls

- See what is in X, through its metatable if it has one:
  `aos ls X`
- Read a file in X:
  `aos read X/state`

Spec: `iface/base/cmd/main.md#/Subcommands`

## cat

- See which commit was installed:
  `cat $AOS_HOME/doc/installed-from`
- Without a shell:
  the tool `read_file` on `$AOS_HOME/doc/installed-from`

Spec: `iface/base/home/main.md#/What each folder holds`

# works

## install

How the installed tree is kept, in the order it happens:

1. Install only into a folder that is new or empty; anything else is refused. `iface/base/home/main.md#/Install`
2. aos programs never write there. `iface/base/home/main.md#/Programs do not write into it`
3. Keys, machine settings and running things stay outside. `iface/base/home/main.md#/No keys or machine settings`
4. Running trees remember full paths into it, so a new version goes to the same path. `iface/base/home/main.md#/Paths pointing in are an interface`
5. To change versions, delete the whole tree and install again. `iface/base/home/main.md#/Install`

## aos req

What `aos req X` does, in the order it happens:

1. It finds where X takes requests, most often `X/.sock`. `iface/base/cmd/req.md#/Find where requests are accepted`
2. It sends the words and stdin, and nothing else of yours goes along. `iface/base/req/main.md#/Only argv and stdin go with a request`
3. The reply comes as frames to stdout and stderr, and the end frame's number is the exit code. `iface/base/cmd/req.md#/Send and receive`
4. It never falls back to running X. `iface/base/cmd/req.md#/No switching to run`
