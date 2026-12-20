Decl: how a spec folder Y says what an object X must do to be one of its kind, as commands that must exit 0; `aos decl --check X --spec Y` runs them on X. Check first if unsure, then call.

# what

## decl files

A spec folder Y holds decl files, in `Y/decl/*.json`, `Y/decl.json`, `Y/.decl/*.json` or `Y/.decl.json`; all are read. Each is one JSON object: `requires` (an array of commands, may be empty), and optionally `use`, `use_way`, `envs`. Nothing is written into X and X is not asked for a declaration.
Spec: `iface/base/decl.md#/Places of decl files`

## shell way

`"use_way": "shell"`: each require is a string (an array of strings is joined), run as `sh -c`. X is `$AOS_OBJ`, Y is `$AOS_SPEC`:
`{"use_way": "shell", "requires": ["aos req \"$AOS_OBJ\" help", "test -d \"$AOS_OBJ\""]}`
Spec: `iface/base/decl.md#/Shell way`

## inst way

No `use_way`: each require is an argv array (or an object with `argv`, `envs`, `cwd`, `timeout_ms`), run by `aos-inst`, which resolves `{"$env": "AOS_OBJ"}`:
`{"requires": [["aos", "req", {"$env": "AOS_OBJ"}, "help"]]}`
Spec: `iface/base/decl.md#/Inst way`

## result

A require passes when it exits 0; output never decides (the report shows the last line of its stderr for people). Each has 2 s, then it is killed and fails. Every require runs, even after one fails.
Spec: `iface/base/decl.md#/Result of a require`

# aos

## aos decl

- Check whether X fits Y, one line a require and a last `summary` line:
  `aos decl --check X --spec Y`
- Also run Y's `test/*.json` instead (checks that change things or wait):
  `aos decl --check X --spec Y --test`
- Show the line sent to each require:
  `aos decl --check X --spec Y -v`

Mind: exit 0 fits, 1 does not fit (a require failed, a file is bad, or Y has no decl file), 2 wrong use (`aos decl X` alone is one). A stopped X or a plain folder is checked the same way; requires that need X running fail. `aos-decl-check X --spec Y` is the same program.
Spec: `iface/base/cmd/decl.md#/aos decl`
