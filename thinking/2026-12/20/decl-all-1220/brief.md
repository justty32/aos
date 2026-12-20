This brief collects the facts and poses the problem for fable: can every spec in proto9/spec be turned into the new decl form ({envs, requires, use, use_way}), and what stands in the way; no design.

# decl-all-1220 / brief

← [README](README.md)｜[inventory](inventory/README.md)｜format and decisions: [decl-require-1220](../decl-require-1220/README.md) (「他的裁決（12-20）」), [proto](../decl-require-1220/proto/README.md)

Paths from `proto9/spec/` unless written otherwise; lines checked against HEAD baebd503f. *draft* = line decl-v2-1220's uncommitted working tree (12-20 afternoon); run `git log --oneline -15` and `git status --short proto9` first.

## 0. The ask

The user, 12-20: 「decl那塊可以直接開始走正規方法，去調查規劃目前的spec通通轉成這種decl形式，是否會有問題了。沒問題的話直接開始做吧」

"This form": a spec folder Y holds decl files (`decl/*.json`, `decl.json`, `.decl/*.json`, `.decl.json`, all run in that order); each require runs against X with `AOS_OBJ=X`, `AOS_SPEC=Y`; only its exit code counts (hard rule, decision 6); `use_way:"shell"` runs `<use> -c <joined string>` (decision 8), 2 s a require; requires that change things or wait go in `Y/test/` and run only on request (decision 2). Decision 1 retired v1 `calls` (usage, help, args, cost) entirely.

## 1. Inventory

217 files, 856 KB, read by seven sonnet readers, one per subtree; per-page tables in [inventory/](inventory/README.md). About **4460 normative rules** (hand counts, ±10%):

| Bucket | Meaning | Rules | Share |
|---|---|---|---|
| R | read-only from outside, exit code only | ~755 | 17% |
| T | from outside, but changes things or waits (→ `test/`) | ~1750 | 39% |
| N | not checkable from outside (internal, model's view, intent, security, 2nd machine, "never") | ~1375 | 31% |
| F | file/folder format, read-only with `cat`/`jq`/`ls` (X is a path, not a process) | ~580 | 13% |

**Page kinds**: object, command (`aos …`, `N/peer/.exec`), format (tooldef, ns list, `meta.json`, home), guide (spec/writing.md, ext/as.md), impl (readme.md:13: "what our implementation chose; the spec does not require it"), index (~25 pages, no rules). Advice only by their own words: base/cmd/help.md:13, impl/std/limit/ways.md:1.

**What a spec folder is today.** base/main.md:34: "An interface is a declaration, its spec pages and its program, kept together in one folder of the spec tree … Its name is its address … `aos-spec/<path>`." Every folder with a readme.md is a spec folder (readme.md "How to read"); subdomains nest (`proc/kernel`, `agent/eca/kernel`). Installed as-is to `$AOS_HOME/iface/` (`proto9/install/docs/01-tree-and-run.md:13`); found by `aosiface.places()` (`proto9/lib/base/iface/aosiface.py:10-25`: `AOS_IFACE_DEFS` then `$AOS_HOME/iface`).

**How proto9 maps spec → object.** Only through v1: an object names interfaces by `include` in its own `X/.decl` — "a claim and nothing enforces it" (base/main.md:34). The *draft* drops that: "no object writes a declaration about itself: nothing writes `X/.decl`" (base/decl.md:13 *draft*). So in the new form nothing links an object to its spec; the caller gives both. This matches base/main.md:30: whether an object has a domain "depends on what the object can actually do, not on whether that subfolder exists". Exception, nominal by its own list: as-eca.md:11 "it is an eca if its list names eca".

## 2. Object kinds and what can be checked

| Kind | AOS_OBJ would be | Must run? | R/T/N/F % (rough) |
|---|---|---|---|
| any proc (proc/main, detail, log, cwd, pause) | a live proc folder | yes | 22/25/46/6 |
| kernel; hook; ns | kernel endpoint or agent carrying `kernel` (as-kernel.md:16); any `D hook`; proc with `X/ns/list.json` | yes | 10/64/21/5; 14/70/16/0; 1/69/21/9 |
| agent (main, ctl, llm, restart, hook, park, tokens) | agent endpoint | yes | 11/71/16/1 |
| agent source S (agent/source.md) | a folder run per call; no process | no | 34/19/6/41 |
| timer, goal, mail | a level of an agent (`X agent timer …`) | yes, except mail delivery while R is stopped (mail/main/main.md:62) | 16/71/11/2; 7/76/7/10; 25/47/22/5 |
| agent extensions (attention, wca, compact, image, tools-call, llm-self, aos-mcp) | agent endpoint; must first carry the extension | yes | 17/50/26/7 |
| eca agent, claude, eca-a2a | agent endpoint with a terminal screen and a real CLI | yes | 15/50/24/11; 9/31/50/9; 3/62/21/14 |
| eca kernel, llm kernel, webchat | kernel endpoint `K`/`L`/`W` | yes | 24/48/23/6; 19/44/29/7; 17/63/17/2 |
| llm interface | an executable (e.g. a fake llm) called with argv/stdin | no process | 24/31/39/6 |
| ext level, aspect folder, endpoint (req) | `X` or `X/N` (aspect folder) | yes for words; no for `meta.json` | ext 13/18/37/32; req 22/26/38/15 |
| peer port, hub, stub | `N/peer/.exec` (runs in caller), git store, folder | no; a port must be set up first | 6/19/50/25 |
| format objects: tooldef, ns list, home, `.cost`, metatable | a file or folder | no | mostly F |
| spec folder, code tree | a folder | no | spec 4/0/56/40; impl 2/4/58/35 |
| `aos` command pages | the command, or a fixture folder it reads | only `req`/`call` | 58/16/26/0 |

**Examples** (more in each inventory file):
- R: proc/main.md:66 unknown call exits 2; agent/eca/kernel/main.md:39 status first line `idle`/`busy`/`stopping`; agent/attention/main.md:43 `U attention check …` gives "the same exit code and the same first line as the real call would give, nothing queued" — a built-in dry run.
- T: agent/timer/main.md:65 "A timer runs at most 1 second late"; agent/mail/main/main.md:62 a stopped R still receives letters; every webchat `send` (needs a logged-in page).
- N: other/peer/main.md:112-116 what the port's model is given; spec/writing.md tone (30 of 38 N); "up to the implementation" 22 times in agent/eca.
- F: llm/tooldef.md (6 of 14 F); llm/kernel/impl/main.md `conf.json`, `hold.json`, `limits.json`; base/home layout.

## 3. Problems for 「通通轉成」

Each with evidence; none decided here.

**P1. Most rules are not exit-code checks.** R+F, the read-only part, is about 30%; T 39%; N 31% cannot be written as a require at all. So the prose cannot be replaced by decl files; at most, decl files sit beside it. Which of those two "convert" means is open (Q1).

**P2. Rules that exist only inside a require.** At HEAD, timer's call shapes (usage line, defaults, `ls` columns) were in v1 `timer/decl.json` only; agent/timer/main.md:9 pointed there, and the prose had no text for 7 of the 8 shape rules (inventory/agent-core.md §3e). In the *draft* timer/main.md:9 says "The shape of each call … is what `X agent timer help` prints", and the exact usage line is now written only inside a `grep -qF` string in the new `timer/decl.json`. Under "only the exit code counts", the rule's text lives in shell code. Every spec whose shape lives in help output will meet this.

**P3. The same words on many kinds: a check can pass on the wrong object.**
- Exit 2 on an unknown word holds for any proc and level (proc/main.md:66, base/call-help.md:19). The prototype guards with `help add` first (proto README "碰到的").
- `help` everywhere (call-help.md:15); `status` with four meanings: `X status` (proc), `X agent status` (agent/main/ctl.md:62-66), `K eca-kernel status` (agent/eca/kernel/main.md:39), `W webchat status` (webchat/main-queue.md:84-86).
- An agent carrying llm answers `X llm …` "with the same words, files, and exit codes as an llm kernel" (llm/kernel/as-llm.md:19); same for an agent carrying kernel (proc/kernel/as-kernel.md:16).
- eca takes "words starting with `eca`" (agent/eca/readme.md:7) and the eca kernel's domain is `eca-kernel` (agent/eca/kernel/main.md:23).
- The spec's own precedent for telling kinds apart: proc/main.md:68, send a read-only word of the domain and see exit 2 or not.

**P4. Level-generic specs lost `at`.** req (`help`), ext (`ls/add/rm`), hook, and proc rules hold "at every level". v1 mounted them with `include … at` (base/ext/readme.md:23: ext "always included under words ending in `ext`"). The new sub-check runs `"$AOS_DECL_CHECKER" "$AOS_OBJ" --spec "$AOS_SPEC/../req"`, i.e. at X's top only. `aos req X/N …` = `aos req X N …` only when the aspect opens `X/N/.sock` (base/ext/aspect.md:58-60), and which one it opens is per aspect.

**P5. Things a checker here cannot provide.**
- Real model calls (cost): llm replies (llm/main.md:49-59), eca rounds, compact summary, image-gen, peer sync. Rule: real-CLI tests only with the cheapest model (wf/workflows/common/user.md:68). Existing tests use fakes: `proto9/test/eca/peek-llm.sh` (stub `claude`), fake llm `fsm-text` (llm/kernel/impl/main.md:32).
- Browser and login: all of webchat, all of wca.
- A second machine or OS: peer cross-machine rules, Windows pointer files (base/req/main-detail.md:20-21), impl/py/os.md.
- Waits far over 2 s: 600 s `--wait`, 300 s llm/tool defaults, 1 h compact idle, 60 s hook timeouts, 6 h notify letters.

**P6. Spec layout, checker and zh tree.** At HEAD, `spec/.exec` fails a spec folder that has `test/` or `decl/`: tried on a copy of agent/timer (scratchpad only): "contents do not list test", "test: no readme.md", and with `--same-as` the zh copy, "test: not in … the two trees hold the same files and folders". end-check runs this checker. The *draft* fixes it: specread.py `is_file_folder` skips `decl/` and `test/` holding no `.md`; structure.md and structure-run.md list `test/` as master-tree only. decl files are not translated (readme.md: "Programs and `decl.json` are in this tree only").

**P7. Size rules do not name JSON or test scripts.** spec/structure.md:37 "Suggested limits: `readme.md` 4 KB, every other file 8 KB" (a suggestion; the checker measures `.md` only, speccheck.py `check_file`). impl/main.md:37-41: code files ≤300 lines and 8 KB, "code files" undefined for JSON. `test/late.sh` is a program in a spec folder.

**P8. Cost and time.** Prototype: 0.02–0.04 s a require, timer's 5 in 0.12–0.16 s, `--test` 1.1 s (proto README). ~755 R rules at one require each ≈ 20–40 s a pass, plus booting one live object per kind. Many T waits are minutes to hours (P5).

**P9. Who runs and when.** Decision 2: `test/` runs only when asked. Nothing runs decl checks today. end-check runs the spec layout checker only; `proto9/test/run <home>` needs a scratch home and boots its own trees (proto9/test/README.md). Checking every kind needs a scratch tree with one live object per kind; a fake-model agent exists (`fsm-text`), a stub eca exists in tests, nothing exists for webchat, wca, or a two-port peer.

**P10. Suggestions and our choices.** "should", "suggestion", "up to the implementation", and impl.md content are not requirements (base/req/top.md:20 "This rule is a suggestion"; help.md:13; readme.md "impl.md holds what our implementation chose; the spec does not require it"). Writing them as requires would make them required. impl.md rules are counted in the totals (e.g. 145 in eca, 64 in proc/peer).

**P11. Exit codes differ per word.** llm 3 = accepted, no answer yet (llm/main.md:59); webchat 3 = sent, no complete answer (webchat/main-send.md:97); eca-usage 0/1/2/4, eca-kernel 0/1/2/5. Each require uses its own spec's table.

## 4. What v1 covered and what decl-v2-1220 is doing

**v1 decl.json at HEAD: 4 files, 13 calls, 3 includes, shapes only, no checks.**
- `proc/decl.json`: include `aos-spec/base/req`; `req ctl`, `req state`, `req status`, `req log`.
- `base/ext/decl.json`: include req; `req`, `req ls`, `req add`, `req rm`.
- `base/req/decl.json`: `req help`.
- `agent/timer/decl.json` (2107 B): include req; `req`, `req add` (8 args, usage line, defaults), `req rm`, `req ls` (`-j`).
- Writers `X/.decl/` (procown, kerntop, agentdecl), `S/.decl` (install/decl-src); readers `aos call`, offline `aos help`, `aos cost`, timer usage (decl-require-1220/review.md §1).

**Prototype** (thinking/2026-12/20/decl-require-1220/proto/specs/): `req/` (help, state), `timer/` (5 read-only + `test/late.sh`), plus format demos (y, z, four, own-shell, help-state).

**decl-v2-1220.** Landed: fde950508 (use_way), 4daf132e9. In the working tree, not committed when this brief was written:
- base/decl.md and base/decl-detail.md rewritten to the new format; decl-fields.md, decl-include.md, cmd/decl-check.md deleted.
- The checker moved to `proto9/lib/base/decl-check`, `declrun.py`, `declref.py`.
- `agent/timer/decl.json` converted and `agent/timer/test/late.sh` added.
- agentdecl.py, timerdecl.py and install/decl-src deleted.
- The spec checker taught about `decl/` and `test/`.
- 32 spec `.md` pages touched to drop v1 words (base/cmd, cost, ext, proc/kernel, eca).

Not converted in that tree: `proc/decl.json`, `base/ext/decl.json`, `base/req/decl.json` are still v1-shaped. Re-check before planning. New work should not redo: the format pages, the checker, timer, the spec checker change.

## 5. Questions for the user (to list, not decide)

1. **What "convert all" means**: decl files beside the prose (prose stays the rule, requires check what they can), or requires as the rule itself (as timer's usage line now)? With N ≈ 31%, the prose cannot go away entirely (P1, P2).
2. **How far into `test/`**: the largest bucket is T (~39%). Every spec gets `test/` for all its T rules, only some, or none for now? May `test/` call a real model (cheapest only) or only fakes and stubs (P5)?
3. **Who runs the checks and when**: by hand only (`--test` already on request), or should a harness (`proto9/test/run` against a scratch tree, or end-check) run all read-only requires on each change (P8, P9)?
4. **Kinds we cannot run here** (webchat and wca need a logged-in page; peer needs a second machine or two ports; eca needs a real CLI): do their spec folders get decl files anyway, marked as unrun here, or wait (P5)?

Convention, not asked: impl.md choices and "should"/"suggestion" are not written as spec requires (precedent readme.md:13); `decl/`, `test/` layout is decl-v2's.

## 6. For fable to answer (beyond the user's questions)

- How a require hits the right kind (P3), and how level-generic specs are checked at a level without `at` (P4).
- Where a rule's text lives when its exact form is only a require string (P2).
- Order of work over the ~25 kinds and the fixture tree it needs (P8, P9).
