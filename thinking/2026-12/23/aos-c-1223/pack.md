Fact pack for aos-c-1223, stage 1: his words on aos-C, the window's readings (marked), what exists today and what the road of this repo shows; facts and pointers only, for the three designers.

# Pack

← [README](README.md)

Collected by reading, 12-23 noon, from the working tree (other lines are editing kernel and eca files). No aos program was run. Fact sheets: [road-git](facts/road-git.md) (git history), [road-notes](facts/road-notes.md) (written notes), [python-structure](facts/python-structure.md) (rules) and [-2](facts/python-structure-2.md) (state, tools, tests, dangers), [machinery](facts/machinery.md) (decl, exec, blueprint, costs, calls, his pseudo-code token by token), [trials](facts/trials.md).

## 1. His words

**Read the paragraphs themselves**, in `thinking/quotes/aos-原話/`: 758-762 (12-21, defines aos-C) in `第758段起.md`; 768 (same file), 769-773 (`第769段起.md`), 774-778 (`第774段起.md`), one phone call of 12-23, speech-to-text, errors left in. Doubtful words: `direction-1223/words.md`. The ones that carry most:

- 761: 「重點在於，最終要能夠轉換成指定的aos界面集合，(不管中間需要跨多少轉換器都可以，所以gcc也有很多種，並且可以串聯)」「若無法最終變成aos標準spec可以exec的，那就不是C。」「那五個基本結構，其實就是說說，不會有一個lint檢查器來嚴格檢查，就是想遵守就遵守，不遵守也沒差的可選項」
- 758: 「aos體系其實沒有一種固定的C語言，而是大家各自基於需求，去拼裝出自己的C語言」「你甚至可以隨口說，然後讓agent去弄好，也是可以」; the pseudo-code, then 「發現agent-alice的成本沒有定義轉換到money，于是跳錯誤...修好後AI幫我編譯成可以exec成proc的原始碼(資料夾或普通.py原始碼都可)」
- 774: 「先有一个能够完成任何任务的节点，那发现到说这个节点没办法完成之后，再回来让这个节点长出新的次节点」
- 777: 「我们就不打造一个固定的程序员，语法样板，就是我们改成用呃一个可以吃使用者随便写的文字的嗯 A 卷不是 A 卷网络」「他就帮你生成一个 AOS 程式」 (the window reads 程序员 as 程式語言, A 卷 as agent)

Said on alt's screen today, in this order, verbatim:

| | His words | The window's reading (alt's, not his) |
|---|---|---|
| a | 「派一條正規線去規劃aos C。」 | |
| b | 「用我早上說的那些」 | the call, 768-778 |
| c | 「選題：就用repo-aos這邊的開發吧。你回看這一路，看看有啥需要弄得就拿出來試試看。比如python code的程式架構這塊，也就是python meta programming compiler」 | plan and first try on this repo's own development; the Python structure rules as source text; CSV and blueprint trials are evidence only |
| d | 「一個從單一agent長出來的多agent網路，也就是編譯氣。」 (編譯器) | not a program written up front: one agent does all of it, then grows into a tree, outward contract kept |
| e | 「考慮到使用者要review，考慮到AI的金錢消耗，考慮到運作時間」 | readings a decider looks at, no fixed score or priority |
| f | 「考慮到code clean」 | the same: a reading |
| g | 「考慮到正確率」 | the same; a range; the exam is the existing tests, which the compiler may not change |
| h | 「還有如何用文字去表現他的狀況。」 | the compiler's state as text, for people and agents, like looking with ls and cat |
| i | 「包括他編譯出來後變成aos樹」 | the output tree's state too, and the link from a node back to its source lines |
| j | 「還有aos樹逆反變回文字」 | decompile: a tree, also one changed since, back to source text |
| k | 「不一定要城市語法，也可以是敘述」 (程式語法) | both texts may be prose; no fixed syntax; compare trees, not texts |
| l | 「以介面為重點。」 (said while the drafts were being written) | interfaces are the spine: target, node contract, inside the network, both directions, readings and state; implementations stay open |

What binds today: `direction-1223/rulings.md` (his seven rulings), `unfix-1223/agreed.md`, `wf/workflows/dispatch/aos-teams/11-問他之前.md` (the four bins).

## 2. What exists

- **Blueprint** (machinery C): Python text to tree. `show`, `build` (checks all first; adds what is missing; reports `differs`, never changes), `destroy`, `read` (tree back to text). `read` prints target, cwd, env names, ext changes, nesting. It does not give back `ref`, `src()` changes, goals, mail, timers, env values, or a changed llm line (a comment says so); procs from `kernel add` and stopped kernels become comments. A plain program, 170 lines. Nothing links a node to the lines that made it.
- **Judging "fits a spec"** (A): decl files, run by an internal test tool; exit codes only; any executable check. No reverse search (all instances of a definition). `spec/claim/function.md` already has words for a call as a function: `takes`, `returns`, `touches`, `spent`, as a claim; nothing enforces it.
- **Quantities** (D): cost types with conversion exist; money has no price source; unknown is `null`, never zero; snapshots carry `at`. Nothing reads a claimed cost.
- **Calls** (E): `agent ask` returns text only; usage is in the llm ledger by caller. No per-call record in proto9; the CSV trial made its own JSON line per call.
- **His pseudo-code** (F): only `.req.exec` and the source folder exist as such; `instance()`, the comparison, names for definitions and `system=` on exec are missing.

## 3. The road

Two surveys, two rankings (they weigh differently; argue).

| Work | Git (since 12-04) | Judgement left | Checked by |
|---|---|---|---|
| Rename, move, fix references | 47 commits, 1,537 entries (much is bulk archiving) | shims, what to leave alone | full tests, old against new; tools exist |
| Split a file at the size cap | 29 commits, 97 new code files | where to cut, names | end-check, tests, byte comparison |
| Program frame and entry handling (argv, stdin, help, exit codes) | 413 files, 90 insert `sys.path`; 24 places hand-roll argument parsing; 30 findings in review-1223, several of this class | what each call means | tests, `p-empty-words`, `p-kernel-args` |
| Files that must agree (README rows, install lists, `aos_path`, decl, impl.md) | 74 of 98 code-adding commits touch a README, 73 touch install | prose | end-check in part |
| Spec rule to executable check | about 20 lines of work | what is testable | decl-check |

- About 45 structure rules; a program checks few of them today (size, width, first line, README rows, compile at install). Not checked: one-way layers (2 import cycles), entry shape, bare except, timeouts.
- No code generator or AST rewriting found. `wf/tools/codemap` reads code into a map (sizes, first sentences, top-level names): the nearest thing to "code back to text".
- Only 24 exact-duplicate functions remain: much was merged by hand on 12-20. No file is over the cap; 7 are above 80%.
- Best small test beds: `tool/blueprint` (6 files, 1,577 lines; `blueprint-cli.sh` 28 checks with exact output, `blueprint-tree.sh` 63) and `lib/webchat` (7 files, 1,338 lines). codemap has no tests.
- Dangers: tests that patch module attributes, programs found by path or unique name, `__file__`, load order, other lines editing the same files.

## 4. Numbers from trials

CSV: luna, 8 runs, 6 passed (95% range 41-93%), 112,568 / 3,182 tokens, 38 s wall; one change each gave 7/8, too few to tell. Blueprint: 1 kernel, 2 procs, 7 model calls, reply at 23 s. Money was never measured. csv-decider-1223 (running): a decider is any program, one JSON in, one out; unknown is `null`; default on failure `hold`.
Duet's loose-text compiler: no report yet in its folder (looked 12:05). From alt's mail only, not verified: it handled "eca kernel missing, stop, add one line, go on" on a real aos; first round 69 cases, 52 passed, 24 of them by stopping or refusing, 3 by luck; some failures did wrong without saying; `if` not done.

## Not read

Most October and November notes; most function bodies; `spec/proc/ns`; csv-decider code; the tests were not run. `AGENTS.md` mentions `test/run --base`; the program has no such option (checked).
