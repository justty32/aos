This file covers the branch "on unix and on Windows" of the Python part of the implementation spec: where the two systems differ, and what Python code does on each.

# py: on unix and on Windows

← [py](readme.md)

The other specs say what must hold on every system. This branch says how Python code gets there on unix and on Windows. Read it before writing code that opens a sock, starts a program, or checks whether a file can be run.

sock, pointer file, "Cannot connect": see aos-spec/base/req. Executable file: see "What an executable file is" in aos-spec/base. Entry, module: see main. The Windows side is what the prototype `win-proc` in the repo `aos-comp-wsl` does.

## One module holds what differs

Code that differs by system sits in one module of the family: listening and connecting, starting and ending processes, whether a file is executable, links. Only that module asks which system it runs on (`os.name == 'nt'`); the rest calls it.

## Opening and connecting to a sock

| Job | On unix | On Windows |
|---|---|---|
| Listen | A `socket.AF_UNIX` socket bound to the file | A TCP socket bound to `('127.0.0.1', 0)`, with `SO_EXCLUSIVEADDRUSE`; then write the pointer file. Python there has no `AF_UNIX` |
| Connect | `connect` to the file | `socket.create_connection(addr, timeout=1)`, then send the token line |

A caller on unix connects to a pointer file the same way as one on Windows. After connecting, set the timeout back to none: the 1 second limits only the connection.

## Files

- Write text with `newline='\n'`: on Windows the default turns `\n` into `\r\n`, and a line such as the one in `state` must end with `\n` alone.
- Windows refuses to replace or remove a file that someone has open. Try `os.replace` and `os.remove` again for up to 2 seconds on `PermissionError`.
- Windows has no `os.mkfifo`: `.in` and `.out` are not opened there.

## Running programs

| Job | On unix | On Windows |
|---|---|---|
| Is a file executable | `os.access(path, os.X_OK)` | Read the first two bytes for `#!`: `os.access(path, os.X_OK)` is true for every file |
| Run a `#!` file | The system reads `#!` | Read the `#!` line and start the program it names with `subprocess`; the system refuses the file itself (WinError 193) |
| Hand over to a program | `os.execv` | `subprocess.run`, then return its exit code |
| A command in `bin/` | A link to the entry, or the entry itself | `<name>.cmd`, one line that runs the entry with python |

Windows has no `os.fork`, `os.setsid`, or `os.killpg`, and no `fcntl`. It has no SIGTERM for a process to catch either: a proc there is told to stop with the request `ctl stop`.
