This is a v1 proposal for publishing an interface as one header, its meaning and its implementation, tried on req, ctl, ext and timer.

# Expand once, publish the result

Write the common words once in an interface header. Include it where the program takes on that role. Publish both the claim and the resulting calls. **Reading X never needs the SDK that built X.** A stopped proc, an old reader and a mounted view can all use the same rows. No new question for the user is needed for this trial.

## One format, two places

A small object's complete published `.decl`:

```json
{"decl":1,"from":"x","version":"0.4.2","spec":"aos-spec/proc",
 "include":[{"id":"base/req@1"},{"id":"proc/ctl@1"},{"id":"proc/portable@1"}],
 "calls":{
   "read":{"stdout":{"type":"text"},"changes":false},
   "exec dump":{"usage":"dump","args":[],"stdout":{"type":"bytes"}},
   "req ctl":{"usage":"ctl stop","help":"stop this proc","args":[{"name":"action","required":true,"enum":["stop"]}]}
 }}
```

- Keep `decl:1` and `calls` required; all additions optional. `version` belongs to the writer. `id` on a definition names the whole interface, including program contract and prose. A different meaning gets a new ID (`@2`); this is independent of the spec collection's release number. No second `implements` list.
- Install header documents beside the English pages, e.g. `proto9/spec/base/req/header.json` becomes `$AOS_HOME/iface/base/req/header.json`. The document is in `.decl` format, **not** the spec folder's own `.decl`: otherwise the folder would advertise the operations it describes. Resolve `id` by full path before `@` under `AOS_IFACE_DEFS` then the installed tree; require an exact ID. Keep older editions in a separate search root if needed.
- An explicit include `{"id":"lab/net@1","at":"/p/common/iface.json/net","format":"json-pointer"}` opts into addressing a piece. On reaching a regular file, interpret the remaining `/net` as JSON Pointer inside it. Unsupported or missing: report unresolved when expanding/checking, never run the target. The ID still names the claim. No change to ordinary path lookup.
- Name any of `stat read write create remove wstat exec`. Read/write/exec are the common uses, not a smaller operation table. Bare keys describe the owning object's operations; `create/remove/wstat` take a child name. Same key for an override: `aos which` shows the actual handler. `aosmt.py`'s `KEYS` limits meta mappings, not ordinary metatable lookup (`candidates` tries all seven). No file list, variables, constants or type language; use existing `enum` and inline JSON `schema`.
- Keep `exec` + argv words and `req` + words. Only these two compete in `aos call`. Keep `.` and today's matching. `proc/portable@1` has `calls:{}`. A second header `proc/portable-move@1` can include it and declare `exec move` with one required `path` argument `to`, i.e. `aos exec X move /new/root`. No move implied by the first mark.

## Three headers and the programs behind them

`base/req/header.json`:

```json
{"decl":1,"id":"base/req@1","calls":{},
 "abi":{"side":"req","input":["argv","stdin"],"output":["stdout","stderr","exit"],"context":"callee","over":["write","read"]}}
```

**Req means:** X accepts requests. Send argv then stdin over one connection, or use the paired FIFOs. Return `o`/`e` data and one final `x` frame. Keep env and cwd at X. An incomplete reply gives 125; never retry as exec. Keep transport, framing, forwarding and cleanup in `base/req/main*.md`. `lib/base/req/aosreq.py`, `aoswire.py` and `aosserve.py` supply caller, framing and server. `over` describes the exchange, not two shell commands. **Do not emit a bare `req` call**: today that would match every word and make `exec dump` ambiguous. The convention describes the channel, not its vocabulary.

`proc/ctl/header.json`:

```json
{"decl":1,"id":"proc/ctl@1","include":[{"id":"base/req@1"}],
 "calls":{"req ctl":{"usage":"ctl stop","help":"stop this proc","args":[{"name":"action","required":true,"enum":["stop"]}]}}}
```

**Proc control means:** stop taking work, finish pending replies, then stop. Keep shutdown order in `proc/main.md`; `lib/proc/proclib.py` implements it for standalone procs. `stop` is an argument per `base/call.md`. Agent round control is a different interface. Including ctl already claims req; repeated includes collapse.

`base/ext/header.json`:

```json
{"decl":1,"id":"base/ext@1","include":[{"id":"base/req@1"}],"calls":{
 "req ext":{"usage":"ext ls | add <name> | rm <name>","help":"what this level carries"},
 "req ext ls":{"usage":"ls","help":"what this level carries, one a line","args":[],"stdout":{"type":"lines"}},
 "req ext add":{"usage":"add <name>","help":"take one on now and register it","args":[{"name":"name","required":true}]},
 "req ext rm":{"usage":"rm <name>","help":"take one off now and register that","args":[{"name":"name","required":true}]}
}}
```

**Ext means:** change this level only, record after success, never edit the source. `base/ext/main*.md` keeps idempotence, persistence and failure rules; `aspect.md` keeps the agreement. `lib/base/ext/extdom.py` implements `ExtList.call`. Include `{"id":"base/ext@1","prefix":["agent"]}` to insert `agent` after the side in each row. This claims ext there, not at X's top level. Req still describes X's channel.

## Publishing and checking

- Expand at build or registration. Merge within a writer: identical signatures coalesce, missing fields may be filled, local help/examples win, conflicting signatures or an include cycle get a diagnostic, never silently pick one. Across independent writer files keep today's duplicate-key rule. Publish full rows once per owner plus the includes. Expose claims separately (`aos decl --includes X`), including mark-only files; don't pollute the existing call listing.
- For running procs, feed the expanded table to both help and `aosdeclw` after registering the level. Keep dynamic filtering and atomic writes. Installable sources use their own exec header, not the future proc's. Tools keep tooldef as input to the existing single-exec adapter; an explicit `.decl` still wins. Keep `.cost` precedence and meta lookup separate.
- `--check` resolves includes afresh and compares required **exact** keys and declared argument/I/O fields against published rows, then compares live help as today. A parent prefix is not evidence. Report unresolved, conflicting, missing and skipped separately. Only an independent handler registry can attest that each row is bound; compare it when available. Matching two generated views is not proof. No check on the call path.

## First cut and rollback order

1. Add the reader and include expander alongside `rows_to_calls`. Exercise old files, a mark alone, a nested include and `exec dump` on a req endpoint. Old readers ignore the new keys; never give them unexpanded headers as object declarations.
2. Install req, ctl and ext headers. Compare generated rows with existing help before switching one writer. Preserve the old writer for rollback. Keep the seven ops, shared words/exits, help obligations, CLI and wire rules in prose. Replace `call-abi.md` with a generated view once exec has its matching ABI header.
3. Trial `agent/timer/header.json` at prefix `agent timer`. Today `main.md` repeats `add/rm/ls` from `agenthelp.py`. Move all three usage lines, flags, saved stdin and last output line into the header. Example: `"req ls":{"usage":"ls [-j]","args":[{"name":"json","flag":"-j","type":"bool"}],"stdout":{"type":"lines"}}`. Keep the exact schedule alternatives in `usage`, not a false set of independent flags. Keep time rules, `--`, missed runs, restart and failure in prose; `lib/agent/timer/timercmds.py` still parses. Compare help, composed argv and old/new row keys before removing duplicates. Then apply the split to hook, mail, tools and kernels.
4. Retire `base/iface/` and `req/callable.md`; no replacement judge. Keep layout comparison in history. Clean base indexes, checker references in call/help/details, `req/top.md` and `lib/base/req/layout-check` (allow `.decl` and `.cost` instead of `.iface`). Keep `spec/.exec` as an explicit spec linter with its own documented exits. Update `spec/readme.md`, `structure-run.md` and linter rules for headers, not implicit checkers. Mirror prose in `spec-zh`, share English JSON, exempt it from mirror parity. Keep installed `iface/`, name lookup and p9ft filters untouched. This cleanup rolls back independently.
