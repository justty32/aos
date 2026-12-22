This file contains main of the Python implementation spec: entries and modules, imports, errors, processes and files, style, and checking.

# py: main

← [py](readme.md)

Entry, module, and rules for every language: see aos-spec/impl. Exit code and request: see aos-spec/base/req.

## Entries and modules

### An entry has no suffix, a module has .py

An entry is an executable named after its command, without `.py` (the command's leading `aos-` may be left off: `kernel` for `aos-kernel`), starting with `#!/usr/bin/env python3` (`kernel`, `eca-usage`). Modules are `<name>.py`, using lowercase letters and digits without `-` so they can be imported. Related modules share a prefix: `kernlib.py`, `kernreg.py`, `kernenv.py`.

### An entry finds its modules by its real path

A command in `$AOS_HOME/bin/` may link to a program in `lib/` (see "bin/ holds only commands" in aos-spec/base/home). Each entry therefore adds its real folder to the search path instead of relying on cwd or `PYTHONPATH`.

```python
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
```

When the modules are spread over several folders of `lib/`, the entry walks up from its real folder to the folder that holds `base/aos_path.py`, puts that `base/` on the search path, and imports `aos_path`: the one module that knows where each folder is, which puts the others on the path.

### The shape of an entry

```python
def main(argv):
    ...
    return 0          # the exit code


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
```

`main` returns the exit code. Code below `main` never calls `sys.exit`.

### Importing a module does nothing

Importing only defines names; it does not read argv, open files, start threads, or print. This allows modules to be imported independently for checks.

### A family can be a package

Related modules may form a package `lib/<name>/` with `__init__.py`; the entry stays outside. Example: `proto9/tool/speccheck` has entry `speccheck` and package `lib/aosspeccheck/`.

## Imports

### Runs with python3 as installed

Use the machine's `python3`, without virtual environments or `pip install`. Third-party modules follow "Standard library first" in aos-spec/impl.

### Say where a name comes from

Use `import kernreg` or `from aos_wire import argv_line`, not `from m import *`: wildcard imports hide name origins and can silently replace names when `m` changes. The exception is a module whose sole job is re-exporting names under one name, such as `aos_lib.py`.

## Errors

### Two ways to report an expected failure

Each module uses one approach, stated in its docstring:

- Return `(value, '')` on success or `(None, why)` on failure, with an English explanation in `why`. This suits checks answered immediately by the caller. Example: `kernenv.parse`.
- Raise a module-specific exception when failures must pass through several callers. Example: `kernreg.Unreadable`.

The entry or request handler converts either form into an explanation and exit code.

### Catch the class you expect

Catch `OSError`, `json.JSONDecodeError`, or your own class. Do not use bare `except:` or continue after `except Exception:`: this disguises bugs as expected failures. Let bugs reach the top and leave a trace in the log.

### Code that serves requests does not exit

Request handlers never call `sys.exit` or allow libraries to do so. Example: `argparse` exits on invalid arguments; class `AP` in `aos_args.py` raises `UsageError` instead, which the caller converts into a reply.

## Processes and files

### Run programs with an argv list

Start programs with lists: `subprocess.run([prog, arg])`. Do not build shell strings or use `shell=True`. Always check the return code. Set a `timeout` if the other side might never answer.

### Text is UTF-8 and says so

Open text with `encoding='utf-8'`. Keep sock and pipe data as `bytes` until its format identifies it as text.

### Replace with os.replace

Implement "Replace, do not overwrite in place" in aos-spec/impl with `os.replace(tmp, path)`, keeping `tmp` in the same folder as `path`.

## Style

### PEP 8 names

Use `snake_case` for functions and variables, `CapWords` for classes, and `UPPER_CASE` for constants. A leading `_` marks a module-private name.

### A docstring states the contract

Functions called by other modules have docstrings describing inputs, return values, and failures. Example: `-> (dict name -> value, '') or (None, why in English)`.

### Constants have names

Name meaningful numbers and strings at the module's top, with a comment giving the unit or reason:

```python
WAIT = 15.0         # seconds to wait for the panel after Enter
```

## Checking

### Compile, then run

Run `python3 -m py_compile <file>` for every changed file to catch syntax errors in unexecuted paths. Then follow "Run it before handing it in" in aos-spec/impl.
