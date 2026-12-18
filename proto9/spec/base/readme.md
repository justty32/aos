This file is the aos base spec: the spec every domain must follow, covering objects, domains, the seven base operations, and metatables.

# base: the base spec

← [spec](../readme.md)

aos works with the file system: a file or folder that a unix path can point to is an object. There are seven base operations: six taken from 9P, plus exec. A folder can hold a program for an operation; that program is called a metatable. Objects, the seven base operations, and metatable lookup together form aoslua. `.aosm` is the reserved name. `AOS_HOME` is the folder where aos is installed.

Every domain must follow this spec; every other spec builds on its operations.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Objects, domains, interfaces, `.aosm`, a domain's meta, aoslua, the seven base operations |
| Main | [main-metatable.md](main-metatable.md) | metatables (default behavior, file names and lookup, who runs the program, recursion guard), exec, `AOS_HOME` |
| Details | [main-detail.md](main-detail.md) | Edge cases of several rules in main: how paths are spelled on each system, the `"meta"` key in `.aosm`, aoslua, the seven base operations, default behavior, file names and lookup, who runs the metatable program, the recursion guard, what an executable file is |
| Branch | [call.md](call.md) | Calling: the one form every call is written in (`aos req` or `aos exec`, the object, then the words), the order of the words, words that need the caller's side, shared action words, common exit codes, what is not called with words |
| Branch | [call-help.md](call-help.md) | Split off from call.md, `help`: every level answers `help`, `help` followed by words looks deeper, a folder run with `help` only prints, what an attached program answers |
| Details | [call-detail.md](call-detail.md) | Edge cases of rules in call.md and call-help.md: what counts as accepting requests, only the first word is routed, a checker's `help`, the `help` lines, the lines that explain an action |
| Branch | [call-abi.md](call-abi.md) | Split off from call.md, the calling convention: what each side of a call passes and returns, in one table; no new rule |
| Branch | [cost.md](cost.md) | Declared cost: an object may say in `.cost` what calling it costs; a table or a program, how one cost is written, which entry answers, the lines of an answer, a declared cost is only a claim; details at the end of the file |
| Branch | [decl.md](decl.md) | Declarations: an object may write in `.decl` (file or folder) how it can be called; keys, which entry answers, only a statement, who writes |
| Branch | [decl-fields.md](decl-fields.md) | Split off from decl.md, the fields: of one call, one argument item, stdin and stdout, composing a call or tool description |
| Details | [decl-detail.md](decl-detail.md) | Edge cases of decl.md and decl-fields.md: written wrong, not matching reality |
| Branch | [cmd/](cmd/readme.md) | The aos command: how the shipped `aos` dispatches by the seven operations and explains without executing; `aos req`, sending requests on behalf of the user; `aos call`, which looks first and then sends a request or runs; `aos help`, which says what can be called; `aos cost`, which says what a call costs; the special mode entered by typing just `aos`; its details are in the folder too |
| Subdomain | [iface/](iface/readme.md) | The interface spec, a separate spec |
| Subdomain | [req/](req/readme.md) | The request spec, a separate spec |
| Subdomain | [ext/](ext/readme.md) | The extension spec: which domains or extensions each level of a running thing carries, and how to see, add, and remove them |
| Subdomain | [home/](home/readme.md) | The install layout: what each folder in `$AOS_HOME` holds, how to install and switch versions |
| Implementation | [impl.md](impl.md) | Not required by the spec: how long the shipped `aos help` waits for an answer; how the shipped `aos cost` runs a `.cost` program |

Runnable files: none; the implementation is outside the folder, in the aos command in `proto9/lib/base/cmd/`.
