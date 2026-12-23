This file records what git history shows about mechanical work in proto9/ and wf/ that was repeated by hand and might be taken over by a translator.

Base: 5,042 non-merge commits touch proto9/ or wf/ (2026-08-15..12-23). "Since 12-04" = the proto9 era. Title or message counts are noisy and marked "msg".

## Ranking (by repeat count and how far rules could do it)

| # | Class | Count since 12-04 | Rule-computable? | Checker |
|---|---|---|---|---|
| 1 | Rename or move, then fix every reference | 47 commits with renames, 1,537 rename entries | Mostly, given an old→new map | test/run old vs new home; import probes |
| 2 | Split a file for the size cap (re-export, README row) | 29 commits move code into 97 new files (diff test) | The move yes; where to cut no | end-check; test/run; byte comparison |
| 3 | Repeated program boilerplate | 413 Python files: 79 `def main`, 90 insert `sys.path` | Yes for the frame | test/run; p-kernel-args, p-empty-words |
| 4 | Keep parallel files in step (README tables, install lists, spec/impl/decl) | 74 of 98 code-adding commits also touch a README; 73 touch install scripts | Lists yes; prose no | end-check (README tables, spec checker); decl-check |
| 5 | One-class defect fixes (empty/dash word, stdin, long socket path) | a few commits each | Yes, as argument types or one helper | p-empty-words, p-harness-stdin, p-orphan |

## 1. Rename and reference fix-up
`git log --no-merges --since=2026-12-04 -M --diff-filter=R --name-status -- proto9 wf`. All time: 99 commits, 3,347 entries, 2,753 pure R100. Much of this is bulk archiving. String-only renames with no file move are missed.
- 4cc4f5ec8 (12-22): `aosxxx` → `aos_xxx`, 28 base modules plus 2 packages; imports, path strings, install, spec, tests; 265 files.
- cf850ca3a (12-22): "iface" → "spec": dir, env var, module, handbook; 54 files.
- fff4b4048 (12-16): spec-new → spec, 180 files.
- Also 38abfa712 (`aos-` prefix on bin commands), 0948f90a5 (command `hu` removed).

Judgement in the two diffs opened: compatibility shims (sys.modules alias, `iface -> spec` link, old env var fallback), leaving history untouched, keeping look-alike strings (`ifacekind`), listing follow-ups for other repos. All can be written as per-rename settings. Partial tools exist: wf/tools/aos-refs, aos-mv, fix_moved_links.py.

## 2. Size splits
- Title search `拆檔|拆成|拆出|超過上限|超過大小|24 ?KB|900 行|壓回` since 12-04: 71 commits (msg; some are not splits). With a new file and another file losing ≥20 lines: 38 (318 new files, mostly docs; only 14 add code, because a title often omits the split).
- Moved-line test (new code file, ≥50% of its added lines removed elsewhere in the same commit): 97 files in 29 commits, 5,853 of 6,736 lines moved. This includes consolidation and relocation, not only splits. 12-19 and 12-20 hold 73 of the 97.
- a3e862a2d: agenthelp.py 17.7 KB → 5 files; class and module names kept; compared over 182 help calls with zero differences.
- 1d9bbf45e: install 13.9 KB → 4 files, sourced by one shell; two installs diffed.
- 0ae1c48b3: kernns.py → 4 files. 7f320a1bc: commit_queue.py, 914 lines → several.
- fc13e13fa: one helper change forced about 10 splits of files it touched.

Judgement: which names belong together ("split by job"), new module names, header sentences. Rules could do the move, imports, re-export and README rows once told the grouping. Splitting predates proto9 (e7a4e818b 08-24, 62da122ac 09-24).

## 3. Boilerplate
AST scan over tracked Python in proto9/{lib,tool,src} and wf/tools: 413 files, 57,513 lines.
Files/sites: os.environ 101/189; json.dump(s) 125/243; sys.path.insert 90/96; sys.argv 61/109; Popen/run 59/85; sys.exit(N) 46/88; stderr print 44/93; os.replace/rename 36/43; argparse 14/14; flock 11/15; signal 11/19; AF_UNIX 8/10.
Exact-duplicate function bodies (AST dump >250 chars): only 22 groups, 46 functions, 24 redundant. Examples:
- proto9/lib/proc/kernel/aos-boot:41,45,50 = aos-shutdown:40,44,49 (say, die, home_check)
- proto9/tool/llm/llm-setup:60,72 = proto9/tool/peer/peer-setup:61,73
- proto9/lib/agent/eca/kernel/eca-kernel:33,36 = proto9/lib/llm/kernel/llm-kernel:37,41
Near-identical by name: `die/fail/warn/usage/bad` 25 defs (grep); `die` in aos-boot:45 and tool/p9ft/aos-mount:41 differ only by stream; `read_json` 8 defs; JSON/file writers 9.
Much was already merged by hand: fc13e13fa (12-20, file write and JSON into aos_file.py, 23 sites in 18 files, stated exceptions), cebec6245 (UTC time string, 12 sites). Judgement there: which variants differ on purpose (0600, O_EXCL, follow links, indent).

## 4. Parallel things
- README tables: of 98 commits adding code under proto9 or wf/tools (453 files), 74 also touched a README. Whether the other 24 needed to was not checked.
- Install scripts: 73 commits, 37 changing ≤8 lines (likely list edits; not opened).
- proto9/spec: 244 commits, 18 touching decl.json. All time, since it began: 57 touch spec main and impl together (from 12-16); 147 touch code and spec (from 12-12).
- spec ↔ spec-zh: 77 commits (12-16..12-20), now handled by wf/tools/spec-zh (LLM translator, outside the repo).
- d77c0da0d: timer help now printed from decl.json, a source → output step already taken.
- wf/ws/*/map.md: generated by wf/tools/codemap; only 8 commits ever touched it. Not hand work.

## 5. Defect classes
- Empty or dash word taken as path or name: 7eb38b974 (about 10 programs), 80fad9aaa, 5a035ffea, 2f9a5d076, 631308196 (unset $TMPDIR). All but the last on 12-23. Each fix is 2–3 lines per argument. Judgement: which arguments are names, the exit code, the wording.
- stdin never ends: b578c0dd3 (one line in the test harness). Message search finds 6 all time.
- Socket path over 107 bytes: 23f22c6e5, 23f6c15d3 (swap raw connect for `unix_addr`); 2e8eb6736 (11-12) shows it is older.
Title searches give larger, unreliable numbers since 12-04: timeout/hang 85, leftover process 82, bad JSON 36, lock/race 26. They are not classes.

## Not read / unsure
- About a dozen commits were opened (message, stat, parts of the diff); other hashes are glossed from titles or stats.
- Counts in row 3 are code sites, not repeated commits. Near-duplicates beyond exact AST equality and shell scripts' boilerplate were not scanned.
- 8 KB doc splits were not counted separately; the caps changed (396f1a78d, 12-20), so older splits used other limits.
- "Usage text vs README" and first-line descriptions: not measured.
- proto8 only sampled by title. thinking/ left to the other agent. No programs or tests were run.
