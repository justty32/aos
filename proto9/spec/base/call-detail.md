This file contains details of the branch "calling" of the base spec: edge cases in call.md and call-help.md, keyed by rule heading.

# base: details of calling

← [base](readme.md)

## One way to call

Determine request support by inspecting entries (a sock, or `.in` and `.out`; see "Two ways to send a request" in aos-spec/base/req), not by trying a request. A sock left by a killed process still counts, though connecting fails.

## Words that need the caller's side

- Inspect only the first word after X. `aos exec X a b …` can reach `X/a/.exec`, never `X/a/b/.exec`.
- Reach deeper subdomains needing caller-side work through their parent domain's attached program.
- Programs fixed by a spec at deeper paths are not routed this way; run them by path. Example: aos-spec/agent/mail's delivery program, `R/agent/mail/.exec`.
- If X has its own exec metatable, run X with all words and let its program handle them. When the first word names an aspect X carries, its program must handle it the same as running `X/<domain>` with the words after it (see "What X promises" in aos-spec/base/ext).
- Run the attached program as `X/<domain>`'s exec metatable. Its `AOS_OBJ` is `X/<domain>`, where the metatable was found (see "Who runs the metatable program" in main), not X.
- Each domain's spec defines which words need caller-side work and what its attached program does.

## What is not called with words

A checker's `help`:

- Recognize it only as a single argument without `/`. To check a target named help, include `/`, for example `./help`.
- List the checker's `<target>` and supported flags.

## help

Example: a level with actions `ls` and `add <name>` and child domain `a` prints three lines.

```
ls	list what is here
add <name>	take one in
a	the domain a
```

- Usage is what follows the level when calling: word, arguments, and flags. A word alone counts. Include no TABs.
- Parenthesized usage is a remark, not text to type. Example: `(no words)` for a call without words.
- Each sentence is one line without TABs.
- Line order is up to the level. List a word with child words once; its own `help` lists the children.
- List user-named child levels once, with a placeholder for usage, for example `<name>`.
- Levels answer `help`: object, domains, subdomains, and names defined as levels by a domain's spec. Actions are not levels even with following words (`ctl`, `status`); they list nothing themselves unless their spec says otherwise, as `ext` does in aos-spec/base/ext. `help` before or immediately after an action explains it (see "help followed by words").

## help followed by words

Example: for level `X a` above, `X a help add`, `X help a add`, and `X a add help` all print:

```
add <name>	take one in
<name>	the name it gets here
stdin	what is taken in
example	echo text | aos req X a add n1
```

- Start with the action's list line, unchanged. Subsequent lines use the same "usage TAB sentence" form without indentation. The first field is a flag, argument, or topic name, such as `stdin` or `example`.
- Suggested order afterward: flags and arguments, one per line; stdin; stdout's last line; action-specific exit codes (4 upward); one example; spec location. Suggested length: at most twenty lines.
- After an action, only a sole `help` means this query. The action's spec defines `help` followed by more words.

## A folder run with help only prints

- Recognize `help` only as the single argument. A wordless folder's own contract defines other argv.
- The caller may supply empty stdin and stop waiting.
- Do not start a running thing (a kernel exec target) this way: given `help`, print startup usage and end.

## help of an attached program

Example: domain `a` has caller-side `open -a`. `aos exec X a help` prints one line; `aos req X a help` lists level `a`, including `open`.

```
open -a	open it and put this terminal on it
```

- Include what makes the word caller-side: `open -a`, not `open`.
- A program fixed at a deeper path (see "Words that need the caller's side") answers `help` the same way, listing words it handles itself.
