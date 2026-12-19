This is the briefing for fable and astra before round 3 on `.decl`: the user's rulings, where the earlier thinking, the spec and the code stand today, and what round 3 should work out (collected 12-19 by six sonnet readers, put together by opus).

# think-1219 / brief for round 3

← [think-1219](README.md) | Round 1: [fable](fable.md), [astra](astra.md), [argon](argon.md). User reaction: [he-1219](he-1219.md). Round 2: [fable-2](fable-2.md), [astra-2](astra-2.md).

All paths are relative to the repo root (`/home/lorkhan/repo/aos`). The user's words are quoted verbatim in 「」. Everything else is a summary; open the file when a point matters.

## 0. How to work this round (read first)

- **Settle by precedent yourselves.** When C, Unix, plan9 or an established practice already gives the conventional answer, state the choice in one line and move on. Do not put it to the user. He was angry that "what if a word changes meaning" was asked: 「改意思這種東西他媽的還好意思問我，媽的蠢問題」. Raise to him only real direction calls that have no obvious default, and keep those few.
- **Think at the interface level, not the function level.** In aos an interface is **declaration + program + spec, one unit** (「我們這邊是宣告+程式+規範，三位一體」). Do not lean on C function-level analogies such as `dup`/`dup2`, `strncpy`, or `memcpy` symbol versions (「不要用這種dup,dup2，唉，那是寫程式」). C may still be used for the `.h` / include / linker *shape*.
- The rulings below are settled. Do not reopen them.

## 1. The direction and the rulings

**Direction (12-18, [decl-version-1218](../../18/decl-version-1218.md)).** `.decl` becomes the C `.h` of an aos object:
- 「C語言的.h中，宣告可以有變數/函數/巨集/類型定義。類型定義就是interface，巨集就是文字替換(directive能承擔一點責任)，變數這塊就是檔案的讀寫(read/write<->get/set)，函數這塊就是exec加上抽象自定義的行爲(req等)。」
- 「req就是第一個抽象自定義行爲，不然的話最基礎行爲就是get/set/call，對應read/write/exec。」
- 「所有的呼叫慣例可以層層疊疊，但最底層根基反正就是read/write/exec。啊至於怎麽加，那還是得界面，也就是req本身會有.decl？」
- 「我們現有的spec其實要改掉很多，或者說精簡很多，很多都可以納進.decl」, and later 「的確，.h/.c/readme三個要分開...」
- From [he-1219](he-1219.md): 「檔案不要進.decl，.decl保持小巧簡潔，如同C .h。」

**Rulings, 12-19 afternoon** (full text in [README](README.md), section 「他 12-19 下午對第二輪的裁決」). His words: 「walk是我隨手說的，實際的基礎操作仍是plan9那幾個。界面能不能指到json檔中的某一段，我覺得要看支援不支援……include？甲，如同C語言一樣。include卻沒做到其中幾項？照C的做法...反正就是自己承擔風險……portable就只標記一下就行，但可以做另一版標記……特殊物件？啥鬼？就自己定唄，界面的好處就是你隨便宣稱。…….iface全部退場，比對檔案佈局是其中一種實作，後續可以借用。」

| Topic | Ruling |
|---|---|
| `$lua` and other directives | Not in v1 (「$lua第一版先不做。」). |
| Base ops | Still the plan9 ones. No walk. |
| Interface address into a json piece (e.g. `common/iface.json/kkk`) | Depends on whether the claimer says it supports that. A reader who sees that `iface.json` is a file looks inside the json. aos's own programs will implement it, as far as is convenient. |
| include | Like C: including an interface = claiming to implement it. |
| Included but not implemented | Like C: the implementer's own risk; whoever trusts it carries the consequence. |
| portable | Only a mark. Optionally a second mark naming which exec, called how, moves it. Special objects get no special rule; each claims what it claims. |
| Changing meaning | The whole interface gets a new name, which is a new version. The interface is decl + program + spec together; it is the whole unit that changes, not single functions. 「改新意思就是開新版號」. |
| `.iface` | Fully retired. Layout comparison is one possible implementation, to borrow later. |

Older rulings that still hold and match: 「沒寫宣告、宣告過期，這些都是自己要承擔的風險。」 (12-18 call-abi); 「基本操作就這八個，剩下的就全都在介面中宣告。」 (11-26, base-op count since changed, the principle not); 「aos基礎規範就認這幾個，後續有其他人想要加，那就不關我們的事。」 (12-10).

## 2. Earlier thinking: index

Status tags: **kept** (still holds), **open**, **overturned** (by a 12-19 ruling).

### 2a. Roots, Oct to Dec 10
- `thinking/2026-11/26/aospl循址與元介面-1126.md`: unix path = universal address; base ops plus `__meta` metatable names borrowed from Lua; 「基本操作就這八個，剩下的就全都在介面中宣告。」; the interface-declaration file is soft (if you declare and cannot deliver, the risk is yours). Also the `xxx.json#/yyy` addressing idea. **Kept** in principle; op list later changed.
- `thinking/2026-12/01/proto9-kernel與decl-1201.md`: first use of the name `.decl` (renaming `.aos/interfaces`). **Kept.**
- `thinking/2026-12/02/三種用法與看用之分-1202.md`: an object is used by writing, running or reading it: 「我們要使用他，無非就是寫入東西、執行他、讀取他並做事情」. Origin of read/write/exec. **Kept.**
- `thinking/2026-12/03/一晚上的想法-1203.md`: subjective / claimed / real; 「你可以宣告自己有，假裝自己實作了這些，那aos也會相信你，啊後續出事了你得自己擔。」 Root of "not implementing is your risk". **Kept.**
- `thinking/2026-12/04/aos底下與元表-1204.md`: `.aos` = the object's metatable / vtable; 「對，那.aos/decl就當成meta宣告檔，細節後續再設計」; read/write/exec = set/get/call; the old "`.aos/decl/xxx` exists means it claims interface xxx" form to be dropped. Direct ancestor of `.decl` = `.h`. **Format open → now round 3.** Same day, `介面寫法-1204.md`: the user wants interfaces describable in JSON, not only as folders.
- `thinking/2026-12/05/介面表示規範-1205.md`: an interface may be a file tree or a JSON Schema file (「你可以直接用一個json schema檔案來代替檔案樹做界面描述」), plus `$ref`/`$override` and the proto8 directive system. Precedent for the json-piece ruling; the Lua/JS VM part is **overturned** by "no `$lua` in v1".
- `thinking/quotes/user-advice/20261206-aos核心規範.md` and `thinking/2026-12/06/照v0.1重想-1206.md`: the user's own interface spec v0.1. Five ways to judge (executable, readable file, writable file, `.iface`/`.exec` in a folder, layout comparison). The source of `.iface`. **Overturned** (`.iface` retired); rule 5 is the "layout comparison" kept for borrowing.
- `thinking/2026-12/07/比佈局常用詞調查-1207/05-第169到170段定案.md`: v0.2, `"meta": {"iface": …}` and the `layout` keys. **Overturned** with `.iface`.
- `thinking/2026-12/08/主線重整-1208/01-版號規則.md`: spec version rules (vX.Y.Z, X = incompatible). **Kept**; matches "new meaning = new version".
- `thinking/2026-12/10/aos根基-1210/02-呼叫規範重做.md`: the seven 9P-based ops, walk belongs to the user, metatable at the base-op layer, `AOS_MTPP`; 「感覺直接用9p也不錯」. **Kept**, but see the op-count question in §6.
- include precedents: `thinking/2026-11/20/aos-defnew-cp-1120.md` (「就是說，好比C語言的include，並且是#include "..."，我是希望夾內的路徑都不改。」); `thinking/2026-11/21/hook-points-引入寫法-1121/` (`$include` vs `$ref`); `thinking/2026-11/19/aos-vs-c-1119/00-使用者原話.md` (the "aos as C" analogy).
- Integrity and operator overload: `thinking/quotes/aos-原話/第502段起.md` §512: 「所謂差距，可以參考lua的metatable中的add()或C++的operator overload那塊，同樣可以用界面表示：你必須實作XXX，才能XXX。」 Also 「誠信」 in `thinking/quotes/aos-原話/第386段起.md` §389.

### 2b. Dec 14 to 16
- `thinking/2026-12/14/aos指令-1214/` (README, `02-三層表與特色.md`): three layers: seven base ops → applications (ls, cat, rename…) → the base pattern `req`. Other 9P messages are not subcommands. **Kept**; the closest earlier picture of "conventions stacked on the base".
- `thinking/2026-12/14/界面結構-1214/`: an interface grows from a file into a folder (README, `.exec`, `.iface`, `.aosm`); concept → spec → implementation, and the trinity: 「你甚至可以三位一體，說這個小程式既是概念，也是規範，更是基礎實作。」 The folder-with-`.iface` part is **overturned**; the trinity idea is what "decl + program + spec" now builds on.
- `thinking/2026-12/15/exec-req-1215/` (`04-原話.md`, `08-登記一行規範-擬.md`): only two actions, run (exec) and request (req); llm as a function whose interface spec 「就是設定這個函數的define」. **Kept.**
- `thinking/2026-12/15/spec-new-base-1215/06-對不上與沒寫進的.md`: 10 places where spec and the user's words disagree, 10 things he said that the spec never wrote. A to-do base for any spec rewrite. **Open.**
- `thinking/2026-12/16/call-unify-1216/` (README, `03-裁定與已改.md`): one call form `aos <req|exec> <object> <words…>`, exit codes 0/2/3, `help` on every level. The most complete "convention as contract" today. **Kept, in spec.**
- `thinking/2026-12/16/cost-decl-1216/`: `X/.cost`, a file X itself claims (JSON table or program). The first landed "object declares itself" mechanism, keyed like `.decl`. **Kept.**
- `thinking/2026-12/16/spec-三層-1216` and `spec-文體-1216/01-提案.md`: specs are like programs in natural language; 「好比寫C/C++的時候，通常會把define放在檔案頂端，然後class/function/global declare放最上面」. The nearest precedent for "spec page = `.h` on top, meaning below". **Partly open.**
- `thinking/2026-12/16/iface-retire-1216/`: the old `proto9/iface` folder retiring. Consistent with the 12-19 ruling.
- `thinking/2026-12/14/log與registry預設不寫-1214/README.md`: 「未來會有一個規範，用於說自身保証能夠在關閉後重新找回，也就是portable」. `thinking/2026-12/15/home-ref-1215/`: links written as `$AOS_HOME/…`, the only implemented portable behaviour.

### 2c. Dec 17 to 18
- `thinking/2026-12/18/decl-version-1218.md`: **the main source.** Order: C's six ways to catch header/library mismatch; C++ (nominal, COM's freeze-and-add-`IFoo2`); Go (structural, conformance tests); five aos points (claim with version, `--check` checks shape, published interface frozen, `other_decl/` records "I verified X", tests); `.decl` holding exec/req/interface; the `.h` split into `calls`/`vars`/`types`/`consts`; his three answers (no `#ifdef`, maybe `$lua`; vars are only an analogy; new conventions maybe like argv); conventions stack; spec slimming (shape goes into `.decl`, meaning stays in the spec, like `.h` vs man page; suggested trial: timer or llm kernel). Settled since: `$lua`, no walk, `.iface`, include semantics. Still **open**: whether `vars`/`types` sections exist, slimming trial and order.
- `thinking/2026-12/18/portable-updatable-1218.md`: portable links = ELF rpath (`$ORIGIN`-style relative inside home, `$AOS_HOME/…` from outside); updatable "follow new defaults" = Debian conffile three-way merge; "can still read it" = zlib-style version handshake. He: 「都不錯。我是覺得，其實這些都應該做成界面，也就是想遵守的可以自己遵守」. Big vs small interfaces left open; portable now settled as "only a mark". Updatable is not covered by the 12-19 rulings.
- `thinking/2026-12/18/call-abi-1218/` (README, `03`, `08`, `09`, `11-施工紀錄.md`): the `.decl` that exists today: decided and built 12-18. 「沒寫宣告、宣告過期，這些都是自己要承擔的風險。」; exec and req not mixed (both answer → error, caller names the side). **Kept**; round 3 extends it, does not replace it lightly.
- `thinking/2026-12/17/template-portable-1217/07-待裁.md`: portable and updatable are claim-type specs, planned under `proc/portable/` and `proc/updatable/`.
- `thinking/2026-12/17/old-ideas-1217/03-十二月上半.md`, `04-他挑的與他說的.md`: `other_decl/` and trust; picked, not scheduled.
- `thinking/2026-12/18/why-unix-plan9-1218.md`: unix + plan9 is the base for engineering speed only.

## 3. The spec today: what folds into `.decl`

The spec is English in `proto9/spec/`; `proto9/spec-zh/` is the Chinese mirror.

### 3a. How `.decl` is defined now
- `proto9/spec/base/decl.md`: `X/.decl` is a file or a folder (one `*.json` per party: `x.json` for X's own words, one per carried domain). It is found like `.cost`, and meta `"mapping"` can redirect it. Only folders have one. No upward lookup, no inheritance. Keys = `exec|req` + words, `.` = X itself, `<name>` = any word. Longest-prefix match. When both sides answer, the caller must choose. "X writes its declarations itself. Nobody verifies them." A declaration "does not point to anything".
- Shape: `{"decl": 1, "from": "a", "version": "0.4.2", "spec": "aos-spec/a", "calls": {"req a say": {"help": "…"}}}`. `decl` and `calls` are required; unknown keys are ignored.
- `proto9/spec/base/decl-fields.md`: per-call fields `help usage args stdin stdout exit changes needs cost example spec name`. Args: `name flag type required many enum value dashdash help usage`. Also the normative "compose a call" and "compose a tool description" algorithms.
- `proto9/spec/base/decl-detail.md`: edge cases. Versioning: one integer for the whole file; an unknown or newer `decl` makes the whole file undeclared; "only changing the meaning of an existing field, key, or value changes the version". Tool folders: `tooldef.json` is read as one `exec` entry.
- `proto9/spec/base/cmd/decl.md`: `aos decl [--check] X [words…]`. `--check` asks X's live `help` and diffs usage/help text only.
- Not in the spec at all: include, directives, types, macros, interface addresses, portable marks, per-interface versions, any way for a convention to have its own `.decl`.

### 3b. Other pages and whether they fold
| Page(s) | Today | Fold into `.decl`? |
|---|---|---|
| `base/main.md`, `main-metatable.md`, `main-detail.md` | Seven ops `stat read write create remove wstat exec` (9P six + exec); metatable `X/.<op>` via `AOS_MTPP`; defaults table; `.aosm` the only reserved name; an "Interface" section. | No; this is the bottom layer, kept as prose. But it states seven ops where the direction says read/write/exec. |
| `base/call.md` | One call form; shared action words `ls add rm get set status ctl ext help`; common exit codes 0/1/2/3, 125–127. | **Yes**, as the `req` convention's own `.decl` (+ a page of meaning). |
| `base/call-abi.md` | exec-side vs req-side table; says "no new rule". | **Yes**: becomes the exec and req conventions' declarations; page can go. |
| `base/call-help.md`, `call-detail.md` | Every level answers `help`; the help line format. | Partly: the format derives from `usage`+`help`; "every level answers help" stays a rule. |
| `base/req/main*.md`, `req/impl.md` | Wire protocol: frames, sock, `.in/.out`, 125. | No: protocol prose. |
| `base/req/later*.md` | "Program to run later" form `<target> [argv…]`. | As a named type, maybe. |
| `base/req/callable.md`, `req/top.md` | Built on the iface layout comparison; mention `.iface`. | Retire or rewrite. |
| `base/iface/readme.md`, `main.md`, `main-detail.md` | The five judging methods, `layout` keys. `check/` already removed 12-19 (`a95552826`). | Retire; layout comparison kept only as a borrowable implementation. |
| `base/cost.md`, `cmd/cost.md` | `.cost` keyed like `.decl`; falls back to an entry's `cost`. | Table form largely duplicates `cost` fields; program form stays. |
| `base/ext/*` (`main`, `aspect`, `as`) | `ext ls/add/rm` on every level; domain "four points" when carried. | Words: yes (a shared convention). Recording and order of operations: prose. |
| `base/cmd/*` (`main`, `help`, `which`, `shell`, `req`) | How the `aos` command behaves. | No (tool behaviour), except `aos`'s own word list. |
| `base/home/*` | Install layout; `$AOS_HOME/iface/` = installed spec tree; `AOS_IFACE_DEFS`. | No. Note the name clash with retired `.iface`. |
| `agent/main/ctl.md`, `proc/main.md` | `ctl stop`, `state`; agent `ctl pause/resume/cancel/retry` + exits. | **Yes** (words, args, exits); lifecycle rules stay prose. |
| `agent/mail/*` | Letter JSON keys, six statuses, `send/ls/show/rm`, delivery by `.exec put`. | **Yes** for words + letter schema + status enum; delivery and "gone after reading" stay prose. |
| `agent/timer/*` | `timer add/rm/ls`, `--missed`. | Words yes; missed-run and restart policy prose. |
| `proc/hook/main.md`, `agent/hook.md` | `hook <event> add/rm/ls`, event JSON, event list. | Words yes; event list as an enum/type; blocking semantics prose. |
| `agent/tools-call/main.md`, `llm/tooldef.md` | tool call signature; tooldef `name/description/inputSchema`. | Yes; already mapped in `decl-detail.md`. |
| `proc/kernel/*`, `llm/kernel/*`, `other/peer/*` | Command surfaces mixed with lifecycle, queue, stub models. | Surfaces yes; the rest prose. |
| `spec/writing.md`, `structure*.md`, `spec/.exec` | How spec pages are written; `structure-run.md` still lists `.iface`. | No; but the `.iface` lines need cleaning, and "a `.decl` per spec folder" would change the structure rules. |

### 3c. Contradictions to know about
1. Seven ops in `base/main.md` vs "bottom is read/write/exec" in the direction (see §6).
2. `.iface` is retired, but `base/readme.md`, `index.md`, `main.md` ("Interface"), `call.md` (checker row), `req/callable.md`, `req/top.md`, `spec/structure-run.md`, `spec/readme.md` and `spec/.exec` still point at it.
3. "iface" means two other things that are not retired: the installed spec tree `$AOS_HOME/iface/` (with `AOS_IFACE_DEFS`), and p9ft's `--view NAME=IFACE`.
4. `decl.md` says a declaration "does not point to anything" and is unverified, but the direction wants include and interface addresses, and `--check` does verify against help.
5. Two files with the same key void both (`load`): this conflicts with include, where an included convention and X's own entry may name the same key.
6. One `decl` integer per file: no place for "this interface, this version".
7. `.cost` vs entry `cost`, `.aosm`/`meta.json` `"mapping"` vs `.decl`: three per-object pointer/claim files overlap.

## 4. Code reality

- **No `.decl` file is checked into the repo.** All are generated. Real samples are on the live machine (read only): `~/aos/home/src/<S>/.decl` (one file per source folder) and `X/.decl/{x,kernel,agent,eca}.json` under `~/aos/run`. Do not write there.
- Smallest real one (`~/aos/home/src/kernel/.decl`):
  `{"decl": 1, "from": "kernel", "calls": {"exec": {"help": "what kernel exec runs: aos req <a kernel> kernel exec <this folder>; then ask the proc: aos help <its root> kernel"}}}`
- Typical running-proc file (`x.json`): only `req` keys with `help`+`usage`: `req ext`, `req ext ls|add|rm`, `req state`, `req status`, `req log`, `req ctl`. A domain file mixes sides: `req eca open` and `exec eca open` (`"needs": ["tty"]`). Only `req agent say` in `agent.json` uses typed `args` (`name/flag/type/many/dashdash`), `stdin`, `stdout`, `changes`.
- Conventions are **implied by repeated rows**: `req ext ls|add|rm` is copied into every level by `proto9/lib/proc/proclib.py` and `extdom.HELP`. There is no way to say "I implement ext" or "I implement req".
- Parser: `proto9/lib/base/aosdecl.py` (only one). Sides hard-coded `SIDES = ('exec','req')`; keys with any other first word are dropped. `from`, `version`, `spec` are never read. Duplicate key across files voids both. Tool folders: `tool_entry` synthesises an `exec` entry from `tooldef.json`.
- Writer: `proto9/lib/base/aosdeclw.py`. Entries are **derived from help rows** (`rows_to_calls`), split per carried domain, written temp-then-rename. Used by `proclib.py`, `proto9/lib/proc/kernel/kernel`, `proto9/lib/llm/kernel/llm-kernel`, `proto9/lib/webchat/webchat`, `proto9/lib/agent/agentdecl.py`. Install: `proto9/install/decl-src` (exec side only).
- So today **help is the source and `.decl` is derived**; a `.h`-style authoritative `.decl` reverses this. `aos help` already reads `.decl` when X takes no requests (`proto9/lib/base/cmd/aoshelpobj.py`).
- `aos decl` / `--check`: `proto9/lib/base/cmd/aosdeclcmd.py`, `aosdeclcheck.py` (compares usage/help text only; ignores typed fields). `aos call` / `aos which`: `aoscall.py`, `aoswhich.py` (decl first, files as fallback; ignore `needs`). `aos cost`: `aoscost.py`.
- Metatable: `proto9/lib/base/aosmt.py`: `OPS` = seven ops, but `KEYS` actually read are only `.exec .ls .sock .cost .decl`; `.read/.write/.stat/.create/.remove/.wstat` overrides are named in the spec but not read.
- Agent tools: `proto9/tool/base/aos_decl/`, `aos_call`; logic `proto9/tool/lib/aostool/decl.py` shells out to `aos decl`.
- p9ft mount (`proto9/tool/p9ft/tree.py`, `disk.py`): `.decl` is a hidden link (found by name, not listed); p9ft does not parse it. Its "interface" fit is registration in `meta.json "ext"` or folder existence: a layout-like check, not `.iface`.
- `.iface` removal in code: one string in `proto9/lib/base/req/layout-check` (an allow-list). No `.iface` file exists anywhere. The real work is in the spec pages listed in §3c.2.

## 5. Progress entries

- `wf/progress/user-talk.json` → `decl-as-header` (open): next step is to lay out the plan (spec slimming, how `.decl` writes include and versions, `.iface` retirement) and show it to the user before any work. **Round 3 feeds this.**
- `wf/progress/doing-spec.json` → `call-abi-rest`: type-filling of `.decl` entries done for agent say, mail send, status only; other domains pending; `aos decl --check` not re-run on the live tree since reinstall.
- `wf/progress/later.json` → `ideas-after-1216` items 11–12: 「添加portable這個規範。」 「要做updatable規範，跟portable類似。」 Portable is now "a mark"; updatable has no ruling.
- `wf/progress/user-talk.json` → `p9-talk-later`: tooldef.json vs `X tooldef` (X wins, not yet in spec).

## 6. Questions for round 3

Work these out under the rulings. Where a precedent settles a point, decide it and say so in one line. Bring back to the user only the few real direction calls, each with options and consequences. Think in whole interfaces (decl + program + spec), not functions.

1. **The shape of a v1 `.decl`.** Write it out. What top-level keys does it have, and how does it express:
   - the base ops, given the ruling "plan9 ops, no walk" while the direction says the bottom is read/write/exec and `base/main.md` lists seven (stat, read, write, create, remove, wstat, exec): which of these a `.decl` names, and how overriding one shows;
   - exec entries (the user: exec is 「aos inst那套」) and req entries, keeping today's `calls` keys working;
   - include of another interface (= claim), including what happens to a key that both the included interface and X's own entries declare (today's "same key voids both");
   - the interface's name and version, given "new meaning = the whole interface under a new name/version";
   - the portable mark and the optional second mark (which exec, called how);
   - an address that points into a json piece, and how a claimer says it supports that;
   - whether anything beyond calls is needed in v1 (types such as the mail letter schema or the hook event list; constants), keeping it 「小巧簡潔，如同C .h」.
2. **A convention as its own interface.** Write `req` as a whole interface: its `.decl`, its page of meaning, and its program (if any). Then do the same, briefly, for at least two of ctl, help, ext, mail. Show how an object that includes `req` looks, and how a convention that stacks on another (e.g. mail on req) includes it. Where do these interfaces live and how are they addressed?
3. **Spec slimming.** Using §3b, which pages become "`.decl` + a short page of meaning", which stay prose, which go. What does a spec folder look like afterwards (the `.h` / program / readme split he agreed to)? Pick the first trial (12-18 suggested timer or the llm kernel) and show its before/after.
4. **`.iface` retirement.** What replaces each thing `.iface` did (claiming, checking, layout comparison), and what happens to `base/iface/`, `req/callable.md`, `req/top.md`, the `.iface` lines in `spec/`, and the word "iface" in `$AOS_HOME/iface/` and p9ft?
5. **Source of truth.** Today help rows generate `.decl`. With a `.h`-style `.decl`, which way round should it go for running procs, install-time sources and tool folders, and what does `aos decl --check` become (the "linker" of an include)?
6. **A small migration path.** Steps in order, each small enough to try and to undo: e.g. format change, first convention interface, first slimmed spec folder, `.iface` clean-up, generators. Note what breaks between steps and what stays compatible with today's `{"decl": 1, "calls": …}`.

Out of scope this round: `$lua` and other directives, walk, per-function renaming schemes, conformance testing inside the interface, updatable (unless it falls out for free).
