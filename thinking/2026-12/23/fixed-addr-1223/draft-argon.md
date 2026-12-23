Argon's stage 2 draft on whether fixed addresses by link or mount have legs: scope, link vs mount, reach, edges, rulings.

# draft-argon

## Q1. The idea and which pains it solves

Separate a stable **name** from a proc's **place** via links or mounts beyond `K/kernel/srv/`. Two corrections:
- The window's reading blends three jobs: role indirection (`K/kernel/srv/<role>`, `~/aos/peer/<m>`), browsing (`~/aos/mnt`, §234, §705), and per-proc mounts (§504, §386); no single tool solves all three.
- `tree-links-1223/README.md:15` overclaims limits/boxes pass cleanly: ledgers match text (Q4.6), boxed procs stick or dangle on repoint (Q4.3).

Effect on each pain:
- **Moving things:** Yes (`peer/` 0 edits vs `llms/` 26, `pack.md:22`): O(N) -> O(1) repoint.
- **Long paths:** No for `srv` (roles only); `p9ft` browses (§705), `/proc/self/fd` handles 107B socks (`proto9/lib/base/req/aos_sock.py:31-38`).
- **Hard-coded agents:** Yes for services (`K/kernel/srv/<role>` + defaults, 12-23).
- **Person finding things:** Top roles only; `p9ft` browses (§234).
- **Scratch trees:** Yes for relative in-tree links; no for global mounts/links (collide).
- **Two machines (`~/aos/run/root` vs `~/aos/run`):** Yes if rooted at `$AOS_KERNEL` or a root link.
- **Windows (`C:/code/aos/run/root`):** Partly -- junctions need no admin and fit pointer `.sock` (`aos_sock.py:48-60`), but are non-atomic, need `aos-srv` ported; no `bwrap`/FUSE.

## Q2. Link vs mount vs both

| Use | Symlink (`K/kernel/srv`, `peer/`) | Mount (bind / FUSE `p9ft`) | Both |
|---|---|---|---|
| Programs (`aos-top`, `spec-zh`) | Direct (`aos_srv.py`), no daemon | Bind needs root; FUSE hides `srv`/`agent` (`p9ft/tree.py:13`) | Link only |
| Agents' llm lines | Works (`aos req`, slots), atomic swap | Bind sticks to old inode; FUSE RO/daemon | Link only |
| Person's shell | Top roles; `ls ..` real parent | FUSE flattens (§705), `cd ..` lexical | **Best:** links + FUSE |
| Boxed procs (`--ns`) | Works at start (`ns/main-detail.md:31`) | Per-proc `bwrap` (`nsbwrap.py:120`): no root, remaps | Link now; bind later |
| Other machine / peers | `~/aos/peer/<m>` + relative `srv` | Net FS sockets reach no one (`pack.md:70`) | Links + ports |

Breaks and upkeep:
- **Rename / restart / swap / fresh boot:** Link follows name (atomic `aos-srv set`), survives restart/swap; `aos-boot` seeds none (`tree-links-1223/README.md:41`). Bind follows inode (old proc on swap), dies on reboot. `p9ft` lags `ttl` (`tree.py:27`), keeps old code if `cwd` held (`pack.md:15`), fails unmounted.
- **Box / Windows / RO view:** Links work in boxes (repoint needs restart), junctions on Windows, hidden in `p9ft` (`03-plan.md:27`). Binds fail on Windows; FUSE is RO, breaks `mail --to` (`02-mnt是什麼.md:47`).
- **Cost:** Links: `wf/tools/aos-srv`. FUSE: daemon/unmount. Global binds: root/boot. Remapped binds: breaks `ns/main.md:75` + path mapping.

## Q3. How far to go and next steps

- **Shared services (`K/kernel/srv` + `~/aos/peer`):** Right limit (~3-10 roles: `eca-kernel`, `api-proxy`, `api-local`, `user`, `butler`). Zero kernel code; keeps `"address = place"` (`"R1 stays"`, `pack.md:39`, is planners' text; §745 "Unix path = aos object" fits both).
- **Link per agent:** Bad -- duplicates `p9ft`, lags `exec`/`rm`/`rename`, collides across sub-kernels, splits identity.
- **Per-agent namespaces (§504, §386):** `nsbwrap.py:120` can remap, but drops global `"address = place"` (`ns/main.md:75-77`), breaks cross-proc paths (`pack.md:57`), fails unboxed/Windows; deferred (§504). Keep `"address = place"` now.

**This week:** Run `tree-links-1223/runbook.md`, add `user`/`butler` to `kernel/srv`, call `aos-srv check` at boot/health.
**Next 3 steps:**
1. Code `proto9/spec/base/real.md` in `mailput.py` (`mail --to ~/aos/mnt/...`); `realpath` `who`/`from` in ledgers, limits, `aos-top:214`.
2. Warn in `aos-srv set` if a boxed proc binds it; test real CLIs/screens (`tree-links-1223/README.md:39`); re-resolve waiting slot callers on stop (`03-plan.md:18`).
3. Roll `kernel/srv` to home; add Windows junctions when needed; revisit `bwrap` remapping once boxes are routine.

## Q4. Edge cases

1. **Moved/dead:** `aos req` exits 127; `aos-srv check` flags `"leads nowhere"` (`aos-srv:119`); `set` swaps atomically; `rm` blocks if referenced. Open FDs, CWDs, waiting callers stay on old proc (`03-plan.md:18`).
2. **Two trees:** Relative `K/kernel/srv/` isolates live/scratch; global `/srv` or `~/aos/mnt` serves one tree (`02-mnt是什麼.md:59`).
3. **In a box:** `ns/main-detail.md:31` binds link+target at start; listing real path alone hides link (`03-plan.md:20`). Live repoint pins old target (`<link>/.sock`) or dangles (`srv/` `ro` without new target).
4. **Security (escape?):** No at runtime (`bwrap` `rest: hidden` dangles unbound targets, `pack.md:20`). Startup risk: an untrusted writable symlink in `ns.json` binds its target (`ns/main-detail.md:31`). Allow only operator links under `K/kernel/procs/` (`aos-srv:114-118`).
5. **Watchdog/`aos-top`:** `procview.walk()` (`proto9/lib/proc/procview.py:169-188`) scans `kernel/procs/` only, dedups by `realpath`. `aos-watch:122,137` keys `(kernel, id)`; `aos-top:119` uses `realpath(kernel)`. **Bug:** `aos-top:212` uses `realpath` for slots, `:214` raw `item['from']` (`:112`) for `attention`, missing `--from <link>`.
6. **Ledgers/limits (`who`):** `llmkbase.py:61-68`, `agentecaslot.py:85` match text. Safe calling *to* `srv/` (`self.proc`, `agent.py:62`); splits accounts if links enter `--from`/`self.proc`. Fix: `realpath` `who`/`from`, keep link targets (`base/real.md:33`).
7. **Mail:** `mailput.py:82-98` follows link at `R` (`--to K/kernel/srv/butler`), blocks links under `R`, stores given path. `mail --to ~/aos/mnt/...` fails until `base/real.md` is coded.
8. **Home/Windows:** Home (`~/aos/run`) works once seeded (`aos-srv:7`). Windows needs junctions (folder-only, non-atomic, no WSL cross-links) + porting `aos_srv.py:10`/`aos-srv`.

## Q5. Verdict and questions for him

**Only this far.** In-tree relative symlinks (`K/kernel/srv/<role>`) + `~/aos/peer/` have legs for shared roles: no root, survive restarts/swaps, isolate scratch, cross machines, keep `"address = place"` (§745), proved on `peer/`. Mounts lack legs generally: global binds need root and die on reboot, `p9ft` is RO browsing (§234), `bwrap` remapping (§504) breaks `ns/main.md:75`, unboxed, Windows. Per-agent links duplicate `p9ft` with sync/identity bugs.

1. **Scope of fixed links:**
   - (a) Shared roles only (`kernel/srv/`: `eca-kernel`, `api-proxy`, `api-local`, `user`, `butler`, `~/aos/peer/`). **Rec:** solves move pain cheaply.
   - (b) Stop at today's 3 links. Minimal; moving `user`/`butler` needs `aos-refs`.
   - (c) Per-agent links or `bwrap` remapping. Shorter paths; sync cost or breaks `ns/main.md:75`/Windows.
2. **Name `kernel/srv` and boot checks (user-visible, `aos_srv.py:4`):**
   - (a) Keep `kernel/srv`, run `aos-srv check` at boot/health. **Rec:** Plan 9 `/srv`, built, catches fresh/home misses.
   - (b) Rename (`kernel/roles`, `kernel/links`) before 27 llm edits. Plain English; avoids 2nd rewrite.
   - (c) Keep `kernel/srv`, manual `aos-srv set`. No boot coupling; easy to forget.
3. **`~/aos/mnt` (`base/real.md`) vs browsing-only:**
   - (a) Keep both, code `base/real.md` in `mailput.py` (`mail --to ~/aos/mnt/...`). **Rec:** finishes 12-17 ruling.
   - (b) Keep `~/aos/mnt` browsing/`aos req` only. No code; `mail --to` keeps failing.
   - (c) Replace `p9ft` with symlink tree. No daemon; loses filtered views, needs sync.

*Unverified (`pack.md`): live tree, home, Windows `win-*`, `ecakhold.py`, Plan 9 man pages, quotes.*
