This file contains main of the Python part of the implementation spec: entries and modules, imports, errors, processes and files, style, and checking.

# py: main

← [py](readme.md)

Entry, module, and the rules for every language: see aos-spec/impl. Exit code and request: see aos-spec/base/req.

## Entries and modules

### An entry has no suffix, a module has .py

An entry is an executable file named as the command, with no `.py`, starting with `#!/usr/bin/env python3` (`kernel`, `eca-usage`). A module is `<name>.py`: lowercase letters and digits, no `-`, so it can be imported. Modules of one family share a prefix: `kernlib.py`, `kernreg.py`, `kernenv.py`.

### An entry finds its modules by its real path

A command in `$AOS_HOME/bin/` can be a link to the program in `lib/` (see "bin/ holds only commands" in aos-spec/base/home). An entry therefore adds its own real folder to the search path. It does not rely on the cwd or on `PYTHONPATH`.

```python
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
```

### The shape of an entry

```python
def main(argv):
    ...
    return 0          # the exit code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
```

`main` returns the exit code. Nothing below `main` calls `sys.exit`.

### Importing a module does nothing

Importing a module only defines names. It does not read argv, open files, start threads, or print. Any module can then be imported on its own for a check.

### A family can be a package

A family of modules can be a package `lib/<name>/` with an `__init__.py`; the entry stays outside it. Example: `proto9/tool/speccheck` has the entry `speccheck` and the package `lib/aosspeccheck/`.

## Imports

### Runs with python3 as installed

A program runs with the `python3` of the machine: no virtual environment, no `pip install`. A third-party module follows "Standard library first" in aos-spec/impl.

### Say where a name comes from

Write `import kernreg` or `from aoswire import argv_line`. Do not write `from m import *`: the reader cannot tell where a name comes from, and a new name in `m` can replace another without anyone seeing. The exception is a module whose only job is to pass names on under one name, such as `aoslib.py`.

## Errors

### Two ways to report an expected failure

A module uses one of these two, and the docstring says which:

- Return it: `(value, '')` on success, `(None, why)` on failure, where `why` is the English explanation. This fits a check whose caller answers at once. Example: `kernenv.parse`.
- Raise the module's own exception class when the failure has to pass through several callers. Example: `kernreg.Unreadable`.

The entry, or the code that answers a request, turns either one into the explanation and the exit code.

### Catch the class you expect

Catch `OSError`, `json.JSONDecodeError`, or your own class. Do not write a bare `except:`, or an `except Exception:` that carries on: it makes a bug look like an expected failure. A bug goes up to the top and leaves its trace in the log.

### Code that serves requests does not exit

Code that answers requests never calls `sys.exit`, and does not let a library do it. Example: `argparse` exits on a bad argument; the class `AP` in `aosargs.py` raises `UsageError` instead, and the caller turns that into a reply.

## Processes and files

### Run programs with an argv list

Start another program with a list: `subprocess.run([prog, arg])`. Do not build a shell string, and do not pass `shell=True`. Look at the return code every time. Give a `timeout` when the other side may never answer.

### Text is UTF-8 and says so

Open text with `encoding='utf-8'`. Data from a sock or a pipe stays `bytes` until its format says it is text.

### Replace with os.replace

"Replace, do not overwrite in place" in aos-spec/impl is `os.replace(tmp, path)` in Python, with `tmp` in the same folder as `path`.

## Style

### PEP 8 names

Functions and variables are `snake_case`, classes are `CapWords`, constants are `UPPER_CASE`. A name starting with `_` belongs to the module itself.

### A docstring states the contract

A function that other modules call has a docstring: what it takes, what it returns, and what a failure looks like. Example: `-> (dict name -> value, '') or (None, why in English)`.

### Constants have names

A number or string with a meaning gets a name at the top of the module, with the unit or the reason in a comment:

```python
WAIT = 15.0         # seconds to wait for the panel after Enter
```

## Checking

### Compile, then run

Run `python3 -m py_compile <file>` on every file you changed: it catches syntax errors in the paths you did not run. Then follow "Run it before handing it in" in aos-spec/impl.
