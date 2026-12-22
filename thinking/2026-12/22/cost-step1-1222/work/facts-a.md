This report fact-checks resource-framework Step 1 against the current proto9 code and specs.

## 1. Spec checker

`proto9/spec/spec/.exec:82-96` calls `check_tree(target, rep)` and returns `EXIT_NOT if rep.reasons else EXIT_OK`. `proto9/spec/spec/speccheck.py:8-9,78-125`: `n.endswith('.md') and os.path.isfile(...)` selects pages. Sizes: 4096 bytes for readme, 8192 for others; oversize calls `rep.note`. UTF-8 required. `if not lines[0].strip() or lines[0][0] in '#←|-':` approximates the sentence rule. One `#` as first heading, no deeper than `####`, no numbered prose lists, an up-link except in the target readme, and existing local links at most one level away.

`speccheck.py:11-14,22-44`: `if not is_main and ENTRY not in names:` requires `readme.md`; `if is_main and ENTRY in names:` forbids it in `main/`. Directories and Markdown stems match `[a-z][a-z0-9]*(-[a-z0-9]+)*`; `RESERVED_DIRS = ('readme', 'index', 'usage')`; `if is_dir and name + '.md' in names:` forbids same-stem neighbors. No `main.md` requirement found. `hourly.md` passes naming; list it and follow page checks.

`speccheck.py:47-74`: `if at[0] != len(heads) - 1:` makes `## Contents` last among level-2 sections. The index can supply listings and needs a readme link. `items = [n for n in names if n not in (ENTRY, INDEX)]`; `if items and not at and INDEX not in names:` fails, as does `if name not in named:`. Link heads or backticked names count; link each `main/` child. No row format/count check found. `proto9/spec/spec/structure.md:39-45,91-95` says "Firm limits" and "one row for each item"; over ten rows move to the index.

`speccheck.py:29-40,63-71`: `stem = name if is_dir else name[:-3] if name.endswith('.md') else None`; `if stem is None: continue` exempts `type.json` and `samples.json` from naming. `if name.startswith('.'): continue` exempts `.scalar` and `.convert`. All four need listing; no JSON or mode check. `proto9/spec/spec/specread.py:60-80`: `FILE_FOLDERS = ('decl', 'test')`; `return not any(n.endswith('.md') for n in os.listdir(path))`. Walker takes `sorted(dirs + files)` after filtering `if not d.startswith('.') and not is_file_folder(os.path.join(folder, d))`. A Markdown-free `decl/` isn't checked or required in Contents. List it per `structure.md:93`. An immediate `.md` name makes it an ordinary spec folder.

## 2. Runnable files

`proto9/spec/spec/structure-run.md:13-17`: `.exec` is "The program of the folder's interface, when it is small"; large ones stay outside and `impl.md` names them. `.aosm` only when the program is elsewhere. Other files go "beside `.exec`"; use code names and list each with `.exec` in readme. Programs are master-tree only.

`proto9/spec/spec/writing-decl.md:15-23`: `decl/<page>.json` is "named after the page it checks"; executable name pattern not found. A `decl/` executable (or `decl` itself) is "run with no arguments ... and is always required". New specs use "a Python program when a check needs any logic", one per interface, one line per check; Bash for tiny checks. No executable helpers in `decl/`. See section 3 for env and time.

Shipped executable `decl/` example: not found in the `proto9/spec/` tree listing. `proto9/test/decl/check-build.sh:66-85` uses `chmod +x "$1"` to build fixture checks in `y-xdir/decl/`. Files: `a.json`, `b`, `bad`, `c.txt`, `d.json`, `sub/e.json`, `sub/f`, `sub/deeper/g`, `.hid`, `.hdir/h`. All of `b` (67-68,76):

```sh
#!/bin/sh
exit 0
```

## 3. Decl execution

`proto9/spec/base/decl.md:19-35,113-138`: `Y/decl Y/decl.json Y/.decl Y/.decl.json`, in order. Recursive walks sort by relative-path bytes: "`.json` files are decl files and other executable files are checks. Other files and names starting with `.` are skipped." `proto9/test/decl/checker/decl-check:37-61` confirms `if n.startswith("."): continue` inside the walk, not for `.decl` itself. `proto9/spec/base/decl-detail.md:13-26`: checks run in runner cwd; JSON never executes.

`decl.md:33-35,113-138`: "no arguments, stdin from `/dev/null` and its own process group". Caller env plus absolute `AOS_OBJ` (type folder) and `AOS_SPEC` (contract), then `AOS_DECL_CHECKER` (runner) and `AOS_DECL_BUSY` (`X<TAB>Y` chain); "No `envs` layer". "Each require and each executable check has 2000 ms"; timeout fails (TERM, 0.5 s grace, KILL if needed). "0 passes, anything else fails"; signal n gives 128+n. Output doesn't decide. `declrun.run([path], None, env, 2000)` (`decl-check:185-197`).

## 4. Fit

`proto9/test/fit/fit.sh:7-11`: `fit_setup`, `fit_tables`, `fit_cells "" 8 ""`; boots scratch, builds fixtures, crosses specs and objects eight at a time. `proto9/test/fit/fitlib.sh:64-67`: `"$DECL_CHECK" "$p" --spec "$SPEC/$s"` stores exit and report in `cells/IDX`. `proto9/test/fit/README.md:31-33,87-89`: add `tree-<subtree>.sh` ("`obj` plus `need` lines") and `kinds-<subtree>.tsv` (`spec<TAB>object` for expected fits).

**Executable-only specs aren't discovered.** `fitlib.sh:47-56` searches `-name decl.json -o -name .decl.json -o -regex '.*/\.?decl/[^/.][^/]*\.json'`; a row alone fails with "spec $s has no decl files". Lines 81-86 print `FAIL fit <spec> <obj>`, `want fits`/`want does not fit`, then indented checker output. An unlisted broken fixture passes as a negative control. `proto9/test/run:84-88` prints `FAIL ` by default; details in log or `--verbose`.

## 5. Tests

`proto9/test/README.md:48-52`: "sources `lib.sh`, calls `init <name> <home> <work>`, ends with `finish`; list it in `HARNESSES` in `run`." Document it in the README table. `proto9/test/run:7-18,77-84` passes home/work and registers `('audit-misc', 'misc/misc.sh')`. `proto9/test/misc/misc.sh:8-16` loops `for p in "$HERE"/p-*.sh`; parts need no separate registration and must match the count prefix.

`proto9/test/misc/p-attention.sh:1-40` verbatim. Line 85 runs `python3 -I "$W/t.py" "$H" "$W"`; lines 9-12 use installed `$H/lib` via `sys.path`.

```bash
#!/usr/bin/env bash
# p-attention.sh: checks a proxied ask stays open (rm, drop, expire, waiting, prune) and a broken standard.json does not lose a letter or spoken round.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init attention "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
trap 'rm -rf "$W/node"' EXIT
cat > "$W/t.py" <<'PY'
import io, json, os, sys, time
H, W = sys.argv[1], sys.argv[2]
for d in ('agent', 'agent/attention', 'base', 'llm', 'proc'):
    sys.path.insert(0, os.path.join(H, 'lib', d))
sys.path.insert(0, os.path.join(H, 'lib'))
import attention_core as C
import attention_store as S

class Host:
    def __init__(self, root):
        self.root = root; self.rows = {}; self.parked = set()
    def stopping(self): return True      # the sweep thread ends at once
    def mail_letter(self, n): return self.rows.get(n)
    def mail_unread(self): return []
    def mail_seen(self, n): pass
    def mail_read(self, n): return False
    def talk_round(self, ids): return [{'from': '/x/asker', 'text': 'please decide the thing'}]
    def parked_ids(self): return self.parked
    def req(self, *a): return 1, ''
    def mail_send(self, *a, **k): return None, 'no'

class Buf:
    s = ''
    def write(self, x): self.s += x

root = os.path.join(W, 'node'); os.makedirs(root)
A = C.Attention(Host(root))
def call(*argv, stdin=b''):
    o = Buf(); rc = A.call(list(argv), io.BytesIO(stdin), o); return rc, o.s
def mk(i, **kw):
    it = {'id': i, 'type': 'ask', 'kind': 'open', 'level': 'normal', 'from': '/x/asker', 'origin': None, 'topic': None,
          'at': S.ts(), 'state': 'proxied', 'doc': {'title': 't' + i}, 'cost': {'chars': 3, 'lines': 1, 'terms': 0, 'figures': 0, 'options': 0},
          'notes': [], 'src': {'kind': None}, 'proxy': {'at': S.ts(), 'note': 1, 'text': ''}, 'reported': True}
```

## 6. Install

`proto9/install/install:32,73`: `LIBD=$REPO/proto9/lib`; `. "$IN/install-copy"`. `proto9/install/install-copy:5,51`: `cp -a "$LIBD/." "$D/lib/"` and `cp -a "$REPO/proto9/spec" "$D/iface"`. Includes `base/*.py` and dot files; preserves execute bits. `proto9/install/install-end:19`: `chmod -R go-w "$D"` removes write, not execute.
