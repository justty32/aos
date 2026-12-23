This file lists the program-structure rules in force for the repo's Python code and which of them a program already checks (part 1 of 2; state, tools, tests and dangers are in python-structure-2.md).

# Rules

Paths: `I` = proto9/spec/impl/main.md, `P` = proto9/spec/impl/py/main.md, `O` = py/os.md, `S` = proto9/spec/spec/structure-impl.md, `C` = wf/workflows/common/conventions/01-程式碼慣例.md (conventions.md is only an index), `T` = wf/STRUCTURE/02-結構整理原則.md. All `path:line` from the working tree (uncommitted changes exist).
"Now": mechanical check today. "Check/make": could a program check (c) or produce (g) it; "part" = only a proxy.

| Rule | Where | Now | Check/make |
|---|---|---|---|
| One folder per program, with entries, modules, README | I:11 | no | c, g |
| `lib/<path>` mirrors `spec/<path>` | I:13 | no | c, g |
| Entry only reads argv/stdin/env, calls modules, prints, returns code | I:15 | no | part |
| One module, one job (first-line sentence without "and") | I:19 | no | part |
| Layers one way; nothing imports an entry; no import cycle; host names no plug | I:23 | no (2 cycles exist, both via late/re-export import) | c (needs a layer map); g |
| Shared logic in one place, no copy | I:27 | no | part |
| Plan file, job, dependencies before writing; sentence = first line | I:31 | no | g (the source text itself) |
| Code file ≤900 lines and ≤24 KB | I:37, T:9 | end-check (changed files only) | c, g (split point needs judgement) |
| Line ≤200 chars | I:41 | end-check | c, g |
| Split by job; update callers; no copy left | I:45 | no | part; g |
| Docs beside code: size by reader (4/8 KB, agents 3x) | I:51, T:7 | end-check | c |
| Lowercase family-prefix file names; commands `aos-*`; env `AOS_*` | I:57 | no (installer refuses duplicate/ non-`aos` bin names) | c, g |
| Code names use the spec's words | I:64 | no | part |
| Exit 0 = success; each code a named constant once | I:70 | tests, per program | c part |
| Errors in English: what, value, what to do | I:74 | tests only | part |
| All output English | I:84 | no | c part |
| Validate at entry before changing anything; expected failures no traceback; no silent fallback | I:88-105 | tests, per program | part |
| Never print possible secrets | I:100 | tests, per case | part |
| Replace files by temp+rename; never write into install | I:106, I:110 | p-pycache.sh (cache only) | c part, g (helper) |
| Stdlib first; MIT-compatible deps listed in README | I:116 | no | c, g |
| Run one good and one failing call; spec checker | I:122 | no (end-check runs spec checker on spec files only) | c |
| First line says what the file is | I:128 | end-check, added files, non-empty only; codemap reads it | c part, g |
| Comments say why, cite rules by heading | I:132 | no | part (citations checkable) |
| Entry: no suffix, executable, `#!/usr/bin/env python3`; module `[a-z0-9]+.py`, shared prefix | P:11 | no (names with `_` exist: eca_claude_compact.py, aos_*) | c, g |
| Entry adds realpath folder to sys.path, or walks up to base/aos_path.py | P:15 | only indirectly (tests fail) | c, g (boilerplate) |
| `main(argv)` returns code; `sys.exit` only under `__main__` | P:25 | no (58 of 85 no-suffix entries have `def main(`) | c, g |
| Import has no side effects | P:39 | no (aos_path sets sys.path on import by design) | c (AST), g |
| Family may be a package, entry outside | P:43 | no | c |
| Machine python3, no venv/pip | P:49 | install-end compileall | c |
| No `import *`, except re-export modules | P:53 | no (5 files use it) | c, g |
| Module picks `(value, why)` or own exception, says so in docstring | P:59 | no | part |
| No bare except / blanket Exception | P:68 | no | c |
| Request handlers never sys.exit (argparse) | P:72 | no | c part |
| Subprocess by argv list, no shell=True, check code, timeout | P:78 | no | c |
| UTF-8 declared; os.replace in same folder | P:82, P:86 | no | c, g |
| PEP 8 names | P:92 | no | c |
| Docstring contract on cross-module functions | P:96 | no | c (presence), g |
| Named constants with unit/reason | P:100 | no | part |
| py_compile every changed file | P:108 | install-end compiles lib | c |
| OS-specific code in one module per family | O:11 | no | c (grep `os.name`) |
| Spec holds only what all implementations share; choices go in impl.md, last, "Implementation" group | S:9, S:30 | spec checker (links, contents, skeleton), not the content split | part |
| Each open choice in impl.md: who may change, default, where seen | S:44 | no | c part, g |
| fork→exec only async-signal-safe (C++); persisted format change → note | C:11, C:13 | no | no / part |
| Names, paths, proc ids are overridable defaults, never constants | C:15 | no | c part, g |
| New/changed field or enum: update all readers in the same commit | C:12 | no | c if the schema is in the source; g |
| Every program has English `--help`; no args = ArgumentsBad (proto8-era) | C:22 | no | c |
| First-line sentence for new files; commit via commit-request | AGENTS.md:40 | end-check; commit-request | c, g |
| Script first-line/README file tables kept current | I:130; end_check_rules.py check_readmes | end-check (add/delete only, if README already names ≥2 siblings) | c, g |

wf/STRUCTURE 01, 03, 04 hold document/workflow layout rules only; none governs program structure. tree-check and repo-check inspect a live tree / repo state, not code (repo-check flags oversize md).

Existing narrow structural tests: proto9/test/eca/screen-seam.sh (grep: only ecascreen.py may call tmux), test/misc/p-pycache.sh.

## Not read / unsure

- proto9/spec/impl/std/limit/* (behaviour defaults, not code structure), impl/cpp/* (C++), and proto8 C-52..C-56 cited by conventions were not read.
- "Now = no" means no checker was found in end-check, spec checker, installer or the tests scanned; individual harnesses may assert a rule for one program.
