This file lists the contents of the base spec folder.

# base: contents

← [base](readme.md)

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Objects, domains, interfaces, `.aosm`, a domain's meta, aoslua, the seven base operations |
| Main | [main-metatable.md](main-metatable.md) | metatables (default behavior, file names and lookup, who runs the program, recursion guard), exec, `AOS_HOME` |
| Details | [main-detail.md](main-detail.md) | Edge cases of several rules in main: how paths are spelled on each system, the `"meta"` key in `.aosm`, aoslua, the seven base operations, default behavior, file names and lookup, who runs the metatable program, the recursion guard, what an executable file is |
| Branch | [call.md](call.md) | Calling: the one form every call is written in (`aos req` or `aos exec`, the object, then the words), the order of the words, words that need the caller's side, shared action words, common exit codes, what is not called with words |
| Branch | [call-help.md](call-help.md) | Split off from call.md, `help`: every level answers `help`, `help` followed by words looks deeper, a folder run with `help` only prints, what an attached program answers |
| Details | [call-detail.md](call-detail.md) | Edge cases of rules in call.md and call-help.md: what counts as accepting requests, only the first word is routed, the `help` lines, the lines that explain an action |
| Branch | [call-abi.md](call-abi.md) | Split off from call.md, the calling convention: what each side of a call passes and returns, in one table; no new rule |
| Branch | [decl.md](decl.md) | Declarations: how a spec folder explains its rules as commands; the four places (a `decl` file or folder of executable checks and decl files, subfolders included), executable checks, the two ways (shell, stdin), required and optional, finding `use`, environment, time limit, result by exit code, cycles, when a check runs |
| Branch | [decl-stdin.md](decl-stdin.md) | The stdin way: an inst sent as one JSON line to `use`, and the program `aos-inst` |
| Details | [decl-detail.md](decl-detail.md) | Edge cases of decl.md: a bad file, `$ref`, `aos-inst`, finding `use`, limits, cycles |
| Branch | [cmd/](cmd/readme.md) | The aos command: how the shipped `aos` dispatches by the seven operations and explains without executing; `aos req`, sending requests for the user; `aos call`, which looks first, then sends or runs; `aos help`, what can be called; the special mode of a bare `aos`; details in the folder too |
| Branch | [real.md](real.md) | Stand-in folders: a folder with an `@real` link standing for a real folder; the real path of a path through one; a side that keeps a path keeps the real one |
| Branch | [form.md](form.md) | JSON forms: open objects, key ownership, short and long form, changes, and strict tables |
| Branch | [ref.md](ref.md) | Variables, paths into JSON files, and stored references |
| Subdomain | [req/](req/readme.md) | The request spec, a separate spec |
| Subdomain | [ext/](ext/readme.md) | The extension spec: which domains or extensions each level of a running thing carries, and how to see, add, and remove them |
| Subdomain | [home/](home/readme.md) | The install layout: what each folder in `$AOS_HOME` holds, how to install and switch versions |
| Implementation | [impl.md](impl.md) | Not required by the spec: how long the shipped `aos help` waits for an answer; the repo's internal decl runner |
| Declaration | [decl/](decl/) | Decl files of the base spec, one per page checked (`call-help`, `call-detail`, `call`, `main`, `main-metatable`): X is a running object taking requests at its top; help lines, unknown word 2, `status`, its meta, default read and exec. The pages say what the words mean |
| Test | [test/](test/) | Checks run on request, on programs and a fake endpoint in a temp folder: `call.json` (exec routing, codes, `aos call`), `main-detail.json` (lookup, argv, env, guard) |

Runnable files: the scripts of `test/` (run only on request); the implementation is outside the folder, in the aos command in `proto9/lib/base/cmd/`.
