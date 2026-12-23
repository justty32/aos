This file explains how the decl files of a spec folder are written: where they go, what a require may check, and how a require is proved before it is kept.

# writing: decl files

← [entry](readme.md)

For the rest of writing, see [writing.md](writing.md). The format and how requires are run are in aos-spec/base decl.

## Beside the prose

Decl files are mainly explanation: they give commands that show how to check the rules. A reader picks which requires to run. Decl files are added next to the pages; the prose stays whole. A rule that cannot be checked from outside by exit code stays prose only and is read there.

Not written as requires: `impl.md`, rules that say "should", "suggested" or "up to the implementation", and the impl/ code rules.

## Where

`decl.json` by default. `decl/<page>.json`, named after the page it checks, only when one file would pass 8 KB. Requires that change things or wait go in `test/` (`test/<page>.json` plus the scripts they run).

An executable file in `decl/` (or `decl` itself) is a check of its own, run with no arguments (see aos-spec/base decl), and is always required. So a helper script that a require calls does not go in `decl/` with the execute bit: it goes in `test/` or outside the four places.

A new spec folder writes its checks as executables in `decl/` from the start. When you change a spec page, also rewrite the checks of that page that way if they are still requires in json: a Python program when a check needs any logic, one program per interface that runs several checks and prints one line per check (the heading it checks, pass or fail) before its exit code; a small bash file for a check of one or two lines. Convert existing pages as they change, not all at once. Escaped Bash inside json is easy to get wrong and hard to change (quotes, no comments, several forms).

`_note` says, per require index, which heading of which page the require checks. Example: `agent/timer/decl.json`.

## Required and optional

X fits when every required require exits 0 and no file is bad. There is no expected exit code. A rule that expects a non-zero code checks it inside the require's own shell, `<call>; [ $? -eq 2 ]`, with no pipe hiding the code, and is guarded (see "Guard every negative").

A costly require or one not for every reader is optional, especially one that makes X call its model. Write it as an inst object with `"optional": true` in a stdin-way entry. The probe stays required.

## Probe first

The first require of a kind is its positive probe: a read-only word of the kind's own domain that exits 0. Examples: `aos req "$AOS_OBJ" state` for a proc, `agent timer help add` for timer.

For "takes requests", use the base/req sub-check: `"$AOS_DECL_CHECKER" "$AOS_OBJ" --spec "$AOS_SPEC/<rel>/base/req"`. A spec does not sub-check its whole parent kind; it uses the parent's probe. That is about the domain above it; an interface that inherits another (see aos-spec/base main) sub-checks that one whole. Write that check as a stdin-way require in a decl file, not as an executable, with a `timeout_ms` long enough for all the other's requires.

## Guard every negative

A require that expects a failure or a non-zero code starts with the probe, so it cannot pass on an object of another kind:

```
<probe> >/dev/null 2>&1 || exit 1; <call>; [ $? -eq 2 ]
```

Example: require 3 of `agent/timer/decl.json`.

## Optional items

For an optional word, or an object that may lack an item: probe the kind, then `exit 0` when the item is absent. Such a require passes on every object of the kind. The object built to carry the item is checked to have it (a positive control) outside the decl file.

## Exact text

An exact text a rule pins (a usage line, a column list) is a plain value in the file's `envs`, used as `"$NAME"`. It is not buried inside a `grep` string.

## Words in argv for levels

A spec for something every level has (req, ext, hook) checks X's top. A spec that owns a level writes the level's words itself: `aos req "$AOS_OBJ" agent ext ls`.

A longer generic test is one script in the generic folder's `test/`, taking the level words as arguments and called by each level's `test/`. No environment variable names the level.

## Tests in test

A test cleans up after itself (a trap), uses names like `decl-test-$$`, leaves X as it found it, and finishes within 10 s. It never names a model: the object decides what it runs on. A test that makes X call its model is optional. Example: `agent/timer/test/late.json` and `late.sh`.

## Proof

A require is kept only after it passed on an object of the kind and failed on objects of other kinds: a plain folder, a stopped object, the nearest other kind.

A rule the implementation fails is not bent to pass. The require is left out and the failing rule is reported.
