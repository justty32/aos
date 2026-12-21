This file covers the branch "stdin way" of the declarations: how a stdin-way require is sent to its use, and the program aos-inst.

# base: declarations, stdin way

← [base](readme.md)

## Stdin way

`"use-way": "stdin"`. Each require is an inst: an argv array, or an inst object with `argv` and optional fields `envs`, `cwd`, `timeout_ms` and `optional`. The runner sends it as one JSON line on stdin to `use`, which is `aos-inst` when absent.

```
{"use-way": "stdin", "requires": [["aos", "req", {"$env": "AOS_OBJ"}, "help"]]}
```

- The runner provides a program that does what "aos-inst" says.
- Only this way lets one require carry its own `envs`, `cwd` and a longer time limit.

## aos-inst

`aos-inst` reads one inst from stdin: an array is an `argv`, an object has the fields above.

- A string in `argv`, `envs` or `cwd` may be an array of strings (joined) or `{"$env": NAME}`, which becomes the value of that variable. `"$path": P` after it appends P as a path (one `/` between); a `$path` starting with `#` is appended as it is; `"$prefix": S` puts S in front.
- It runs `argv` with stdin from `/dev/null` in its own process group, and forwards SIGTERM, SIGINT and SIGHUP to that group.
- It exits with the code of the command. A command it cannot find: 127; one it cannot start: 126; a bad inst: 1, with one line on stderr. A command killed by signal n gives 128+n.
