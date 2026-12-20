This file is the decl-all-1220 reader's inventory of proto9/spec/base/ without cmd/ (base, req, ext, home, and the v1 decl pages as they were at HEAD before decl-v2-1220 rewrote them): rules per page split into R/T/N/F, object kinds, examples and problems (hand counts, about ±10%).

# Inventory: proto9/spec/base/ (without cmd/)

Read only; nothing run. Rule counts are my own reading and are approximate (±15%). Bucket splits marked "?" are uncertain. Paths below are relative to `/home/lorkhan/repo/aos/proto9/spec/base/`.

## Table

| file | bytes | page kind | object kinds | rules | R | T | N | F |
|---|---|---|---|---|---|---|---|---|
| readme.md | 723 | index | none | 0 | 0 | 0 | 0 | 0 |
| index.md | 3616 | index | none | 0 | 0 | 0 | 0 | 0 |
| impl.md | 1482 | impl | any-proc (aos help/cost), `.decl` folder of a running proc | 9 | 0 | 3 | 4 | 2 |
| main.md | 5925 | guide +format (.aosm, meta, interface) | any object, spec folder (interface = folder with decl.json), `.aosm` file, meta file | 24 | 0 | 0 | 16 | 8 |
| main-detail.md | 7566 | guide +format | any folder with a metatable, `.aosm`, meta file | 47 | 0 | 10 | 33 | 4 |
| main-metatable.md | 4250 | format (lookup / default behavior) | any folder (metatable lookup), home (`AOS_HOME`) | 25 | 3 | 5 | 15 | 2 |
| call.md | 6787 | guide (calling contract; exit codes) | any-proc that answers req/exec, domain with an attached `.exec` | 44 | 7 | 6 | 31 | 0 |
| call-help.md | 4218 | command-contract of `help` (object answer) | any level of any running object; folder run with `help` | 22 | 16 | 0 | 6 | 0 |
| call-detail.md | 3849 | guide (details of the two above) | same as call/call-help | 20 | 9 | 0 | 11 | 0 |
| call-abi.md | 4274 | guide (adds no rule; restates call.md) | none | 0 | 0 | 0 | 0 | 0 |
| cost.md | 6520 | format (`.cost` table/program) +command (`aos cost`) | folder with `.cost` | 46 | 12 | 1 | 18 | 15 |
| decl.md | 8165 | format (v1 decl) | folder with `.decl` (any object, also a stopped one) | 52 | 8 | 3 | 14 | 27 |
| decl-fields.md | 7695 | format (v1 decl) | decl file / entry | 42 | 0 | 0 | 11 | 31 |
| decl-include.md | 6315 | format (v1 decl) | decl file, spec folder | 37 | 12 | 0 | 11 | 14 |
| decl-detail.md | 7080 | format (v1 decl) | decl file / folder | 37 | 3 | 2 | 12 | 20 |
| ext/readme.md | 2337 | index | none | 0 | 0 | 0 | 0 | 0 |
| ext/main.md | 5541 | object (`ext` level of a running instance) +format (meta.json) | kernel, agent, any running instance X with levels; `X/meta.json`; source folder S meta | 38 | 2 | 7 | 15 | 14 |
| ext/main-detail.md | 5259 | object +format | same | 36 | 3 | 9 | 8 | 16 |
| ext/as.md | 1957 | guide (how to write a spec) | none | 8 | 0 | 0 | 8 | 0 |
| ext/aspect.md | 7395 | object +format | aspect folder `X/N`, running instance X | 33 | 8 | 4 | 13 | 8 |
| ext/decl.json | 560 | format (v1 decl, 1 include + 4 calls) | ext level of any instance | 4 (entries) | 2 | 2 | 0 | 0 |
| home/readme.md | 1490 | index | none | 0 | 0 | 0 | 0 | 0 |
| home/main.md | 3262 | format (install layout) | home (install) | 18 | 0 | 1 | 4 | 13 |
| home/main-detail.md | 2178 | format | home (install) | 17 | 0 | 2 | 7 | 8 |
| req/readme.md | 2348 | index | none | 0 | 0 | 0 | 0 | 0 |
| req/decl.json | 317 | format (v1 decl, 0 include + 1 call `req help`) | any level taking requests | 1 (entry) | 1 | 0 | 0 | 0 |
| req/impl.md | 795 | impl | endpoint sock | 2 | 0 | 0 | 2 | 0 |
| req/top.md | 1620 | format (layout of endpoint top level) | endpoint folder X (any proc) | 6 | 1 | 0 | 1 | 4 |
| req/main.md | 7127 | object (endpoint: sock / .in .out, frames) | any proc endpoint, kernel, agent | 36 | 10 | 6 | 15 | 5 |
| req/main-detail.md | 6262 | object (first line, pointer file, cannot-connect) | endpoint | 34 | 10 | 9 | 10 | 5 |
| req/main-detail-frame.md | 2893 | object (frames) | endpoint | 16 | 7 | 3 | 6 | 0 |
| req/later.md | 5947 | format ("run later" registered line `<target> [argv]`) | any registering place (timer, hook…), R = the side that runs | 28 | 0 | 12 | 12 | 4 |
| req/later-detail.md | 3151 | format | same | 21 | 2 | 8 | 8 | 3 |
| **total** | 138904 | | | **~703** | 116 | 93 | 291 | 203 |

Notes on the table:
- call-abi.md says itself "adds no rule" (call-abi.md:1, :9). Its 11-row table (call-abi.md:26-37) only restates call.md, so rules = 0.
- ext/decl.json and req/decl.json are v1 decl files, counted as entries (4 and 1). They are included in the total.
- All "v1-decl" pages: decl.md, decl-fields.md, decl-include.md, decl-detail.md = **168 rules** (decl.md 52, decl-fields 42, decl-include 37, decl-detail 37), plus 2 decl files. impl.md:23-29 "How a running object writes" (3 rules) also describes how v1 `.decl` is written; I counted them in impl but they are v1-decl related. Other pages that only point at v1 decl and carry no v1 rule of their own: main.md:34-36, cost.md:15, decl pointers in call-abi.md:9, req/top.md:15.

## 1. Object kinds in this subtree

| object kind | page(s) | what AOS_OBJ would be | must be running for R? |
|---|---|---|---|
| any-proc / any level (the `help` answer) | call-help.md, call.md, call-detail.md | path of a live proc folder X (kernel, agent…) or `X/<domain>` | Yes. `aos req X … help` needs a sock (call.md:22; call-abi.md:36 "Must X be running: Yes"). `aos exec` of a folder does not need a process (a folder with `.exec`, call-help.md:36-42) |
| endpoint | req/main*.md | live proc folder with `.sock` or `.in`/`.out`, or a sock file itself (req/main.md:28) | Yes for frames/exit codes; the file kinds (FIFO, socket type) are visible without a request |
| `ext` level | ext/main*.md, ext/decl.json | live instance X (kernel/agent folder) or `X/<domain>`; plus `X/meta.json` file | Yes for `ext ls/add/rm`; no for `meta.json` keys |
| aspect folder | ext/aspect.md | folder `X/N` (e.g. `X/agent/timer`) | `X/N/.sock` only while running; aspect detection is files only (aspect.md:86) |
| folder with `.cost` | cost.md | folder X, file or program `X/.cost` | Not needed (`aos cost` reads files, cost.md:104); a `.cost` program is executed (cost.md:88) |
| folder with `.decl` / decl file | decl*.md | folder X, or one `.json` file, or spec folder S with `decl.json` | Not needed (decl.md:101) |
| metatable folder | main-metatable.md, main-detail.md | any folder, with `.exec`/`.ls`… files | No for lookup; running one is exec |
| `.aosm` / meta file | main.md, main-detail.md | file `X/.aosm`, `X/meta.json` | No |
| home (install) | home/*.md | `$AOS_HOME` folder | No |
| endpoint top level | req/top.md | endpoint folder X; the checker exists: `proto9/lib/base/req/layout-check` (53 lines) | No (file listing) |
| run-later registrations | req/later*.md | not an object by itself; it is a string/JSON line kept by another place (timer, hook…) | Only the registering place (T: needs side effects) |
| spec folder | main.md:34 | S/decl.json | No |
| none | readme, index, call-abi, as.md | | |

## 2. Examples per bucket

R (read-only, exit code):
- `help` prints one line per word `usage TAB sentence`, exit 0: call-help.md:15-17.
- Unknown word exits 2: call-help.md:19; same in call.md:78.
- `X help a` = `X a help` = `X a help` for any order: call-help.md:28, :30, :32.
- Caller-side words refused with exit 2 on `req`: call.md:49.
- `aos cost X words` prints `key TAB json`, exit 1 and empty stdout when nothing declared: cost.md:76, :83.
- `ext ls` prints one name per line: ext/main-detail.md:9.

T (side effects or waits):
- `ext add N` / `ext rm N` change the list, exit 0/1 rules: ext/main-detail.md:13-15, :23-25.
- Request cannot connect, 1 s wait for `ok`: req/main-detail.md:71-72 (timing, 125).
- Cleanup when a proc stops, removes `.sock` etc.: req/main.md:52; req/main-detail.md:64-66 (needs stop).
- Registering a `$HOME/x` word is rejected with exit 2 and nothing registered: req/later.md:44.
- Default behavior table (write, create, remove, wstat): main-metatable.md:21-31.
- Install refuses a non-empty target: home/main.md:76.

N (not checkable from outside):
- "The caller itself runs the metatable program: env, cwd, permissions": main-metatable.md:45.
- "A declaration is only a statement. Nobody verifies them": decl.md:94; cost.md:98-103 (claim, not a promise).
- Only argv and stdin go with a request, env is not sent: req/main.md:100-105.
- "Programs do not write into `$AOS_HOME`": home/main.md:66.
- Looking operations stay light (suggestion): main-metatable.md:53.
- Suggestion: open deeper socks first: req/main-detail.md:76-81.

F (file formats, read-only by inspecting files):
- Decl file keys `decl`, `calls`, `include`…: decl.md:42-49.
- Cost table is a JSON object, value forms `[low,high]`, `null`: cost.md:23, :48-54, :126.
- `meta.json` four keys `ext`, `ext-original`, `ext-added`, `ext-deleted`: ext/main.md:66-77; consistency `ext = original + added − deleted`: ext/main-detail.md:70.
- Pointer file holds one line `tcp 127.0.0.1:<port> <token>`: req/main-detail.md:16.
- `$AOS_HOME` folders `bin/` names start `aos`: home/main.md:13; `iface/` is the whole spec tree: home/main.md:41.

## 3. Problems for "convert all of it to decl"

(a) Same word answered by many kinds
- `help` is a shared word for every level of every object (call-help.md:15, :21), unknown word exits 2 for every level (call-help.md:19). A check `aos req X help | grep -qF ...` for a kernel, an agent, a timer all follow the same rules, so base alone cannot tell them apart; they pass or fail only on the grep text. Kernel and agent are not named in this subtree except as examples (req/main.md:115 "kernel, agent"; call.md:94 "kernel exec target").
- Exit 2 for unknown word, 0/1 common codes (call.md:72-84) are shared by all domains; a check "exit 2 on unknown word" passes on any object that follows base, including a wrong one.
- `ext` has the same words `ls/add/rm` at every level (ext/main.md:11-14; ext/decl.json:4-10). `X ext ls` on a kernel vs on an agent look the same; the output (what is carried) is the only difference. `X <domain> ext` is a different level (ext/main.md:13-14).
- `ext/decl.json` includes `aos-spec/base/req`, which gives `req help` (ext/decl.json:2; req/decl.json:3): so `req help` is in every interface that includes ext or req.
- An exec-side vs req-side same call (call.md:44-50; decl.md:70, :84-90): `aos call` refuses when both exist. A require using `aos req` passes on the req side only; the exec side is a different check.
- `.decl` vs `.cost` both found by the same "File names and lookup" with name `decl` / `cost` (decl.md:16; cost.md:17), same location list (decl-detail.md:11-13; cost.md:112-114).

(b) Rules that only hold while running / need a model / network / second machine
- All `req` rules need a running endpoint (call-abi.md:36; req/main.md:56 "cannot connect = not running"). Fit with "X not running = does not fit".
- Pointer file, Windows, WSL, "a caller on unix reaches a proc on Windows": req/main-detail.md:20-21, :71 (needs a second machine/OS; N).
- No model calls in this subtree; the only "spends nothing" rule is cost.md:92 (`.cost` program must call no llm), N.
- `/proc/self/fd` only Linux: req/impl.md:11.
- Windows rules in main-detail.md:16-20, :123-125 (N on a unix machine).

(c) Rules about file formats / layout, not a live object
- Whole decl pages (decl.md, decl-fields.md, decl-include.md, decl-detail.md): format of JSON files, F bucket 55%.
- home/main.md, home/main-detail.md: layout of `$AOS_HOME` (F 60%).
- `meta.json` keys (ext/main.md:64-82), `.aosm` meta key (main.md:63-75), tooldef-to-decl table (decl-detail.md:66-72).
- req/top.md: layout of endpoint top level, with the suggestion status (req/top.md:20 "This rule is a suggestion"; :22 only a note). A decl require on this would be `aos-layout-check` exit code, but that program "gives only a note; it is not an error" (req/top.md:22; lib/base/req/layout-check:2-3), so exit code may be 0 even when off layout (not verified, I did not run it).
- "Suggested/should" rules, which have no pass/fail: call-help.md:11 (two of four rules are "should"), main-metatable.md:53, req/main-detail.md:76, req/top.md:11, call-detail.md:49.

(d) Guides/prose with nothing checkable
- readme.md, index.md, ext/readme.md, home/readme.md, req/readme.md: indexes only.
- call-abi.md: restates; "adds no rule" (call-abi.md:1).
- ext/as.md: rules for people who write specs ("answer all four", ext/as.md:24); nothing to ask a live X (N 8/8).
- main.md Godot analogy and "Objects have domains" (main.md:28-30): "nobody checks whether it matches reality" (main.md:30). This page says that a domain is not checkable by its folder.

(e) v1 decl in this subtree
- Files: `ext/decl.json` (560 B) and `req/decl.json` (317 B). No `decl.json` at base top.
- `ext/decl.json`: keys `decl`:1, `include`: 1 item (`aos-spec/base/req`), `calls`: 4 (`req`, `req ls`, `req add`, `req rm`), fields used: `help`, `usage`, `stdout`, `changes`, `args` (ext/decl.json:1-11). No `at` here (the readme says it is included "under words ending in `ext`", ext/readme.md:23).
- `req/decl.json`: `decl`:1, no include, `calls`: 1 (`req help`, with `usage`, `args`, `stdout` type lines, `changes` false) (req/decl.json:1-8).
- What v1 decl covers (all in decl*.md):
  - Top-level keys: `decl` (=1), `calls`, optional `include`, `from`, `version`, `spec`; unknown ignored (decl.md:42-51).
  - Calls: key = first word `exec`/`req`/the 6 other ops/`.`, then words; `<name>` placeholder; two keys when sides differ (decl.md:57-73); "Which entry answers" (decl.md:75-90). Fields of an entry: `help usage args stdin stdout exit changes needs cost example spec name` (decl-fields.md:15-28); arg item keys (decl-fields.md:55-66); stdin/stdout (decl-fields.md:84-90); composing a call (decl-fields.md:118-127), a tool description (decl-fields.md:129-136).
  - Include: array of address or `{"path","at"}` (decl-include.md:11); address forms `/`, `$AOS_HOME/`, `aos-spec/`, relative (decl-include.md:27-32); what an address reaches (:39-41); `at` mounting (:49-54); same key twice (:56-62); not found (:64-66); loop (:68-70).
  - `--claims`: only named in decl-include.md:7, :66, :77 (lists includes; unresolved still listed; wrong items not listed). `--check`: decl-include.md:62, :66, :70 (clash, unresolved). The command itself is in cmd/ (not in my subtree).
  - `.decl` file or folder and who writes (decl.md:22-28, :103-119; decl-detail.md:7-24, :64-83).
- v1-decl rule count: 168 (see table notes). They are about the format being retired; no live-object check in them is lost except `aos decl`/`--check` behavior (R 23, rest F/N).

(f) Conformance statements and existing tests
- No page here says how conformance is checked. Closest: "Nobody verifies them" (decl.md:94 at HEAD before decl-v2; cost.md:98); "Determine request support by inspecting entries, not by trying a request" (call-detail.md:9); "Querying a table calls nothing; it only reads files" (cost.md:104); `aos-layout-check` gives notes only (req/top.md:22). Not found: "`ok` means only what can be measured…" in this subtree (grep for measure/conform/verif only gave the lines above).
- Tests in `proto9/test/` (readme: `/home/lorkhan/repo/aos/proto9/test/README.md`): `decl/` (reader-include, reader-ops, link, same-*: tests for the `aos decl` reader and `--check`), `ns/exec-link.sh` (kernel exec of a linked `.exec`), `eca/peek-llm.sh`, `llm/edge.sh`. None tests call/help/cost/ext/req/home rules directly. These tests build fake fixtures (reader-build.sh, link-build.sh), not live objects. `lib/base/req/` holds `layout-check` and python helpers without a test folder in the spec subtree.

(g) Expensive / slow
- 1 s connect wait, 1 s wait for `ok` (req/main-detail.md:71-72), 2 s `help`/`cost` waits (impl.md:11, :18): fits the 2 s limit only barely; a dead pointer port can take "about 2 seconds … possibly never" (req/main-detail.md:71).
- Start/stop and kill checks: req/main-detail.md:66 (SIGKILL), decl-detail.md:60 (forced stop), ext/main.md:32 (stop and start) – all T.
- Install/switch versions (home/main-detail.md:35): T, destructive.
- Timeout kill of a run-later group (req/later.md:81): T.
- No model calls in this subtree.

## 4. Rough share per object kind (of ~703 rules incl. decl.json entries and impl)

| group | rules | R% | T% | N% | F% |
|---|---|---|---|---|---|
| core call/help/cost/metatable/main (main*, call*, cost) | 228 | 21 | 10 | 57 | 13 |
| v1 decl pages (decl*.md) | 168 | 14 | 3 | 29 | 55 |
| ext (main, detail, as, aspect, decl.json) | 119 | 13 | 18 | 37 | 32 |
| home | 35 | 0 | 9 | 31 | 60 |
| req (endpoint, frames, later, top, impl, decl.json) | 144 | 22 | 26 | 38 | 15 |
| impl.md (base) | 9 | 0 | 33 | 44 | 22 |
| **all** | **~703** | **17** | **13** | **41** | **29** |

Only R (17%) is easy in the new decl form; N is the biggest (41%). Excluding the 168 v1-decl rules: ~535 rules, R 17%? (93 R), T 14% (88), N 45% (243), F 22% (111) — computed from the group rows above, approximate.
