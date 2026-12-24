Home: what is installed at `$AOS_HOME`, and the `aos` command you type. The `aos` lines are under `exec` because you run them yourself; the words after `aos` are the headings.

# what

## home

The installed tree: commands, programs, shipped sources, tool packs, the specs, documents. aos never writes into it, and nothing running lives there.
Spec: `spec/base/home/main.md#/What each folder holds`
Spec, the `aos` command: `spec/base/cmd/readme.md`

## AOS_HOME

The env name whose value is the installed tree; every process gets it from the one that ran it.
Spec: `spec/base/main-metatable.md#/AOS_HOME`

## AOS_KERNEL

The env name a kernel gives each proc it starts: that kernel's root, to start another thing or to manage yourself.
Spec: `spec/proc/kernel/main.md#/AOS_KERNEL`

## AOS_AGENT_SELF

The env name of an agent's own root, given to its tools and to you. Use it, not your cwd, to find yourself.
Spec: `spec/agent/main/llm.md#/The agent itself is found by AOS_AGENT_SELF`

## exit codes

The codes every call shares; `aos` itself adds 125, 126 and 127 when a request cannot be sent or answered.
Spec: `spec/base/call.md#/Common exit codes`
Spec: `spec/base/cmd/main.md#/Its own output and exit code`

## code and specs

To write aos code, read the implementation spec; to write a spec, the spec on specs.
Spec: `spec/impl/main.md`
Spec: `spec/spec/main.md`

# exec

## help

- See what X takes, both by request and by running:
  `aos help X`
- See the flags of some words:
  `aos help X agent mail send`
- See the subcommands of `aos` itself:
  `aos help`

Mind: help only says; it starts and changes nothing. `spec/base/cmd/help.md#/aos help starts nothing`
Spec: `spec/base/cmd/help.md#/aos help`

## req

- Ask a running thing X, stdin going along:
  `echo 'the input' | aos req X <words...>`

Mind: 127 means X takes no requests, 126 it could not be reached, 125 the reply broke off. `spec/base/cmd/req.md#/When aos req fails`
Spec: `spec/base/cmd/req.md#/aos req`

## exec

- Run a program or a runnable folder X yourself:
  `aos exec X <words...>`

Spec: `spec/base/cmd/main.md#/aos exec`

## call

- Let `aos` look once and then ask or run:
  `aos call X <words...>`

Mind: it looks at the files only. An attached program (`X/eca/.exec`) is run, also when X takes requests; an X that runs itself and takes requests gets neither, exit 2: type `aos exec` or `aos req`. `aos which call X <words...>` says beforehand which side it would take.
Spec: `spec/base/cmd/req.md#/aos call`

## which

- See which program would run, running nothing:
  `aos which exec X`
- See every place it looked:
  `aos which -a exec X`

Spec: `spec/base/cmd/which.md#/aos which`

## ls

- See what is in X, through its metatable if it has one:
  `aos ls X`
- Read a file in X:
  `aos read X/state`

Spec: `spec/base/cmd/main.md#/Subcommands`

## cat

- See which commit was installed:
  `cat $AOS_HOME/doc/installed-from`
- Without a shell:
  the tool `read_file` on `$AOS_HOME/doc/installed-from`

Spec: `spec/base/home/main.md#/What each folder holds`

# works

## install

How the installed tree is kept, in the order it happens:

1. Install only into a folder that is new or empty; anything else is refused. `spec/base/home/main.md#/Install`
2. aos programs never write there. `spec/base/home/main.md#/Programs do not write into it`
3. Keys, machine settings and running things stay outside. `spec/base/home/main.md#/No keys or machine settings`
4. Running trees remember full paths into it, so a new version goes to the same path. `spec/base/home/main.md#/Paths pointing in are an interface`
5. To change versions, delete the whole tree and install again. `spec/base/home/main.md#/Install`

## aos req

What `aos req X` does, in the order it happens:

1. It finds where X takes requests, most often `X/.sock`. `spec/base/cmd/req.md#/Find where requests are accepted`
2. It sends the words and stdin, and nothing else of yours goes along. `spec/base/req/main.md#/Only argv and stdin go with a request`
3. The reply comes as frames to stdout and stderr, and the end frame's number is the exit code. On a terminal, control bytes from a shut-in X show as `?`. `spec/base/cmd/req.md#/Send and receive`
4. It never falls back to running X. `spec/base/cmd/req.md#/No switching to run`
