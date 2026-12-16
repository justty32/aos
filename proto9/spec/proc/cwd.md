This file covers the "cwd" branch of the proc spec: the optional `cwd` and `cwd set` calls, to see and change a proc's cwd.

# proc: cwd

← [proc](readme.md)

What starts it, "How absolute paths are recognized": see main. Run (exec): see aos-spec/base.

## cwd and cwd set

Optional.

- `cwd`: stdout is its current cwd (an absolute path).
- `cwd set <absolute path>`: change cwd. Anything it runs (exec) afterward uses the new cwd.

## Details

### cwd and cwd set

- `cwd set` accepts only absolute paths, recognized per "How absolute paths are recognized" in main.
- If the given path does not exist or is not a folder, return a non-zero exit code and explain in English on stdout.
- On success, return exit code 0 with empty stdout.
- The initial cwd is set by what starts it; a domain's spec may define it further.
