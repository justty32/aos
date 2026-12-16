This file is `help`, split off from the branch "calling" of the base spec: every level answers `help`, `help` followed by words looks deeper, a folder that is run with `help` only prints, and what an attached program answers; details are in call-detail.md.

# base: calling, help

← [base](readme.md)

Level, action word, "Order of words", "Words that need the caller's side", "Common exit codes", "What is not called with words": see [call.md](call.md). exec metatable: see main ([main-metatable.md](main-metatable.md)). `aos help`: see the branch [cmd/](cmd/readme.md). Below, X is the object being called.

Not sure what can be done with an object: write `help` where `req` or `exec` would go. To look deeper, put the words after it. The rules here say what the called side answers. How the shipped command asks both sides and prints the answers together is "aos help" in the branch cmd.

Two rules here are required: "help", and "A folder run with help only prints". The other two are the recommended way, written with "should": a level that follows them is easier to ask, and a caller cannot count on them from every level.

## help

Every level answers `help`: it prints on stdout what this level accepts and changes nothing.

- Exit code 0. One line per word: the word, a TAB, one sentence in English. The first field should be the usage: the word, then its arguments. Example: `open [--wait [S]]`.
- The lines cover this level's action words and the levels right under it. To see inside one of those levels, call its `help`, or put its word after `help` (see "help followed by words").
- A word this level does not know gives exit code 2 and does nothing. stdout says in English what this level accepts, or says to call `help`. The level that was called prints this, whether it took a request or was run as a program.
- The `aos` command is the caller's side, not a called level. Its own usage errors (a subcommand it does not know, a missing object) go to stderr; its `help` goes to stdout like any other (see "Its own output and exit code" in the branch cmd).
- Every level of an object that accepts requests answers `help`. A program that is run with words answers it too when it can.
- A name that someone chooses and that is used as a level cannot be `help`.

## help followed by words

A level should answer `<level> help <word>…` by looking deeper, starting from that level. It changes nothing.

- The words are read one at a time, per "Order of words". A word that is a level under this one: the answer is that level's `help`. Example: `X help a` prints what `X a help` prints.
- The last word is an action word: the answer explains that action. Its first line is the action's line from the list. More lines of the same form may follow, one for each flag or argument (see details). An action with nothing more to say prints that one line.
- `help` may stand before any of the levels, and the answer is the same: `X help a b ls`, `X a help b ls`, and `X a b help ls` are one call.
- A word that is not known where it stands gives exit code 2, as in "help".
- `help` as the only word after an action word explains that action too, at every action: `X a say help` prints what `X a help say` prints. To give an action the word `help` itself, put it on stdin or after `--`.

## A folder run with help only prints

A folder that is run and gets the single word `help` prints what it takes and does nothing else. It starts nothing, changes nothing, and does not wait for stdin. Exit code 0.

- A folder that is run is a folder with an exec metatable. Its program gets `help` as its only argv.
- A folder that takes words prints its lines per "help". With words after `help`, it answers per "help followed by words".
- A folder that is called by a contract of its own (see "What is not called with words") prints how it is called, in lines of the same form.
- A tool is the exception. It does not look at its argv, so it is not asked this way: what it takes is in its description (see the branch tooldef in aos-spec/llm).
- A file that is run is not bound by this rule. What `help` means to it is up to its own contract.

## help of an attached program

The program a domain attaches at `X/<domain>/.exec` (see "Words that need the caller's side") should answer `help` itself and not pass it on as a request.

- It prints only the words it does on the caller's side, one line each, per "help". Example: a domain whose `open -a` must be done there prints the one line for `open -a`.
- The domain's other words are in the answer to the request `X <domain> help`. Whoever wants both asks both.
- With words after `help`, it explains the words it does on the caller's side, per "help followed by words". Any other word is a word it does not know.
