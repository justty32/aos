This file contains main of the C++ implementation spec: projects, headers and sources, builds, errors, ownership, processes, style, and checks.

# cpp: main

← [cpp](readme.md)

Entry, module, and rules for every language: see aos-spec/impl. Exit code: see aos-spec/base/req. Below, a project is a folder building one library or program.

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

A part is a module in C++: one `.hpp` and one `.cpp` sharing a name and job. Each file has the 300-line limit.

### Other projects see only include/

Include another project's public `include/aos/…` headers and link its library, never files from its `src/`.

### One namespace per project

Put project code in `aos::<name>`. Put helpers private to one `.cpp` in that file's unnamed namespace.

## Headers and sources

### A header declares, a source defines

Headers contain declarations, types, and definitions that require headers: templates, `inline` and `constexpr` functions. Put other function bodies in `.cpp`. Start headers with `#pragma once`; use no file-level `using namespace`.

### A header includes what it uses

Each header compiles independently, including all and only required headers. Include a `.cpp`'s own header first to check this. Where pointers or references suffice, forward-declare types (`class Table;`) instead of including their headers.

## Build

### C++20, one Makefile

Use C++20 (`-std=c++20`). One top-level Makefile builds every project without other build tools. Keep third-party libraries as single files under `third_party/`, following "Standard library first" in aos-spec/impl.

### Warnings are fixed

Build with `-Wall -Wextra`. Fix warnings instead of disabling them. If one cannot be fixed, explain why in a comment on the line suppressing it.

### Build output stays out of the source

Put object files and programs in an uncommitted `build/` folder.

## Errors

### One error type, caught in main

Throw expected failures as one type carrying an explanation, for example `Error{code, message}`. `main` catches it, prints the explanation, and returns the exit code. Also catch `std::exception` and `...` in `main` so nothing leaves the program as an abort.

- Do not call `exit()` below `main`: destructors would not run.
- Do not throw from destructors, across C interfaces, or from signal handlers.

### Check every system call

Check every system call's result (`open`, `read`, `write`, `fork`, `rename`). Explain the call, path, and `strerror(errno)`. Retry calls failing with `EINTR`. Continue partial `read` or `write` operations until complete.

## Ownership

### Values first

Hold things by value: as locals, as members, and in `std::vector` and `std::string`. Return by value. Use no `new` or `delete`.

### The type says who owns

| Type | What it says |
|---|---|
| `T`, `std::unique_ptr<T>` | Owns it; it goes away with the owner |
| `T&`, `const T&`, `T*`, `std::string_view`, `std::span<T>` | Borrows it; must not outlive the owner |
| `std::shared_ptr<T>` | Multiple owners with unrelated lifetimes; explain why in a comment |

Do not retain `std::string_view` or `std::span` after the receiving call returns.

### A resource is released by a destructor

Wrap each resource (file descriptor, lock, child process, temporary file) in a small, movable but noncopyable class whose destructor releases it. No code path must remember to call `close`.

## Processes

### Between fork and exec

Between `fork` and `execve`, call only async-signal-safe functions: no allocation, `setenv`, or string building. Prepare argv, envp, and paths before `fork`.

## Style

### Plain code

Readability comes before cleverness, and cleverness before speed. Use plain functions and structs, `if`, and `for`; each function does one thing. Avoid template tricks, macros hiding control flow, and inheritance deeper than one level. Every `if` uses `{}`.

### C++ names

Use `CapWords` for types and `snake_case` for functions, variables, and files. End member variables with `_`. Unavoidable macros use `AOS_UPPER_CASE`.

### Say it in the type

- Use `const` for anything unchanged.
- Use `explicit` on single-argument constructors.
- Use `override` on every overriding function.
- Use `enum class`, not plain `enum`; `nullptr`, not `0`.

## Checking

### Build clean, then run

Build without warnings. After changing memory or process code, also build with `-fsanitize=address,undefined` and run the same calls. Then follow "Run it before handing it in" in aos-spec/impl.
