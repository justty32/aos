This file is split off from call.md, the calling convention: what one call passes and returns, and what each side, exec and req, is, collected in one table; every cell is already ruled elsewhere, and this file adds no rule.

# base: calling convention

← [base](readme.md)

"One way to call", "Order of words", "Shared action words", "Common exit codes", "Words that need the caller's side", "What is not called with words": see [call.md](call.md). "Default behavior", "File names and lookup", "Who runs the metatable program", "exec": see main [main-metatable.md](main-metatable.md). Request, endpoint, frame: see aos-spec/base/req. `aos exec`, `aos req`, `aos call`: see the branch [cmd/](cmd/readme.md). Below, X is the object being called.

This file collects what several rules say in one place. The rule in parentheses is the one that defines it; where the two disagree, that rule wins. The fields of a declaration ([decl.md](decl.md)) describe the cells here.

## One call

One call = a side (exec or req) + an object + words + stdin, giving stdout, stderr, and an exit code ("One way to call"; "What a request is" in aos-spec/base/req).

```
aos exec X <words>…
aos req X <words>…
```

- The words on both sides are the same and mean the same ("One way to call"). The order of words, shared action words, and common exit codes 0 to 3 are the same on both sides ("Order of words", "Shared action words", "Common exit codes").
- Neither replaces the other ("One way to call"; "No falling back between run and request" in aos-spec/base/req). `aos call X <words>…` looks at X first, then chooses a side once ("aos call" in the branch cmd).
- What is called by its own convention (a tool, an llm, a kernel exec target, a checker) has the same shape: the words are the arguments recorded for it, one `<target>`, or none; input is on stdin or in env ("What is not called with words").

## exec and req side by side

| | exec | req |
|---|---|---|
| Who runs | The caller ("One way to call", "Who runs the metatable program") | X ("One way to call") |
| What runs or receives | If X is an executable file, X itself ("Default behavior"); if X is a folder, its exec metatable ("File names and lookup"); if X has none and `X/<first word>` has one, that program ("Words that need the caller's side") | Where X accepts requests: X itself as a sock, the `.sock` its meta points to, `X/.sock`, or `.in` with `.out` ("Two ways to send a request" in aos-spec/base/req; "Find where requests are accepted" in the branch cmd) |
| How words travel | argv ("Who runs the metatable program"; "aos exec" in the branch cmd) | The first line of the connection, separated by spaces ("Two ways to send a request") |
| stdin | Wherever the runner connects it ("exec") | Sent after the first line ("Two ways to send a request") |
| stdout, stderr | Wherever the runner connects them ("exec") | The reply's two kinds of frame, `o` and `e` ("Exit codes and frames" in aos-spec/base/req) |
| Exit code | The program's ("exec") | N of the closing frame ("Exit codes and frames") |
| env, cwd | The caller's, and so are permissions ("One way to call", "exec"); running a metatable adds `AOS_OBJ` and `AOS_OP`, running an executable file removes these two ("Who runs the metatable program"; "aos exec" in the branch cmd) | X's ("One way to call"; "Only argv and stdin go with a request" in aos-spec/base/req) |
| Terminal | Whatever the runner connects ("exec"; "Find and run" in the branch cmd) | Does not travel ("Only argv and stdin go with a request") |
| Must X be running | No: the caller runs ("exec") | Yes: if it cannot be reached, it is treated as not running ("Cannot connect" in aos-spec/base/req) |
| Exit codes given by the calling side | `aos exec`'s 127, 126 ("aos exec" in the branch cmd) | `aos req`'s 127, 126, 125 ("When aos req fails" in the branch cmd) |

## Arguments in the words

- Arguments and flags follow the action ("Order of words"). Their spelling and order follow python's argparse, for requests and runs alike ("What a request is" in aos-spec/base/req). Example: positional arguments in order, a flag as `--name value`, a switch flag as `--name` alone, everything after `--` positional.
- Input goes on stdin; results go on stdout, and so does a failure explanation ("One way to call").
