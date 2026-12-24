This file holds the details of the branch "Programs to run later" of the request spec; each section title is the title of that rule in later.md.

# req: programs to run later (details)

← [req](readme.md)

## Words with $

- Whose env is used: the env of R's own process. Variables R adds for the program just for this run do not count, for example a variable telling it which event this is, or a key handed to it.
- A value put in is not replaced again. A value containing blanks is still one word after replacement.
- Do not keep keys in environment variables starting with `AOS_`: a replaced word appears in argv.
- To pass a per-machine location whose name does not start with `AOS_` (for example the home directory): give R another environment variable starting with `AOS_` when starting it, and write that name in the registered word.
- To hand the program a literal `$name` or `$name/…` as an argument, for any name, write `$$name` or `$$name/…` (in a shell, in single quotes).
- Listing registered programs prints the unreplaced form, written the way the caller writes in "The first line" (a word that contains a blank, is empty, or starts with `"` is written as a JSON string). What is printed, pasted back into a file, reads as the same words.
- Where registering checks target first, replace with the env at the moment of registering and then check. What is stored is still the unreplaced form.

## Registered by a request

- How absolute paths start on each system: see "The file system and objects" in the details of aos-spec/base.
- When typing a replaced word in a shell, put it in single quotes, for example `'$AOS_HOME/bin/aos'`. Without them the shell replaces it first, and what gets registered is the replaced path.
- The spec of that place may require `--` always, even without argv.

## Written in a file

How one line of text is read: words are separated by blanks; a piece starting with `"` is read as a JSON string; only double quotes are recognized. "The first line" says `$` is an ordinary character; that is about splitting. Replacement comes after splitting.

## Cannot be called, and ran and failed

"Cannot be called" is one of these:

- There is no word at all.
- The line written in a file cannot be split into words, for example an unclosed quote.
- It has a word of the not-replaced kind in "Words with $".
- A replaced word whose name is not in R's env, or whose value is empty.
- target is not an absolute path after replacement.
- target is absent, including a broken link.
- target is a file but cannot be run: it is not an executable file (see "What an executable file is" in aos-spec/base), the system says it is not a program, or the program named by `#!` is absent.
- target is a folder, but no exec metatable is found per "File names and lookup" in aos-spec/base.

R's English explanation: when a name to replace is missing, it gives the name and how to supply it.

When what ran is a program that sends requests, and the other side does not accept requests, cannot be connected to, or did not finish its reply, these are 127, 126, and 125 from `aos req` (see "When aos req fails" in aos-spec/base). That is the program having run and failed.
