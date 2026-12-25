This file covers `help`, split from the branch "calling" of the base spec: level help, looking deeper, folders run with `help`, and attached programs; details are in call-detail.md.

# base: calling, help

← [base](readme.md)

Level, action word, "Order of words", "Words that need the caller's side", "Common exit codes", "What is not called with words": see [call.md](call.md). exec metatable: see main ([main-metatable.md](main-metatable.md)). `aos help`: see the branch [cmd/](cmd/readme.md). Below, X is the object being called.

To find what an object can do, write `help` where `req` or `exec` would go. Add words after it to look deeper. These rules define the called side's answer. "aos help" in the branch cmd defines how the shipped command asks both sides and combines their answers.

Two rules are required: "help" and "A folder run with help only prints". The other two use "should" as recommendations. Following them makes a level easier to query, but callers cannot rely on every level doing so.

## help

Every level answers `help`: print what it accepts on stdout and change nothing.

- Exit code 0. One line per word: the word, a TAB, one sentence in English. The first field should show usage: the word, then its arguments. Example: `open [--wait [S]]`.
- Cover this level's action words and the levels directly under it. To look inside a child level, call its `help` or put its word after `help` (see "help followed by words").
- An unknown word returns exit code 2 and does nothing. Explain in English on stdout what this level accepts, or suggest `help`; it may also write to stderr, but the explanation goes on stdout. The called level prints this, whether called by request or run as a program.
- A known word with wrong arguments returns exit code 2 and does nothing too. The explanation says how that word is used (or that it takes no arguments), not that the word is unknown.
- The `aos` command is the caller's side, not a called level. Its own usage errors (unknown subcommand, missing object) go to stderr; its `help` goes to stdout (see "Its own output and exit code" in the branch cmd).
- Every level of an object accepting requests answers `help`. A program run with words also answers when it can.
- A user-chosen name used as a level cannot be `help`.

## help followed by words

A level should answer `<level> help <word>…` by looking deeper from that level, without changes.

- Read words one at a time per "Order of words". For a child level's word, return that level's `help`. Example: `X help a` prints what `X a help` prints.
- If the last word is an action, explain it. Start with its line from the list. More lines in the same form may follow, one per flag or argument (see details). If there is nothing more to explain, print only that line.
- An action's usage may start with more than one fixed word, for example `ctl stop`. `X help ctl stop` explains it, as `X help ctl` does.
- `help` may precede any level without changing the answer: `X help a b ls`, `X a help b ls`, and `X a b help ls` are the same call.
- A word unknown at its position returns exit code 2, as in "help".
- A sole `help` after any action word also explains that action: `X a say help` prints what `X a help say` prints. To pass `help` as an argument instead, put it on stdin or after `--`.

## A folder run with help only prints

A folder run with the single word `help` prints what it accepts and does nothing else. Start nothing, change nothing, and do not wait for stdin. Exit code 0.

- A runnable folder has an exec metatable. Its program receives only `help` as argv.
- A folder taking words prints lines per "help". With words after `help`, answer per "help followed by words".
- A folder called under its own contract (see "What is not called with words") prints its usage in the same line format.
- A tool is the exception. It ignores argv, so do not ask it this way; its description states what it takes (see the branch tooldef in aos-spec/llm). The one word a file tool takes is `tooldef` (see "What is not called with words" in call).
- This rule does not bind executable files. Each file's contract defines `help`.

## help of an attached program

A domain's program attached at `X/<domain>/.exec` (see "Words that need the caller's side") should answer `help` itself, not forward it as a request.

- Print only words handled on the caller's side, one line each, per "help". Example: if `open -a` must run there, print its one line.
- The request `X <domain> help` lists the domain's other words. Ask both to get both lists.
- With words after `help`, explain words handled on the caller's side per "help followed by words". Treat any other word as unknown.
