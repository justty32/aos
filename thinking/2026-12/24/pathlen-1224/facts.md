Facts for pathlen-1224: how long aos paths get, where a limit other than the disk's applies, and what the code does today at each one (code reading and arithmetic only; nothing was run).

# Path length facts (2026-12-24)

Paths are under `proto9/` unless noted. [V] = the lead re-read the line; [R] = reported by one reader, not re-read; [K] = general knowledge of
Linux/Windows/tmux/bwrap, not checked here; [E] = arithmetic.

## 0. In short
- The famous limit, 107 bytes for a unix socket, is **already solved on Linux**: the live tree has 19 sockets over 107 bytes today, all in use.
- The first limit that really stops something is **aos's own**: a caller name of at most **256 characters**. An agent whose root is longer
  (or has a blank in it) gets every model call through the llm kernel refused. Reached at nesting 7 to 11 with ordinary names.
- Below that, what hurts is not failure but **losing track of who is who**: short forms and 40-character cuts drop the part that differs.
- Any alias (symlink, mount path) made to shorten a path becomes a second identity, because identity is mostly compared as a string.
- PATH_MAX 4096 is over 50 levels away even with the longest ids. Windows 260 is 4 to 10 levels away with ordinary ids.

## 1. How long paths get
Shape: a proc P that carries a kernel holds its children at `P/kernel/procs/<id>`, so each level costs 14 + len(id). An id is 1 to 64
characters of `[A-Za-z0-9_.-]` (`lib/proc/kernel/kernexec.py`, NAME_RE) [V]. Nothing limits the depth [R].

Longest suffixes inside one proc folder [R]: `/.sock` 6; `/agent/.sock` 12; `/kernel/.sock` 13; `/attention/.sock` 16;
`/agent/mail/door/.sock` **22** (longest socket); a spool temp file under `agent/mail/door/spool/` up to 61; longest suffix seen live 119.
The tmux socket is not in the tree: `$TMUX_TMPDIR/tmux-<uid>/aos-eca-<10 hex>`, about 33.

First nesting depth past each limit, install root of 23 bytes (`/home/user/aos/run/root`) [E]:

| limit | what | id 8 | id 12 | id 20 | id 64 |
|---|---|---|---|---|---|
| 107 | `/.sock` | 4 | 4 | 3 | 2 |
| 107 | mail door socket | 3 | 3 | 2 | 1 |
| **256** | the root itself as caller name | 11 | 9 | 7 | 3 |
| 259 (Windows) | 119-byte suffix | 6 | 5 | 4 | 2 |
| 259 (Windows) | mail door socket | 10 | 9 | 7 | 3 |
| 259 behind `\\wsl.localhost\<distro>` | 119-byte suffix | 5 | 4 | 3 | 2 |
| 4095 | 119-byte suffix | 180 | 153 | 117 | 51 |

Live tree, numbers only: 4986 entries, longest path 175, longest file name 55, nesting at most 4; 2790 paths over 107, none over 200.
196 sockets, longest 152, 19 over 107. Ids 3 to 15 characters.

## 2. What already exists against long paths
1. **`unix_addr`** (`lib/base/req/aos_sock.py:22-40`) [V]: from 100 bytes on, open the parent folder and bind or connect
   `/proc/self/fd/<fd>/<name>`. Used by every server (`aos_serve.py:180`), every request (`aos_sock.py:97`) and the "is it alive" probe
   (`kernold.py:113`). Cost: one open; nothing left on disk; no chdir, so threads are safe. Fails: no `/proc` or not Linux; the last name itself over
   about 89 bytes; a parent folder one may enter but not read (it opens O_RDONLY, not O_PATH); past PATH_MAX. Side effect: `ss` and
   `/proc/net/unix` show `/proc/self/fd/N/.sock`, not the real address [E]. The spec says it is implementation only, not a rule [R].
2. **A copy of it** in the FUSE tool (`tool/p9ft/mntinfo.py:19-32`) [R]. Two copies of one trick.
3. **An fd of the socket itself**: mail (`lib/agent/mail/mailput.py:198-204`) [V] and calls into a shut-in proc (`aos_box.sock_fd`)
   connect `/proc/self/fd/<O_PATH fd>`: no length limit at all, and no gap between the check and the connect.
4. **FUSE mount**: drops the `kernel/procs` parts; each node folder has links `@real` and `.sock` to the real place
   (`tool/p9ft/tree.py:160-174`) [V]. A plain tool (`nc`, a C program) can therefore connect through the short mount path. Names stay readable, no hash;
   two of one name become `NAME@P`. Cost: a mount must be running; it is a view for people, not the address used by programs.
5. **tmux**: `tmux -L aos-eca-<sha1(root)[:10]>` (`lib/agent/eca/ecascreen.py:12-21`) [V]: length does not depend on the root. No way
   back from the hash to the root; people are told to use `aos call <root> eca open -a` instead.
6. Decided on 12-17, not built: `thinking/2026-12/17/short-addr-1217` (notices show mount paths) and `exec-real-1217` (`aos exec`
   takes a mount path and follows `@real` back to the real one) [V: both READMEs say waiting to be built].

## 3. Where a path meets a limit, and what happens today
| place | limit | today |
|---|---|---|
| **An agent's model call**: `req['agent'] = self.proc` (`lib/agent/agentround.py:161`, also `compact/agentcompact.py:263`) into the llm kernel (`lib/llm/kernel/llmkbase.py:62-69`) | 256 characters, no blanks (spec `spec/llm/kernel/main-detail.md:67,88`) | **Refused, exit 2**, "\"agent\" in stdin is a name of 1 to 256 characters": the round fails, so the agent cannot think at all. Clear text, but it says nothing of path depth. [V] A direct llm has no such check that was seen [R] |
| `--from` to the eca kernel (`agentecaslot.py:97`, `eca-run:100`) | 256, no blanks | **Silently left out**; the kernel shows "-", so nobody sees who holds the slot. Written in the spec (`spec/agent/eca/kernel/impl/run.md:19`) [V] |
| unix socket in Python | 107 | works (section 2) |
| the CLI's own inbox socket (`ecaa2awire.py:52`) | 107 | bare connect, but the path is the CLI's, not under the tree; clear error [V] |
| socket on Windows | no AF_UNIX path; pointer files | the spec asks for a pointer file (`spec/base/req/main-detail.md:20`); no `MAX_PATH` or `\\?\` handling found in this repo; the Windows build is in another repo and was not read |
| bwrap command line of a shut-in proc (`lib/proc/ns/nsbwrap.py:179-235`) | 128 KiB an argument, about 2 MiB in all, bwrap's own 9000 arguments [K] | no `--args FD`, no count. Kernel procs: E2BIG gives "cannot start X"; bwrap's own cap shows only in a start log [R] |
| bwrap box of the shell tool (`lib/proc/ns/nsinner.py:331`) | same | **Wrong reason given**: always adds "unprivileged user namespaces off?", and bwrap's own words are cut at 160 characters (`nsbwrap.py:23`) [V] |
| tmux `new-session` with the whole CLI command, system prompt included (`ecascreen.py:132`, `ecaargv.py:57-112`) | about 16 KiB a command [K] | clear error, first 300 characters. Driven by prompt size; paths add little [V] |
| a call's argv over the socket | 4 MiB | clear refusal [R] |
| shebang lines | 255 | not touched: only `#!/bin/sh` and `/usr/bin/env` are written [R] |
| env | 128 KiB a value | no path lists other than PATH found [R] |
| NAME_MAX 255 | | ids at most 64; door names cut to 55 + 8 hex; aos never puts a whole path in one name. The CLI's per-folder project name does (its own rule, not checked); aos finds that file by session id, not by folder [R] |
| PATH_MAX 4096 | | nothing checks before `makedirs`; the OS error would come out [R] |

## 4. Losing track of who is who
- `clean(s, n=40)` (`lib/llm/kernel/llmkwords.py:8,20`) keeps the **first** 40 characters of the caller's name, with no mark. 40 characters is
  less than the install root plus one level, so siblings look the same in the llm kernel's log and the cut text looks like a real,
  higher path. [V] `llm queue` and `mail ls` show the whole path [R].
- `short()` (the part before the first `kernel/procs`, then each id, so `root/a/b`) is written four times: `attention_show.py:13`,
  `butlerio.py:99`, `mail_notify:17`, `mailgatetell.py:11`. Two trees of the same root name give the same short name. The two mail ones print
  the full path as well; the attention list shows only the short one [V for the function, R for the callers].
- `ecaa2awire.sender` cuts at 1024 and keeps the tail after "...": the right way round, and marked [V].

## 5. Why a shorter alias is not free
- Roots come from `abspath`, not `realpath` (`kernlib.py:114`, `agent.py:62`): started through a symlink, a proc believes the alias is its address [R].
- Compared **as strings**: attention doors (`attention_door.py`, `below()` "by name"), who pressed (`llmkwords.who`), the mail sender's quota
  key, peers, the butler, and `sha1(root)` for the tmux name [V for the first two and tmux]. By realpath: a few (shut-in mail, peer
  expose, ecasleep).
- Stored absolute: a letter's `from`, `to`, `reply_to`; attention doors; a proc's `target` and `cwd` (only the `$AOS_HOME` prefix is made
  portable); links with absolute targets. `kernel rename` renames the folder and the registry key and was not seen to rewrite these; it refuses
  while the proc runs [R]. So an address already goes stale when a subtree is moved, whatever its length.

## 6. Not looked at
The Windows build (other repo); raw sockets in `proto9/test`; whether `claude --resume` works after a folder moves; anything by running it.
