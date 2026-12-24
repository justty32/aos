The build plan of hardrules-1224: findings A and B cut into small lines, with files, spec pages, tests and order; HELD findings have none.

# Build plan

← [README](README.md)｜ids: [findings.md](findings.md)

Paths under `proto9/`. S under half a day, M a day or two. Every line: spec page first, one test that fails on the old code, handbook line, defaults as today unless the row says otherwise. Nobody starts before the user says so.

| line | does | files | spec | tests | size, order |
|--|--|--|--|--|--|
| 1 ns-list | A1 A5 A6 A7 A8 A15 B10 | lib/proc/ns/{kernns,kernnsplace,nsbwrap,nslist}.py, lib/base/aos_box.py | proc/ns/{main,main-detail,kernel,impl}.md, base/call.md | test/ns: mem-only list; one device node; cwd `ro`; hide with a child, also across two files and through a link; a path below /tmp and /tmp itself; `home/x` | M. Free: ns-updoor-1224 is in (6368acd42) |
| 2 box-tools | A2 A3 B3 B23 | lib/proc/ns/nsinner.py, tool/lib/aos_tool/{shelltool,writefile}.py, tool docs | proc/ns/{main,impl}.md (the new list key for the shell's net and socks) | the command sees the list's files, never an instance, a kernel folder or a sock; net and sock only when the list names them; write_file in an `rw` folder | M. After 1 |
| 3 user-door | B1 B2 B11 | lib/agent/attention/attention_{core,calls,user}.py, tool/lib/aos_tool/userask.py, lib/agent/butler/butlerwrap.py, lib/proc/kernel | agent/attention/{main-user,as-attention,main}.md, proc/kernel | through the door: no `answer`, no other `--from`, no listen to another's item; a boxed tree asks its own node; a sub-node's answer never says "from the user" | M, the heaviest design: one round with fable first. Beside 1 |
| 4 proc-set | A4 A9 A14 B8 B9 | lib/proc/kernel/{kernexec,kerncalls,kernlib,kernreg,kernenv}.py | proc/kernel/{main,main-detail,main-restart,exec,log}.md, proc/ns/kernel.md | set on a stopped proc, same history; a failed start without a box keeps the record; arguments survive a restart; a kept folder still counts as boxed | M. After 1 (both touch the record) |
| 5 self-fork | B4 | lib/agent/fork/ | agent/fork.md | an agent forks itself from its own tool; the child's history ends at the last finished round | S. Free |
| 6 blueprint-ns | A12 B18 | tool/blueprint/, tool/llm/llm-setup | none | build and destroy a boxed proc with a log | S. Free; its `args` after 4 |
| 7 eca-line | B5 B6 B7 B15 | lib/agent/eca/{ecaopts,eca-llm,ecallmturn,ecaagy,agentyield,ecascreen}.py, claude/, guard/ | agent/eca/{main,guard,yield,screen-relay}.md, claude/main.md | `--env` with the screen; guard `block` on codex refuses; one rule off | M. After the yield work is in the live tree |
| 8 small-agent | A10 A13 B14 B16 B19 B21 | lib/agent/, lib/proc/watch/, install texts | agent/main/ctl.md, goal, source, timer, compact, base/req/later.md | one per item | M, can be cut in two. Free |
| 9 mail-lang | B13 B22 | lib/agent/butler/, attention_item.py, lib/agent/wca/ | agent/attention/{butler,standard}.md, wca | a letter from an ended helper is translated; unknown language refused | S. After 3 |
| 10 llm-peer | A16 B12 B17 | lib/llm/, lib/webchat/, tool/peer/ | llm/impl.md, llm/kernel, webchat/optional.md, other/peer | one per item | M. Only the parts someone needs |

Later, when someone hits it: B20, B24. After D1 and D2: `lib/base/aos_srv.py`, `lib/proc/kernel/kernsrv.py`, `spec/proc/kernel/srv.md`, S.

Recommended first: 1, then 2 and 3 side by side, then 4; 5 and 6 any time. Lines 1 to 6 are what a tree of shut-in agents grown from one agent needs.

What changes on a running tree: line 1 nothing for the lists in use today (all `rest: hidden`, no `hide`, nothing under `/dev` or `/tmp`); line 2 lets `write_file` of a shut-in agent write the list's `rw` folders, which its CLI can write already; line 7 can stop a codex, pi or agy agent whose guard says `block`; the rest nothing until someone sets it.
