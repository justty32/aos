This file is part 2 of w3-collect-b.md: sections 2–4 of collector B's list (real model or real CLI, webchat and wca, fixtures and questions).

← [w3-collect-b.md](w3-collect-b.md)

## 2. Real model or real CLI

### 2.1 eca on `eca-llm claude --model haiku` (`S/agent/eca/`)
Round = `claude -p` (`lib/agent/eca/ecaargv.py:38`): 1 call, E 3–8 s. Screen = own tmux server (`ecascreen.py`): E 3–8 s up, a turn E 5–10 s. **Existing:** `test/eca/{peek-llm,kernel-line,usage-mask,guard}.sh`, `misc/p-eca.sh` (all stub CLI), wave-1 `eca/decl/{main,ledger,events}.json`; `tree-eca.sh` stub exits 1.

| Rule | Few words | Real needed | Cost E |
|---|---|---|---|
| main.md:11-13 | reply = CLI's final text, no calls | 1 round | 1 call |
| main.md:26-28 | same conversation | 2 rounds | 2 calls |
| main.md:40-50 | message joins a running turn; `-t` out → exit 3 | long turn (`sleep`), timing | 2–3 calls, 30 s, flaky |
| main.md:19-24 | images to the CLI | 1 call (refusal :21 is stub-only) | 1 call |
| main.md:35; main-screen.md:11-47,67 | blocked while screen open; open/close/slot refusals | tmux + **stub CLI that sleeps** | 0 calls |
| main-screen.md:54 | blocked rounds rerun after close | open, say, close | 1 call, 20 s |
| restart.md:11-16 | `--fresh`: 2nd round forgets | 2 rounds | 2 calls |
| restart.md:20,24-26 | `nothing to compact`; no compact without `AOS_AGENT_SELF` | none | 0 |
| timeout.md:9-18 | limit kills CLI group, reminder on resend | stub that sleeps | 0 |
| ledger.md:11-23 | usage line `at/sec/kind/cli` | 1 round (rotation: no model) | 1 call |
| events.md:13-27 | steps events, `seq`, `off` file | 1 round with one Bash | 1 call |
| guard.md:11-26,40 | guard on every start; mode counts from next step; one log line | 1–2 rounds running a harmless `ls` (judging already in `guard.sh`) | 2 calls |
| eca-usage.md:7-62 | `/usage` panel to JSON | real idle Claude Code screen, **no model call**; refusals :20-33 on a stub | 0 calls, 15 s |

### 2.2 eca-a2a and claude (a stub has no inbox socket or hooks)
| Rule | Few words | Cost E |
|---|---|---|
| eca-a2a/main.md:33-56 | messages put into open screen, named sender, delivered or fail after **T 30 s** (`--a2a-wait 3`) | open + 1–2 calls, 30 s |
| eca-a2a/main.md:58-75,83-88 | final answer; screen gone → failed call; no usage line; slash message blocks, reruns | open + 1 call, 30 s |
| eca-a2a/interrupt.md:9-28 | cancel/limit sends one Escape; a person's Escape ends the round | 2 calls, 40 s, timing |
| claude/compact.md:30-39,55 | CLI compacts itself, history replaced; `-k` exit 2 (:38) and screen open exit 1 (:43) are model-free | 2–3 calls, 30 s |
| claude/session.md:15-25 | lost conversation → new id, log line, recap, `eca_session` `lost` | 2 calls; deletes a transcript (Q3) |
| claude/hook.md:19-24 | `hooks.json` merged; unreadable → no start | 0 (stub shows argv) |
| claude/hook.md:36-40 | `eca_session`, `eca_stop`, `eca_compacted` events | 1–3 calls, 20 s |

### 2.3 eca kernel (`kernel/`)
Slots, queue, exit codes, `aos-eca-run` 75/125/126/127: stub CLI (`kernel-line.sh` does one case). Real only for ledger `mem_peak`/`cpu_sec` (kernel/impl/main.md:83-91, systemd scope per inventory): 1 call. Waits >10 s (K unreachable 125 after 30 s) → long set.

### 2.4 Outside eca
| Rule | Real model? | Serves | Cost |
|---|---|---|---|
| agent say/ask/listen/done/tokens/park/timeout, tools-call, goal | no | fake-llm | wave 2 |
| compact main.md:33-72 | no (media :62 is the fake gap) | fake-llm `sum*` | wave 2 |
| attention (readme.md:9 never asks a model) | no | user's llm = human | wave 2 |
| image, `llm/image-gen.md` | no; fake cannot draw | new fake word, or local HTTP stub for `openai-image` | needs code |
| `openai-text`/`-image` exit-0, usage (llm/impl.md:21-39) | no | local stub as `--url` | 0 calls |
| llm kernel queue/limit/hold | no | `slow S` | wave 2 |
| real `openai-*` upstream | yes, not haiku | key, cost | not proposed |

## 3. webchat and wca (send side prose)
- **webchat prose:** all of `send` behind the page (main-send.md:13-74), conversation open/delete/`kept` (main.md:75-84, main-stage.md), `models`, `reload-page` (optional.md:34-43), login expired/human check (main-detail.md:57-59), effort button (:22), character limits (main-queue.md:40-55: ban risk). Page-less W (status `offline`, main-queue.md:84-86) covers help, status, hook, limit, bad argv (wave 1/2). ≈ 63% stays unchecked (fable.md §5).
- **wca checkable:** `X/wca/` layout, no `.exec`/`.sock` (as-wca.md:22), meta.json, exit.md codes for bad argv/stdin. **Prose:** main.md adapter, main-session.md (`X wca session/new` need W), long.md (16 T), scope.md, impl.md.

## 4. Fixtures and questions

**`fit/tree-real-eca.sh` (opt-in `--real`):** one eca (`src/eca-claude`), llm line like `tree-eca.sh:15` plus `--model haiku`, one eca kernel; objects `eca-real`, `eca-real-screen`; `need` lines call no model. Rows in a `--real`-only table (fit-test FAILs a listed unknown object, so not in default tables). The trap must kill the screen (`tmux -L <name> kill-server`), eca and kernel. Print a call count (lines of `usage.jsonl`) so cost is visible.
**`tree-test-peer.sh`:** second root, two fake-llm port agents, bare repo, conf.json each; torn down in the fit trap (`rec_pid`); ≤ 2 objects (plan §4); offline.

**Questions for the user:**
1. May a harness run haiku every time, or only on `--real`? (I propose only `--real`.)
2. Budget per `--real` run: §2 is ≈ 25–35 calls, ≈ 5–8 min (E). Cap per run?
3. Which login? Rule: no copying login data, not the live tree. Use his own `~/.claude` as is (session test deletes a transcript there; eca-usage reads his quota), or a throwaway `CLAUDE_CONFIG_DIR` he logs in by hand once?
4. Test the real small-model peer port agent (impl.md:19-27) with haiku, or is the fake-llm port enough?
5. Images out: add a `draw` word to fake-llm (code), a local HTTP stub for `openai-*`, or leave prose until `openai-image-gen` ships?
6. tmux screens on the work machine ok (own server per screen, never his default)?
7. Waits over 10 s (a2a T 30 s, hold limit, 501 letters, K unreachable): a third "long" harness, or prose?
