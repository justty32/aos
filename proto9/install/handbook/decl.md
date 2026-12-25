Decl: a spec folder Y explains what an object X must do, with decl files whose requires show how to check it; a reader runs the ones they pick.

# what

## decl files

A spec folder Y holds decl files and executable checks in `Y/decl` (an executable file, or a folder of `*.json` decl files and executable checks, subfolders included), `Y/decl.json`, `Y/.decl` (the same) or `Y/.decl.json`. A full check reads all four places. An executable check runs with no arguments and passes on exit 0. Each decl file holds one entry: a string run with Bash, an array of entries run in order, or an object with `requires` (an array, may be empty).
An object may omit `use`, `use-way` and `envs`: the defaults are `/usr/bin/bash`, `"shell"` and nothing added. Nothing is written into X and X is not asked for a declaration.
Spec: `spec/base/decl.md#/Places of decl files`

## shell way

`"use-way": "shell"` or absent: each require is a string (an array of strings is joined), run as `bash -c` by default. X is `$AOS_OBJ`, Y is `$AOS_SPEC`:
`{"use-way": "shell", "requires": ["aos req \"$AOS_OBJ\" help", "test -d \"$AOS_OBJ\""]}`
Spec: `spec/base/decl.md#/Shell way`

## stdin way

`"use-way": "stdin"`: each require is an argv array (or an object with `argv` and optional fields), sent as one JSON line on stdin to `aos-inst` by default. It resolves `{"$env": "AOS_OBJ"}`:
`{"use-way": "stdin", "requires": [["aos", "req", {"$env": "AOS_OBJ"}, "help"]]}`
The install has no `aos-inst` and no runner for decl files: read such a require and run its argv yourself, with X in place of `{"$env": "AOS_OBJ"}`.
Spec: `spec/base/decl-stdin.md#/Stdin way`

## result

A require passes when it exits 0; output never decides. X fits Y when every required require passes and no decl file or entry is bad. A require has 2 s by default; it fails if it runs out of time.
Spec: `spec/base/decl.md#/Result of a require`
Spec: `spec/base/decl.md#/A spec folder`

## optional

An inst object in a stdin-way entry may carry `"optional": true`. A failing optional require is only listed; it does not stop X from fitting. A string entry, string require or array require is always required.
Spec: `spec/base/decl.md#/Required and optional`
