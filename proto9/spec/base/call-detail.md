This file contains the details of the branch "calling" of the base spec: edge cases of some rules of call.md and call-help.md; each section's heading is that rule's heading.

# base: details of calling

← [base](readme.md)

## One way to call

Whether an object accepts requests is told by what is there (a sock, or `.in` and `.out`; see "Two ways to send a request" in aos-spec/base/req), not by trying it. A sock left behind by a process that was killed still counts: a request to it cannot connect, and fails.

## Words that need the caller's side

- Only the first word after X is looked at. `aos exec X a b …` can reach `X/a/.exec`, never `X/a/b/.exec`.
- A subdomain further in that has such words is reached through the program attached by the domain above it.
- A program a spec fixes at a place further in is not reached by this routing: it is run by its own path. Example: the delivery program of aos-spec/agent/mail, `R/agent/mail/.exec`.
- When X has an exec metatable of its own, X is run with all the words, and its own program sees to them.
- The attached program is run as the exec metatable of `X/<domain>`: its `AOS_OBJ` is `X/<domain>`, the folder whose metatable was found (see "Who runs the metatable program" in main), not X.
- A domain's spec says which of its words need the caller's side and what its attached program does for them.

## What is not called with words

A checker's `help`:

- It is `help` only when it is the single argument and has no `/` in it. To check a target named help, write the target with a `/`, for example `./help`.
- The lines say what the checker takes: its `<target>`, and each flag it has.

## help

Example: a level with the action words `ls` and `add <name>` and one domain `a` under it prints three lines.

```
ls	list what is here
add <name>	take one in
a	the domain a
```

- The usage is what is typed after the level to make the call: the word, then its arguments and flags. A word alone is a usage. It has no TAB in it.
- A usage in parentheses is a remark, not words to type. Example: `(no words)` for something that takes none.
- The sentence is one line with no TAB in it.
- The order of the lines is up to the level. A word with words of its own under it is listed once; its own `help` lists those.
- A level under this one whose name someone chooses is listed once, with a placeholder as its usage, for example `<event>`.
- Levels answer `help`: the object, its domains and subdomains, and the names a domain's spec declares as levels. An action word is not a level, even when words follow it (`ctl`, `status`): it lists nothing of its own, unless its own spec says it does, as `ext` does in aos-spec/base/ext. `help` before it or right after it explains that one action (see "help followed by words").

## help followed by words

Example: the level of the example above is `X a`. `X a help add`, `X help a add`, and `X a add help` all print this.

```
add <name>	take one in
<name>	the name it gets here
stdin	what is taken in
example	echo text | aos req X a add n1
```

- The first line is the action's line from the list, unchanged. Every line after it has the same form, "usage TAB sentence", with no indentation. Its first field is a flag, an argument, or a name for what the line is about, such as `stdin` or `example`.
- Suggested order of the lines after it: one line per flag and argument, what stdin takes, what the last line of stdout is, the action's own exit codes (4 and up), one example, where its spec is. Suggested size: twenty lines or fewer.
- After an action, `help` is this call only when it is the only word there. What an action does with `help` followed by more words is up to its own spec.

## A folder run with help only prints

- It is `help` only when it is the single argument. What a folder that takes no words does with any other argv is up to its own contract.
- Whoever asks may give it an empty stdin and stop waiting for it.
- A folder that is started as a running thing (the target of a kernel's exec) is not started by this: given `help`, it prints how it is started and ends.

## help of an attached program

Example: a domain `a` whose `open -a` needs the caller's side. `aos exec X a help` prints one line; `aos req X a help` prints the lines of the level `a`, `open` among them.

```
open -a	open it and put this terminal on it
```

- A line carries what makes the word need the caller's side: `open -a`, not `open`.
- A program a spec fixes at a place further in (see "Words that need the caller's side") answers `help` the same way: it prints the words it does itself.
