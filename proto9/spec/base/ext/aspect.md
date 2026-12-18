This file covers the branch "aspect" of the extension spec: which subfolders of a running instance are aspect folders, the agreement from registration to removal, what each side promises, two spellings of one call, and the hints `aos` gives; details are at the end.

# ext: aspect

← [ext](readme.md)

Domain, "Objects have domains", exec metatable, `AOS_OBJ`: see aos-spec/base. Request, endpoint: see aos-spec/base/req. `aos exec`, `aos req`, `aos call`, `aos help`, `aos decl`: see the branch cmd of aos-spec/base. Carry, the list in the instance, `add`, `rm`: see main. Below, X is the running instance (the endpoint), N is a name in the `"ext"` list of one of its levels, and S is its source folder.

## What an aspect folder is

When the list of X's level (`X/meta.json`) names N and `X/N` is a folder, `X/N` is the N aspect folder of X. One level down works the same way: when `X/<domain>/meta.json` names M and `X/<domain>/M` is a folder, that folder is the M aspect folder of that level. Each level follows its own list, as `ext` does.

- An aspect folder is part of X, not another object under it: it has no endpoint of its own (see "Carrying is not one more under it" in main).
- A subfolder the list does not name is not an aspect folder: a folder that only holds things (`X/a/steps`), the folder of the action word `ext` (`X/ext/`), a proc under X (`X/kernel/procs/<proc id>`). Under an aspect folder, each level again follows its own list.
- A listed name with no folder of the same name has no aspect folder; it is reached by words only.
- Only the same name counts: a name whose things are in a folder named otherwise (the list names `a-b`, the things are in `X/a/b/`) has no aspect folder.
- The list decides only what is called an aspect folder. Whether N really works still follows "Objects have domains" in aos-spec/base: what is actually there decides.

## When the agreement holds

X and N have an agreement from the moment N is registered in the list in the instance:

- First start from source: when S's list is taken into the instance; N is recorded in `"ext-original"`.
- `ext add N`: when the add succeeds and N is registered; N is recorded in `"ext-added"`.

Both give the same agreement. It is kept over a stop and start while the list still names N, and ends when `ext rm N` strikes N from the list. Source folder S is not part of it: S's list says only what to carry on start.

## What each side promises

### What X promises

- `X/N/` is N's: N keeps its things and attaches its program there.
- Requests whose words start with N go to N.
- Running X with words that start with N is running `X/N` with the words after N. When X has no exec metatable of its own, the caller's `aos exec` routes it (see "Words that need the caller's side" in aos-spec/base). When X has one, X's program must do the same.

### What the aspect promises

- Run directly (`aos exec X/N …`), N takes itself as the N aspect of X. X is the folder above the aspect folder, taken from `AOS_OBJ`; N takes nothing else as X.
- Words that need no work on the caller's side go on unchanged as requests to X.
- Before it does anything, N goes through X. When X refuses (N was removed, X is not running), N does not do it.

Each domain writes its side in its own `as-<name>` (see the branch [as.md](as.md)).

## Two spellings of one call

```
aos exec X N <words>      the canonical spelling: run X, the first word names the aspect
aos exec X/N <words>      the path of the aspect folder
```

While the agreement holds, the two are the same call. When X has no exec metatable of its own, both run the same program (the exec metatable of `X/N`) with the same argv (the words after N) and the same `AOS_OBJ` (`X/N`); env, cwd, and terminal are the caller's. When X has one, X's program makes it the same (see "What X promises"). Specs, help, and examples write the first.

### What goes in through X/N/.exec and X/N/.sock

What goes in through either file of an aspect folder is the same call on X that starts with N, without N:

- `X/N/.exec` (its attached program): `aos exec X/N <words>` is `aos exec X N <words>`.
- `X/N/.sock`: `aos req X/N <words>` is `aos req X N <words>`. It is not another endpoint; it is one more place X takes requests.

Which of the two an aspect opens is written in its own `as-<name>`. Both count only while the agreement holds. After `ext rm N`, `X/N/.sock` is taken away; `X/N/.exec` may stay, as that `as-<name>` says, and running it is refused by X (see "What the aspect promises").

### One level deeper

The word spelling looks only at the first word after X (see the details of "Words that need the caller's side" in aos-spec/base). `aos exec X/N M <words>` and `aos exec X/N/M <words>` are the same call one level down. From X, reach the second level by the path spelling or through N's attached program.

### Called from another path

N's program finds X as the folder above the path it was called by. When the aspect folder is a link, or is called through a link elsewhere, the folder it finds is not X. Only the path under X counts as running X's aspect.

## Run by files, not in the list

`aos exec X <word>` finds what to run by files and does not read the list. A folder `X/<word>` the list does not name (a box of tools, what stays after `ext rm`) still runs, but it has no agreement with X.

## Hints about aspect folders

When a call names an aspect folder P that cannot take it (for `aos decl`: P has no declaration), `aos` says how to write it on X: one more English line on stderr after the line it prints now (see the details).

- The exit code and every line printed now stay the same.
- The list is used only to say this, never to choose what to run or where to send.
- When the list cannot be read, nothing more is said.

## Details

### What an aspect folder is

Make P absolute without following links. P is an aspect folder when the folder above P holds `meta.json`, it reads as a JSON object, it has the key `"ext-original"`, and its `"ext"` is a list holding P's name. Otherwise (no file, not JSON, no `"ext-original"`, not listed) P is not one. Only the list in the instance has `"ext-original"`; a source folder's list does not, so nothing under a source folder is an aspect folder. `.aosm` is not read for this.

### Hints about aspect folders

`<P>` is the path as typed and `<N>` its name. `<X>` is the typed path without its last part when that part is N (`X/a` and `X/a/` give `X`; `./a` and `a` give `.`), else the absolute path of the folder above. `<words…>` are the words after P, quoted for the shell; with none, nothing and no trailing space.

| When | The extra line |
|---|---|
| `aos req P …`; P has no place that takes requests (127) | `aos: <P> is the <N> aspect of <X> and takes no requests itself: aos req <X> <N> <words…>` |
| `aos exec P …`; P has nothing to run (126) | `aos: <P> is the <N> aspect of <X> and has no program attached: aos req <X> <N> <words…>` |
| `aos call P …`; P has neither (126) | `aos: <P> is the <N> aspect of <X>: aos call <X> <N> <words…>` |
| `aos help P …`, whatever answered; the last line | `aos: <P> is the <N> aspect of <X>; all its words: aos help <X> <N> <words…>` |
| `aos decl P …`; P has no `.decl` (1) | `aos: <P> is the <N> aspect of <X>; its calls are declared there: aos decl <X> <N> <words…>` |

`aos which` prints what it prints now, with no hint.
