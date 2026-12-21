This file is the wave-3 collection (share B) of decl-all: which peer, real-model and real-CLI rules could still become `test/` checks, what each needs and costs, and what stays prose; read-only collection for line decl-wave2-1221.

# w3-collect-b: peer, real model / real CLI, webchat and wca

← [plan](plan.md)｜sources: fable.md §4–§6, writing-decl.md, fit/README.md, inventory/*.md, the spec pages named. Nothing was run; costs are estimates (E). Paths: `S=proto9/spec`.

Parts: [w3-collect-b.md](w3-collect-b.md) (sections 0–1) ｜ [w3-collect-b-2.md](w3-collect-b-2.md) (sections 2–4)

## 0. Findings first

- **Almost nothing in `agent/` needs a real model.** `lib/llm/fake-llm` (`use`, `park`, `slow`, `llmfail`, `sum*`, `usage`, `show *`) covers say/ask, tools-call, compact, attention, goal (inventory agent-core.md:90). The real-model share of wave 3 is **eca on a real CLI** (w3-collect-b-2.md §2).
- **fake-llm gap:** no word returns `"media"`. Hits `S/llm/image-gen.md:11-49`, `S/agent/image/main.md:27`, `image-gen.md:50-56`, `S/agent/compact/main.md:62`. `openai-image-gen` (`S/llm/impl.md:16`) is not in `lib/llm/` yet.
- **Peer needs no model:** a fake-llm agent can be the port agent (as `fit/tree-proc-peer.sh` does).
- **No `tree-real-*.sh` exists.** Only plumbing: `fitlib.sh:37` skips them unless `--real`; `tree-eca.sh:4` says rounds with a model wait for `tree-real-eca.sh`. `test/run` never passes `--real`. No harness uses tmux; `tmux` and `claude` are installed here.

## 1. Peer on one machine (`S/other/peer/`)

**Common setup P:** two roots `a`,`b` (two `aos-boot`), a port agent on fake-llm in each, hand-made ports (portable stub via `aosmt.place_stub`, conf.json `self/addr/root/repo`), one `git init --bare`. Build once in a fixture (E 10–20 s); each `sync` is local git (E 1–2 s). Short waits by conf keys `wait`, `hold_max`, `tell_after`, `stuck_after` (impl.md:53-56); a timer-run sync is `AOS_TIMER=x aos exec N/peer sync`.
**Existing:** `test/base/peer-link.sh` (hub holding links, no kernel); `fit/tree-proc-peer.sh` (one port, no hub); wave-1 `peer/decl.json` (help, unknown word, ls, status, no change, bad hold, go-nothing). **No harness runs a `sync`.**

| Rule (file:line) | Few words | Beyond P | E |
|---|---|---|---|
| main.md:56-64 | sync order, one result line, exit 0 | — | 3 s |
| main.md:62; detail:43 | letter leaves stub only after push; hub unreachable → exit 1, letters stay | bad then good `repo` | 3 s |
| main.md:34,36 | `mail send --to <stub>`/`put` succeed; no stub fails at once | stub of b | 2 s |
| main.md:40-42; wire.md:35-37 | carried, addresses rewritten, other keys and `re` unchanged | letter a→b | 5 s |
| main.md:43; detail:27 | foreign `from` → `FAILED: ` letter back | hand letter | 5 s |
| detail:24-30 | 5-case table (taken/stopped, nobody → FAILED, busy stays, unsure, dropped) | stopped/missing receiver; busy and unsure are awkward | 10 s |
| detail:33 | `peer_note` never answered (no loop) | a↔b | 5 s |
| main.md:35; wire.md:47-49,71-73 | stubs follow M's list; list written when changed; `agent` part left out; no list → none removed | add/rm agent in b | 6 s |
| main.md:66 | second `sync` prints running, exit 0 | hold `N/peer/lock` flock | 2 s |
| main.md:68-74,112-116; detail:53-61 | timer-run says envelopes only (no title/text), 3 lines, nothing if no letter | read port agent history | 6 s |
| main.md:85-100; detail:65-74 | hold/go semantics, refused → exit 1, window mailed | `window` agent | 8 s |
| main.md:89; detail:66-67 | limit from first hold; `sync` releases it | `hold_max` 3 s | 8 s |
| main.md:92,100; detail:69 | port agent cannot replace another's hold | `AOS_AGENT_SELF` | 3 s |
| wire.md:18-23,30-37,53 | hub layout, bundle keys, `aos_peer: 1`, own dirs only | `git ls-tree` | 4 s |
| wire.md:57,63-67; detail:46 | bad bundle left whole, rest unloaded, exit 0; delete after unloading | hand-commit bad files | 6 s |
| detail:44 | push refused → rebase, 3 tries, exit 1 | `pre-receive` hook in bare repo | 5 s |
| main.md:108 | port agent stopped: load/unload go on | kill, sync, start | 8 s |
| detail:49; impl.md:66 | more letters than one bundle (500) | 501 letters | >10 s, long set |

**Prose:** main.md:28 (absolute paths across machines), wire.md:13 and main.md:118-120 (trust), impl.md:11 (push key/network), impl.md:19-27 (real small-model port agent and its six-line shell wall), impl.md:60-63 (30 min clock), detail:34,47-48 (died mid-sync, no hook point), impl.md numbers.
