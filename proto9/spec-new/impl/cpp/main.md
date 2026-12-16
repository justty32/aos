This file contains main of the C++ part of the implementation spec: project layout, headers and sources, build, errors, ownership, processes, style, and checking.

# cpp: main

← [cpp](readme.md)

Entry, module, and the rules for every language: see aos-spec/impl. Exit code: see aos-spec/base/req. Below, a project is one folder that builds one library or one program.

## Layout

### One project per folder

```
<name>/
├── README.md
├── include/aos/<name>.hpp    what other projects may include; absent when nothing is shared
└── src/
    ├── main.cpp              the entry: joins the parts, does no work itself
    ├── <part>.hpp            what one part declares
    └── <part>.cpp            what it defines
```

A part is the C++ form of a module: one `.hpp` and one `.cpp` of the same name, with one job. The 300-line limit applies to each file.

### Other projects see only include/

A project includes another project's `include/aos/…` headers and links its library. It never includes a file from another project's `src/`.

### One namespace per project

Everything in a project is in `aos::<name>`. A helper used by one `.cpp` only goes in an unnamed namespace in that file.

## Headers and sources

### A header declares, a source defines

A header holds declarations and types, plus what has to be in a header: templates, `inline` and `constexpr` functions. Other function bodies go in the `.cpp`. A header starts with `#pragma once` and has no `using namespace` at file level.

### A header includes what it uses

Each header compiles on its own: it includes every header it needs and none it does not. To keep this true, a `.cpp` includes its own header first. Where a pointer or a reference is enough, declare the type (`class Table;`) instead of including its header.

## Build

### C++20, one Makefile

Code is C++20 (`-std=c++20`). One Makefile at the top builds every project; no other build tool is needed. A third-party library is a single file kept in the repo under `third_party/`, and follows "Standard library first" in aos-spec/impl.

### Warnings are fixed

Build with `-Wall -Wextra`. A warning is fixed, not switched off. When one cannot be fixed, the line that silences it has a comment saying why.

### Build output stays out of the source

Object files and programs go to a `build/` folder that is not committed.

## Errors

### One error type, caught in main

An expected failure is thrown as one type that carries the explanation, for example `Error{code, message}`. `main` catches it, prints the explanation, and returns the exit code. `main` also catches `std::exception` and `...`, so nothing leaves the program as an abort.

- Do not call `exit()` below `main`: destructors do not run.
- Do not throw from a destructor, across a C interface, or out of a signal handler.

### Check every system call

Check the result of every call into the system (`open`, `read`, `write`, `fork`, `rename`). The explanation names the call, the path, and `strerror(errno)`. Repeat a call that failed with `EINTR`. A `read` or `write` that moved fewer bytes than asked is continued, not treated as done.

## Ownership

### Values first

Hold things by value: as locals, as members, in `std::vector` and `std::string`. Return by value. The code has no `new` and no `delete`.

### The type says who owns

| Type | What it says |
|---|---|
| `T`, `std::unique_ptr<T>` | Owns it; it goes away with the owner |
| `T&`, `const T&`, `T*`, `std::string_view`, `std::span<T>` | Borrows it; must not outlive the owner |
| `std::shared_ptr<T>` | Several owners with unrelated lifetimes; a comment says why |

Do not keep a `std::string_view` or a `std::span` after the call that received it returns.

### A resource is released by a destructor

A file descriptor, a lock, a child process, a temporary file: each is held by a small class that releases it in its destructor and that can be moved but not copied. No path through the code has to remember to call `close`.

## Processes

### Between fork and exec

After `fork` and before `execve`, call only async-signal-safe functions: no memory allocation, no `setenv`, no string building. Prepare argv, envp, and paths before `fork`.

## Style

### Plain code

Easy to read comes before clever, and clever before fast. Use plain functions, plain structs, `if` and `for`; a function does one thing. Leave out template tricks, macros that hide control flow, and inheritance more than one level deep. Every `if` has `{}`.

### C++ names

Types are `CapWords`. Functions, variables, and file names are `snake_case`. A member variable ends with `_`. A macro, when one cannot be avoided, is `AOS_UPPER_CASE`.

### Say it in the type

- `const` on whatever does not change.
- `explicit` on a constructor that takes one argument.
- `override` on every function that overrides.
- `enum class`, not plain `enum`; `nullptr`, not `0`.

## Checking

### Build clean, then run

Build with no warnings. After a change to memory or process code, also build with `-fsanitize=address,undefined` and run the same calls. Then follow "Run it before handing it in" in aos-spec/impl.
