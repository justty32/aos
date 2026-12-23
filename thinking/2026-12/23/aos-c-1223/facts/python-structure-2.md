This file records the current state of the repo's Python code, the existing code-reading tools, the tests, and the ways a mechanical reshaping can break things (part 2 of 2).

# 2. State (working tree, 12-23; `.py` or python shebang)

| Area | files | lines | KB | >80% of 900 lines/24 KB | over | lines >200 |
|---|---|---|---|---|---|---|
| proto9/lib | 281 | 40124 | 1952 | 4: watchact.py 24489 B, kernlib.py 23847, agentcompact.py 22331, attention_fwd.py 20399 | 0 | 1 |
| proto9/tool | 74 | 8960 | 422 | 2: peer-setup 23580 B, aos_blueprint.py 21826 | 0 | 9 |
| proto9/src | 0 (sh `.exec` + json) | - | - | - | - | - |
| wf/tools | 59 | 8794 | 373 | 1: aos_refs_scan.py 24407 B | 0 | 0 |

Also 10 in test, 36 in spec. Bytes bind, not lines.

Forms: lib 236 modules (no shebang, 0644), 42 entries (no suffix, 0755, shebang), 3 `.py` with shebang; tool 28 entries + 46 modules; wf/tools 15 no-suffix entries, 19 `.py` with shebang (1 executable).

Imports (lib+tool+wf/tools): 96 `sys.path.insert` + 2 slice assignments; 610 same-folder imports of own modules, 432 cross-folder, 68 inside functions/blocks. No duplicate module names (except `__init__`): one flat namespace in practice. proto9/lib/base/aos_path.py: `DIRS` (all module folders, prepended to sys.path), `PROGS` (program name → folder, for programs run or written down); 69 files mention aos_path; "Moving a file is changing its row here". `aos_tool` (tool/lib) is a real package. Family prefixes: kern*, eca*, ecak* (eca/kernel), ecasteps*, agent*, aos_*, wc* (webchat AND agent/wca's wcllm*). Cycles: ecalib↔ecascreen, ecastepsbash↔ecastepsgit. `import *`: aos_lib.py, aos_caller.py, aos_tool/index.py, mdpath.py, wf/tools/scratch. Re-exports keep old names alive after splits (ecalib.py:94-96 "callers still reach them as ecalib.<name>").

Entry vs module: entry = name, mode bits, shebang, path setup, `main(argv)`; installer finds it by basename: proto9/install/install-bin:104 lists names, `find lib -name $c` must hit exactly one, links `bin/aos-<c>`.

## Three programs: what must agree

Small, codemap (349 lines): wf/tools/{codemap,codemap_scan.py,codemap_render.py}; AGENTS.md (tools list, L29), wf/agents-history.md; wf/ws/{impl,keep,main}/{README.md,map.md} (map header names the command). No tests or spec.

Middle, webchat (7 files, 1338 lines): proto9/lib/webchat/{webchat,wcbase,wcconf,wcpage,wcreload,wcsend,wcsession}.py + README.md; lib/README.md; lib/base/aos_path.py (DIRS); lib/agent/wca/* (imports wcbase); install/install-bin:6; install/handbook/{webchat,wca,readme,proc}.md; install/docs/01, 04 (+zh-TW); spec/webchat/{readme,main*,hook,optional}.md and decl.json (no impl.md), spec/agent/wca/impl.md; test/base/webchat-http.sh (listed in test/run), test/misc/p-webchat.sh (loads `webchat` by SourceFileLoader, sets module state), p-pycache.sh, p-empty-words.sh, base/fixes.sh, audit-tails.sh, llm/help.sh; test/fit/{tree-webchat.sh,kinds-webchat.tsv}.

Large, proc/kernel (14 files, 2777 lines): lib/proc/kernel/{kernel,aos-boot,aos-shutdown,kern{calls,clean,env,exec,fd,lib,old,rename,reg,srv,top}.py,README.md}; importers/namers: lib/agent/{agent.py,agentbase*.py,agentcalls,agentextkern,agenthelp,agent_state,agent-src}, agent/eca/agentecaopen, agent/fork/aos-fork, agent/mail/mailput, base/{aos_path,aos_log,req/aos_wire,spec/aos_spec}, llm/kernel/llmkhost, proc/{proclib,procown,ns/*}; src/kernel/{.exec,meta.json} (`$AOS_HOME/lib/proc/kernel/kernel` as a string); install/{install,install-bin}, handbook/{kernel,kernel-agent,proc,home}.md; spec/proc/kernel/* (decl.json, test/, impl.md; readme.md:38 names the folder), spec/impl/py/main.md:13 cites kern* as example; tool/blueprint/aos_blueprint.py, tool/p9ft/{aos-mount,disk.py}; test/base/{kernel-race.sh,.py}, fit/{tree,kinds,tests}-*kernel*, misc/p-kernel-args.sh, p-pycache.sh, mail/pointer.sh; wf/tools/{aos-mv,aos_mv_checks.py} (import kernreg, kernold, kernexec, kernenv from the install).

(lib/agent/eca, for scale: 80 files, 10414 lines.)

# 3. Existing tools (code → structure)

- wf/tools/codemap (+_scan, _render): per file size, first sentence (leading comment/docstring, codemap_scan.sentence), top-level def/class:line via `ast` (regex for sh/lua), folder tree; writes a byte-budgeted markdown map. No imports, signatures or constants. Closest seed for reverse extraction.
- wf/tools/end-check: the checks in part 1. No Python AST.
- wf/tools/aos-refs: finds every place naming a proc path, rewrites links/llm lines. aos-mv (+aos_mv_checks.py): moves a live proc; `--dry` prints a sh script. Both act on runtime trees, not code.
- proto9/spec/spec/.exec (speccheck/specread/specsame): parses spec md (headings, links, contents); gives the spec side of the lib↔spec mirror.
- decl files + proto9/test/decl/checker/decl-check: executable requirements on a running object.
- proto9/lib/base/req/layout-check is installed; not read. No code generator or AST-rewriting tool found.

# 4. Verification

- `proto9/test/run <home> [--work DIR] [--only NAME...] [--verbose]`: home = installed scratch copy under ~/aos/scratch/; HARNESSES list in the script (47); ns-* need bwrap; 1800 s cap each. test/misc/p-*.sh (43) run via `audit-misc`, single part `p-<area>.sh <home> <work>`. wf/tools/test_*.py are unittest files, run alone, not in test/run.
- Duration: no exact figure found. Notes: ~4100-4200 checks; rerunning slow fit cells adds 4-6 min; a remote full-suite round trip is ~30 min (aos-teams/08).
- Baseline is not clean: thinking notes record loaded-machine timeouts and 29 known fit failures, so compare old vs new failures, ideally sequentially.
- No coverage tool. Small program with most dedicated tests: blueprint (6 files, 1577 lines; test/base/blueprint-{cli (28 checks, exact plan output), tree (63 checks), link}.sh, no kernel needed for cli/link). webchat: fit, webchat-http, p-webchat. wf tools: aos-refs/aos-mv (test/tidy). kernel: widest (decl, fit, race tests; 175 test files mention it). codemap: none.
- Proof of equality available: the harnesses (black box, run on old and new homes; AGENTS.md mentions `--base`, but test/run's argparse has no such option); decl-check `--test`; per-function `ast.dump` comparison and import-graph comparison (stdlib, not present as a tool); CLI stdout/exit diff of `--help`/`help`. AST equality misses moved module globals, patch targets and `__file__` meaning.

# 5. Dangers

- `__file__`/realpath: 48 lib, 31 tool, 27 wf files; moving changes the base (wf/workflows/refactor/moving-things.md §2).
- Flat sys.path: duplicate module names shadow silently; DIRS order matters; a new folder missing from DIRS/PROGS fails only at run time.
- Exec by path/name: src/*/.exec and meta.json hold `$AOS_HOME/lib/...` strings, registries keep `$AOS_HOME/<rest>` (home_fold), ecaclaudehook.py is run by path (PROGS), installer finds entries by unique basename, install copy lists (p9ft, peer: `*.py` + named programs, chmod 755).
- Mode bits and shebang: end-check treats a suffixless file as code only if executable with `#!`; codemap picks language from shebang; line 2 is the first-line sentence.
- Tests reach inside: SourceFileLoader on entries (webchat, peer-setup, llm-setup, tree-draw, p9ft) and monkeypatching of module attributes (`aos_caller.exec_target = aos_lib.exec_target`, `wcpage.CONN_IDLE`, `setup.aos`, `td.aos`, `a.llm_call`); moving a function to another module makes a patch silently miss.
- Import-time order: aos_path must be imported first; importing it stops .pyc writes; eca has bottom-of-file imports to break cycles.
- Names in prose: README module lists, handbook, spec impl.md, `file:line` citations, zh-TW copies.
- Replacing an installed home is stop → move → reinstall (AGENTS.md:53).
- Other lines edit the same tree (many uncommitted files): whole-file regeneration can collide.

## Not read / unsure

- Most function bodies, aos-mv past its head, aos_refs_*, layout-check, installer scripts in full.
- Reference lists are from git grep on names (thinking/, proto8/, wf/progress excluded); some hits may be prose, some missed.
- Counts include uncommitted edits. test/fit tables for kernel coverage were not counted per program.
