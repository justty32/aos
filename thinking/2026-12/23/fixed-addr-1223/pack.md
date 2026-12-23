Fact pack for fixed-addr-1223, stage 1: what gives a fixed address in aos today, what the user said about mounts, links and names, the plan9 precedents and the platform limits, for the three designers; facts only, no design.

# Pack

← [README](README.md)

P=`proto9`, TH=`thinking/2026-12`, TT=`TH/23/tree-tidy-1223`, Y=`thinking/quotes/aos-原話`. Collected by reading, 12-23 ~10:40, before `kernel/srv` was on the live tree. [H] = tried on this machine, [D] = from docs, [U] = not verified.

## a. What exists

**The browsing mount** `~/aos/mnt` (`aos-mount` starts `p9ft`, `P/tool/p9ft/`)
- FUSE by his own user; needs no root. Read-only, for the mounting user only.
- Not the tree's layout: a flat view, `X/kernel/procs/Y` shows as `X/Y` (`tree.py:10-26`). Procs only: `kernel/srv` and `agent/` do not appear.
- It holds no sockets: `.sock`, `.exec`, `@real` are absolute links out to the real place. So `aos req <mnt path>` works; `mail send --to <mnt path>` fails (`TH/17/short-addr-1217/02-mnt是什麼.md`).
- `aos-unmount` refuses while a shell sits inside. Today the versions were swapped at 08:46, and the mount of 07:59 still runs the old code because his shell is in it (`wf/HANDOFF.md:30`). It keeps working.

**Boxes** (`P/spec/proc/ns/`; bwrap, a private mount namespace per proc)
- "Paths do not change": a path means the same inside and outside, only `/tmp` differs (`main.md:75-77`). The list format cannot say "show A at B"; the bwrap builder underneath can (`P/lib/proc/ns/nsbwrap.py:120`).
- `rest: hidden`: what is not listed does not exist. For a link, both the written and the real path exist inside (`main-detail.md:31`). List only the real path and the link is missing (03-plan.md:20). A boxed proc keeps the old target after a link is repointed, until restarted (03-plan.md:110).
- [H] plain bwrap: a link whose target is not bound dangles.

**Links in use**: `~/aos/peer/<machine>` -> the port proc. Everyone wrote the link, so moving the ports this morning meant repointing it; moving `llms/` meant changing 26 agents (TT/README.md).

**`kernel/srv`** (`TH/23/tree-links-1223/README.md`; tools, tests, spec done; not on the live tree yet). `wf/tools/aos-srv` sets, checks, removes: relative links, only to procs under the same kernel; `rm` refuses while somebody names it. 27 llm lines to rewrite. A fresh tree has no such links (`aos-boot` makes none). Its README holds its own short view on link versus mount: one line's opinion, check it.

**Who resolves a path, who does not** (llm_proxy, cost and the rest not checked)

| Place | Uses | A caller coming through a link |
|---|---|---|
| `aos req` finding X (`lib/base/req/aos_req.py:22`) | given path, link followed at connect | works |
| mail `--to` (`lib/agent/mail/mailput.py:82`) | link to an agent root followed; the letter records the link path | works |
| an agent's own identity (`lib/agent/agent.py:62`) | the path its kernel started it with | |
| llm and eca limits, ledger `who` (`lib/llm/kernel/llmkbase.py:61`, `lib/agent/eca/agentecaslot.py:85`) | plain text | a second spelling = another caller (read, not run) |
| aos-top (`lib/proc/top/aos-top:212-214`) | slot waiters by real path, attention items by text | mixed |
| watchdog (`lib/proc/watch/aos-watch:122,137`) | proc ids under a kernel, not paths | not affected |

**Short addresses (12-17)**: ruled, mostly not built. `P/spec/base/real.md:9-33` ("stand-in folders"): who STORES a path that goes through the mount stores the real one; an ordinary link such as `kernel/srv/<role>` is kept as given. No code does the conversion. Nor was printing short mount addresses (`short-addr-1217`) found.

**What the regrouping cost** (`TT/collect-paths.md`, `01-summary.md:32-37`, `02-design.md:9-20`): the move took 0.76 s; the cost was finding who names the old path (agent settings, registry, peer conf, watch policies, crontab, docs, running processes), changing each, and tools that knew a place. 02-design chose role links: "what made the peers painless", "No kernel code". Name service: "a change of direction", rewrites every store. A stub at the old place: puts old names back, hides stale stores; "tell the agents". "R1 stays: an address is a place" is the planners' text, **not his words**.
Trial (03-plan.md:12-20): calls, llm, letters through a link, and repointing: passed. A CLI holding a slot followed the link; a caller *waiting* did not and ended 75.

**Machines**: root is `~/aos/run/root` here, `~/aos/run` at home, `C:/code/aos/run/root` on Windows (company; code in `/home/guanyu/repo/aos-comp-wsl/win-*`, junctions instead of symlinks, sockets are pointer files; no `srv` there).

## b. His words

On `kernel/srv`, only today's option boxes: 「甲：放樹裡」「甲：驗過就改」 (links inside the tree; rewrite llm lines once tested).
- §504 (12-12, `Y/第502段起.md`) 「有了名字(位址)，你才算存在。」「這等於是每個人都有自己的小世界，相對於客觀世界，而界面，就是世界之間的共識。」
- §745 (12-19) 「能被unix路徑尋址的就是一個aos物件，這甚至可以是直接尋址到json內。」 §744: Unix + plan9 is the base for engineering reasons.
- §386 (12-10) 「他所見到的世界，就是namespace，大部分時候他所見到的就是現實，但如果我們給他設bwrap，那就會變成他獨有的觀點」. On timing: §451 use namespaces as much as possible; §495 best effort; §504 「namespace應該要晚一點了」 (all 12-12).
- §233 (12-08, on the FUSE tree) 「可以把fuse作爲單純的取得真正位置的方式，取得真正位置後再cd過去也挺好。」 §234 「想逛，所以還是fuse吧。」
- §705 (12-14) 「走進一個神祕小基地，你就不需要cd root/kernel/procs/aaa/kernel/procs/bbb了，而是直接cd root/aaa/bbb。」
- 12-17 rulings: 「這個路徑這麼長一串，是否可以用~/aos/mnt的方式簡化。」 (`short-addr-1217/README.md:7`); 「跨機的位址，我們就假設每台機器都有一個root，一律從root開始算起，然後走mnt normal。」 (`link-sandbox-1217/08-裁決.md:9`); §729 「…當然，實際情況就怎麼方便怎麼來。」
- 12-23 「以後都不要寫死，就用預設」 (`TT/02-design.md`).

**plan9 precedents** (pages under https://9p.io, read today)
- `/srv`: a board where a running service posts its open channel under a name (man 3 srv).
- Per-process namespaces: a private view per process group (man 2 fork). The names paper: local name spaces "must adhere to global conventions" (sys/doc/names.html).
- `bind`/`mount`: show a file or served tree under another name, for that group only (man 1 bind).
- Union directories: several folders searched in order as one.
- `import`: another machine's `/net` in your own tree (man 4 import).
- No symlinks; `..` is taken lexically (sys/doc/lexnames.html).

## c. Platform limits

- Kernel mounts [H]: without root, a bind mount lives in its own namespace only; his other shells do not see it, and it is gone when the namespace ends. One seen by all needs root, or FUSE. No mount survives a restart by itself.
- A bind follows the folder it was made on, also after a rename [H]. A link follows the name.
- Links [H]: swapped atomically by rename; a cwd, an open file or an inotify watch stays on the old target. After `cd` through a link, the shell's `cd ..` goes back by name, `ls ..` lists the real parent. tar, rsync -a and git store the link's text.
- Sockets [H]: 107 characters at most. A short link, a short bind or `/proc/self/fd/N` all get around it; aos already does the last (`P/lib/base/req/aos_sock.py:20-42`). A socket served by a FUSE file system [U].
- Windows [D]: symlinks need elevation or developer mode; junctions need neither, but are folders only, on local disks. Replacing one atomically should not be counted on [U]. Windows cannot follow links made by WSL.
- Across machines: a link is text, read by whoever opens it, in their own tree. A socket file seen over a network file system reaches no one [D, inferred]; only a port (`~/aos/peer`) carries letters across.
