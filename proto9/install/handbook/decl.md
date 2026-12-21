Decl: a spec folder Y explains what an object X must do, with decl files whose requires show how to check it; a reader runs the ones they pick.

# what

## decl files

A spec folder Y holds decl files in `Y/decl/*.json`, `Y/decl.json`, `Y/.decl/*.json` or `Y/.decl.json`. A full check reads all four places. Each file is one JSON object: `requires` (an array of commands, may be empty), and optionally `use`, `use_way`, `envs`. Nothing is written into X and X is not asked for a declaration.
Spec: `iface/base/decl.md#/Places of decl files`

## shell way

`"use_way": "shell"`: each require is a string (an array of strings is joined), run as `sh -c`. X is `$AOS_OBJ`, Y is `$AOS_SPEC`:
`{"use_way": "shell", "requires": ["aos req \"$AOS_OBJ\" help", "test -d \"$AOS_OBJ\""]}`
Spec: `iface/base/decl.md#/Shell way`

## inst way

No `use_way`: each require is an argv array (or an object with `argv` and optional fields), run by a program the runner provides as `aos-inst`. It resolves `{"$env": "AOS_OBJ"}`:
`{"requires": [["aos", "req", {"$env": "AOS_OBJ"}, "help"]]}`
Spec: `iface/base/decl.md#/Inst way`

## result

A require passes when it exits 0; output never decides. X fits Y when every required require passes and no decl file is bad. A require has 2 s by default; it fails if it runs out of time.
Spec: `iface/base/decl.md#/Result of a require`
Spec: `iface/base/decl.md#/A spec folder`

## optional

An inst object may carry `"optional": true`. A failing optional require is only listed; it does not stop X from fitting. A string or array is always required.
Spec: `iface/base/decl.md#/Required and optional`
