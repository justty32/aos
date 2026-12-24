This file is the design answer of line pathlen-1224: how path length limits hurt aos, the ways round them, and the one default to build (from facts.md; nothing run).

# Path length: what hurts, and the way round

## Conclusion
- Very little needs building. The address stays the full real path, stored and sent whole. No new short notation, hash, hop-by-hop or flat placement.
- The only hard stop is aos's own number: a caller name of at most 256. Raise it to 4096, the length of a path. About 10 lines (estimate).
- What bites today is display: cuts that keep the wrong end. One shared function that keeps the tail, marks the cut and lengthens on a clash. About 50 lines (estimate).
- A short path for people is the FUSE mount path, turned back through `@real`: decided 12-17, not built yet; this line adds a reason, not a design.
- The 107-byte socket limit is already solved on Linux: keep the trick, make it one copy.

## 1. How the limits hurt (ranked by when they bite)

| # | what | bites when | how bad |
|---|---|---|---|
| 1 | cut names look alike | today, at nesting 2 | nothing fails; a person or agent acts on the wrong one |
| 2 | caller name over 256 | nesting 7 to 11 (3 with ids of 64); live tree is at 4 | that agent cannot think at all |
| 3 | Windows 260 | about 2 more levels through `\\wsl.localhost` (estimate) | Windows tools cannot open the file |
| 4 | socket 107 | passed today (19 live sockets) | solved on Linux; plain tools and other systems still fail |

**1. Two things look the same.** `clean(s, 40)` keeps the first 40 characters with no mark:
```
/home/user/aos/run/root/kernel/procs/team/kernel/procs/a
/home/user/aos/run/root/kernel/procs/team/kernel/procs/b
both shown as: /home/user/aos/run/root/kernel/procs/tea     (looks like a real, higher path)
```
`short()` (four copies) gives `root/a/b`: two trees with the same root name show the same, and the attention list shows only that.

**2. The 256-character caller name (aos's own limit).**
```
agent, nesting 9, ids of 12:  root = 23 + 9 x 26 = 257 characters
   --"agent": <root>-->  llm kernel: len > 256 -> exit 2, every round
```
The words are clear but name neither length nor depth. A blank in the install path does the same at depth 0. The eca kernel has the same 256 for `--from` and leaves the name out silently: the slot shows "-".

**3. Windows 260.**
```
Linux:    /home/user/aos/run/root/...               175 today, limit 4095
Windows:  \\wsl.localhost\<distro>\home\user\...    about 200 of 259 (estimate)
```
No `MAX_PATH` handling in this repo; the Windows build is in another repo and was not read.

**4. Socket 107 (solved on Linux).**
```
connect("<long>/.sock")                                  path too long
fd = open("<long>"); connect("/proc/self/fd/7/.sock")    works (unix_addr)
by hand:  cd <long> && nc -U ./.sock                     works
```
Left over: no `/proc` or not Linux; a parent folder one may enter but not read; two copies of the trick. PATH_MAX 4096 is over 50 levels away even with the longest ids.

## 2. Ways round

| way | price | verdict |
|---|---|---|
| `/proc/self/fd`: the folder's fd (`unix_addr`), or the socket's own fd (mail, shut-in procs: no limit at all) | Linux only; `ss` shows the fd form | **Keep**: today's answer. Make it one copy, opened with O_PATH (estimate: cures enter-but-not-read; needs a test) |
| chdir, then relative | whole process changes folder: not safe with threads | **Yes by hand** (`cd X && nc -U ./.sock`); no in the library |
| FUSE mount with `@real`; `kernel/links.json` | a mount must run; a link is a second path | **Yes, for showing and typing**; `@real` turns it back before anything is stored |
| git's short unique forms, ambiguous refused | a little code | **Yes, as the rule for cut names**: as short as stays distinct in that list |
| raise aos's own 256 | none | **Yes, first** |
| Windows `\\?\` prefix | every call in the Windows build; old tools still fail | The Windows build's job; hand it the numbers |
| plan9 name spaces, `bind` | one name means different things to different procs, so an address in a letter breaks | No as address; the idea is already the mount |
| abstract sockets | not in the folder, no file permissions, Linux only, name still 107 | No |
| `/run/aos/<name>` directory of links | a registry to keep; names clash between trees; second identity | No; `links.json` already gives fixed places inside a tree |
| content-addressed ids | nobody can read them; no way back without a tool | No. tmux keeps its hash: a socket name, never an address |
| handles over sockets (SCM_RIGHTS) | cannot be typed, mailed or stored; needs a live sender | No |
| hop-by-hop (DNS, 9P walk) | every kernel on the way must run and carries all traffic | No; think again only if one tree spans machines |
| flat placement, a link in the tree | `du`, `cp -a`, `rm -r` and bwrap binds stop matching the tree | No: a second identity built into the core |

## 3. The recommended default

**The full path** is the proc folder's absolute real path: `<root>/kernel/procs/a/kernel/procs/b`. It is the one identity: what is stored (letters, doors, registry), sent (caller name, `--from`, `--to`) and compared, never shortened there.

**A shorter form is for showing only.** Any program that prints for a person or a model may show one, in two kinds:

1. **Mount form** `$AOS_MNT_NORMAL/a/b`: only when that variable is set and the mount is up. It is a working path, so it needs no mark: the `@real` link in its folder tells it apart, and `readlink <it>/@real` by hand, or `real_of` in code, turns it back. Anything that stores an address turns it back first (`mail send --to`, `kernel add`: decided 12-17).
2. **Cut form** `...team/kernel/procs/a`: the tail, always with `...` in front. It is lossy, says so, and is never taken as input. Two rows of one list never show the same cut form: both are lengthened until they differ, up to the full path. The whole name is one command away (`llm queue`, `mail ls` have it; the attention list gets it).

With no mount and enough room, the default stays the full path.

**Build, in this order (all sizes are estimates):**

1. **Raise the two 256 limits to 4096** (`llmkbase.py` FROM_MAX; the eca kernel's `--from`). The refusal says the length it got. The eca side writes one line to stderr when it leaves a name out. Code about 10 lines, spec 3 lines. "No blanks" stays (lines are split on blanks).
2. **One `short()` in `lib/base`**, in place of the four copies and of `clean()`'s cut: tail kept, `...` mark, lengthen on a clash. About 50 lines, 5 call sites, one short spec section "shown forms of an address". The attention list gets `--full`.
3. **`aos_mnt.py`** (`real_of`, mount form in notices) as planned in exec-real-1217 and short-addr-1217. Nothing new.
4. **One `unix_addr`**: the FUSE tool takes the library's; O_PATH; off Linux the error says "path over 107 bytes and no /proc here". About 15 lines.
5. **A handbook page of recipes, no program:** `cd X && nc -U ./.sock`; `readlink M/@real`; `find <root> | awk 'length > 230'` (for Windows); `find <root> -name .sock | LC_ALL=C awk 'length > 107'` (bytes). About 1 KB.

**Stays as it is:** address = path; connect straight to the `.sock`; ids up to 64; no limit on depth; the tmux hash name; `links.json`; stored addresses absolute. The bwrap and tmux command-line limits come from argument count and prompt size, not path length.

**Decided here (precedent or plain default):** 4096 because the name is a path; `...` plus tail because `ecaa2awire.sender` already does it; nothing refused by depth; recipes, no check tool; a blank in a root stays refused, with clearer words.

## 4. Never

- **Silent truncation.** Every cut carries `...`; every name left out says so. (`clean(s, 40)` and the eca `--from` drop do it today.)
- **A hash nobody can read without a tool**, as an address or as a shown form.
- **An alias as a second identity.** A mount path, a link or a cut form is never stored, sent as "who I am", or compared. Do not start a proc through a link: roots come from `abspath`, so it takes the alias as its address. (`realpath` there is right in the end, but it moves every stored address where the home is itself a link: test first.)
- **A cut form taken as input**, or a short form guessed when two match: refuse and list them.
- **Moving a subtree to make it shorter**: stored addresses go stale. Nor a refusal that does not name the limit.

## 5. For the user to tick

**A. When to build piece 1 (the 256).**
- [ ] now, alone: 10 lines, takes away the only hard stop  <- recommended
- [ ] with the 12-17 build
- [ ] wait until a tree reaches nesting 6

**B. Cut names in lists and logs (piece 2).**
- [ ] tail, `...` mark, lengthened until distinct  <- recommended
- [ ] always the full path
- [ ] leave as today

**C. Windows 260.**
- [ ] hand these numbers to the Windows build's line; here only the recipe  <- recommended
- [ ] open a line now to read the other repo
- [ ] rule: Windows tools reach the tree only through a mount
