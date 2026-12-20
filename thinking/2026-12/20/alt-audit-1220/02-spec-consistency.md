This file holds the mechanical consistency checks of the English spec tree `proto9/spec` (item 2 of alt-audit-1220): what the shipped checker finds and what throwaway scripts found beyond it.

# 02 — spec consistency, mechanical results

Snapshot: HEAD `d2f4fbc15`, 2026-12-20. Other lines were editing `spec/agent/mail`, `spec/agent/attention`, `spec/base/home` and `spec/base/ext` during the run, so a few results changed while I worked (noted below). The scripts are throwaway files in `/tmp/sa/` (`units.py`, `heads.py`, `refs.py`, `refs2.py`, `order.py`, `misc.py`).

## What the checker already covers

The checker is `proto9/spec/spec/.exec` with `speccheck.py`, `specsame.py` and `specread.py`. `proto9/tool/speccheck` holds only `__pycache__` (no source, untracked), and `impl/py/main.md:45` still uses it as an example (see 02-spec-contradictions-3.md).

`.exec` covers these:
- sizes, as a note only
- names
- every item named somewhere in the readme's Contents section; a backtick name anywhere in that section counts
- links: the target exists, and the link goes only one level up or down
- the skeleton: first line, one `#`, the `←` line, no `#####`, no `1.` lists, Contents last
- `--same-as`: the same files in both trees, with the same heading levels

It does not check:
- heading uniqueness, or the "three files" rule
- `"<heading>" in aos-spec/<path>` citations
- whether `aos-spec/<path>` names a real spec folder
- the order of specs
- the topics rule (more than eight rules)
- the ten-row limit on readme Contents
- `.gen` coverage

Run `python3 spec/spec/.exec spec --same-as spec-zh`:
- At first it returned `ok` (exit 0) with one note: `agent/eca/kernel/main.md: 8211 bytes, over the suggested 8192`.
- A re-run later returned exit 1: `agent/mail/main/main.md:60: 8 headings here, 9 in spec-zh`. That is the mail line editing the master mid-run, and spec-zh has not been regenerated yet. It is transient, but it is a real failure at the moment.

## Sizes

| File | Bytes | Limit |
|---|---|---|
| `proto9/spec/agent/eca/kernel/main.md` | 8211 | 8192 |

Nothing else is over its limit:
- no readme over 4 KB
- no other `.md` over 8 KB, in either tree
- no `decl.json` over 8 KB

## Links and citations

Every relative link resolves, and no link jumps more than one level (the checker confirms this).

Every `"<heading>" in aos-spec/<path>` citation (about 400) has a path that exists. The heading search covers the whole spec unit: the readme and its branch folders and `main/`, but not subdomains. Only these citations fail:

| Where | Cites | What is wrong |
|---|---|---|
| `proto9/spec/agent/attention/main.md:7` | `"Calling a name not carried"` in aos-spec/base/ext | No heading by that name anywhere in the tree. The nearest is `base/ext/aspect.md:39` ("When X refuses …") |
| `proto9/spec/spec/writing.md:63` | `"How to split" in [readme.md](readme.md)` | The heading is in `spec/main.md:7`, not in readme.md |
| `proto9/spec/spec/writing.md:79` | `"Order" in [readme.md](readme.md)` | The heading is in `spec/main.md:35` |
| `proto9/spec/impl/std/readme.md:17`, `impl/std/limit/readme.md:11` | "its `impl.md` in aos-spec/llm/kernel" | `llm/kernel` has no `impl.md`; it has the folder `impl/` (`impl/main.md`) |
| `proto9/spec/agent/goal/main.md:19` | per "goal clear" | The heading is "goal done and goal clear" (`goal/main.md:49`) |
| `proto9/spec/proc/kernel/readme.md:7` | "what starts it" in aos-spec/proc | Differs only in case from `proc/main.md:11` "What starts it" (trivial) |

`aos-spec/<path>` used with a page path where a spec folder is meant. writing.md:79 says "write its name … in the form `aos-spec/<path>`", and the examples there are all folders. Each of these resolves only as `<path>.md`:
- `agent/eca/claude/hook.md:13` and `agent/eca/claude/session.md:25`: `aos-spec/agent/eca/guard`
- `agent/eca/claude/hook.md:39` and `agent/eca/timeout.md:15`: `aos-spec/agent/eca/eca-a2a/interrupt`
- `agent/eca/eca-a2a/interrupt.md:7`: `aos-spec/agent/eca/claude/hook`
- `agent/timer/main.md:9`: `aos-spec/base/decl`. writing-decl.md:7 writes the same thing as `aos-spec/base decl`.
- `llm/kernel/as-llm.md:24`: `aos-spec/proc/kernel/log`

## Headings

Spec units are worked out from the Contents rows. A "Subdomain" row starts a new spec; branch folders, `main/` and `impl/` stay in their parent's spec.

- **No heading is in more than three files of one spec.**
- **Rule pages:** no heading appears twice across one spec's rule pages (main and branches, without details or impl). The only exceptions are three topic headings that repeat the rule heading under them, so one heading search finds two places in the same file:
  - `agent/hook.md:81/83` `emit`
  - `agent/hook.md:102/104` `started`
  - `agent/tools-call/main.md:29/31` `tools call`

  structure.md:118 says "A topic is not a rule and is not a detail key", so a `## Details` key with that text matches both the topic and the rule.
- **Topics rule:** structure.md:116 says "more than eight rules is split into topics". Two files break it:
  - `agent/attention/main.md` has 9 `##` rules and no topics.
  - `agent/eca/claude/compact.md` has 10 `##` rules and no topics.

  `spec/writing-decl.md` (10) is a rule file of spec/ and is exempt by `spec/readme.md:7`.

## Contents tables

- Every item of every folder is listed somewhere in its entry. Some items are named in a sentence under the table, not in a row:
  - `agent/timer`: `decl.json` and `test/`
  - `spec/`: the three `.py` files

  structure.md:93 allows this ("List runnable files, `decl.json`, `decl/` and `test/` separately").
- No row points to a missing file.
- **Readme Contents over ten rows:** `proto9/spec/proc/kernel/readme.md` has 11 rows. structure.md:45 says that with "more than ten rows … move it to `index.md`".
- `base/home/decl.json` appeared during the run, and `base/home/readme.md:21` gained its Declaration row at the same time. It is consistent now.
- Readme summaries that disagree with the Contents (a reading result, kept here because it is a listing problem):
  - `agent/eca/readme.md:9` lists the branches and leaves out `guard.md` (`agent/eca/index.md:16`).
  - `agent/compact/readme.md:20` says main-detail covers "the status line", but `agent/compact/main-detail.md` has no such section.

## spec and spec-zh

- **Pairs:** both trees hold the same 205 `.md` files and the same folders. Heading levels matched at the first run; the later mail mismatch is described above.
- **`.gen` coverage:** `proto9/spec-zh/.gen` has 48 lines, the header plus 47 pages. structure-run.md:18 says `.gen` "records … which master file and version each page was made from". The other ~158 zh pages have no record, so nothing tells whether they are stale. The pages are probably older than the tool. LOW.

## Order of specs (mentions of later specs)

The order comes from walking Contents, Subdomain rows only:

base, base/req, base/ext, base/home, proc, proc/hook, proc/kernel, proc/ns, llm, llm/kernel, webchat, agent, agent/{image, goal, compact, tools-call, llm-self, aos-mcp, timer, mail, eca, eca/eca-a2a, eca/claude, eca/kernel, wca, attention}, other, other/peer, impl…

`impl.md` files and Contents rows are left out. spec/main.md:43 says "base tries not to mention any other spec, not even its own subdomains", and :37 says "earlier ones try not to mention later ones". These pages mention a later spec by `aos-spec/` name:

| Earlier page | Mentions |
|---|---|
| `base/call.md:21` | aos-spec/agent (`AOS_AGENT_SELF`) |
| `base/call.md:92-94`, `base/call-help.md:41`, `base/cmd/help.md:7` | aos-spec/llm (tooldef), aos-spec/proc/kernel |
| `base/call-detail.md:15` | aos-spec/agent/mail (delivery program) |
| `base/main.md:36` | `aos-spec/agent/timer-1.0.0` as an example |
| `base/ext/main.md:20` | aos-spec/proc/kernel (`X/kernel/procs/<proc id>`) |
| `base/req/main.md:120` | aos-spec/agent/mail |
| `base/req/top.md:16,28`, `base/req/main-detail-frame.md:49` | aos-spec/proc names (`state`, `log`, `src`, `status`, `ctl`, `cwd`) |
| `proc/ns/kernel.md:93` | aos-spec/agent/mail |
| `proc/kernel/as-kernel.md:7`, `llm/kernel/as-llm.md:7` | aos-spec/agent. These are "as-X" branches about an agent carrying the domain, so the inversion is by design but undeclared. |
| `agent/compact/main.md:7` | aos-spec/agent/timer (timer comes after compact in agent/index.md) |
| `agent/eca/eca-a2a/interrupt.md:7` | aos-spec/agent/eca/claude/hook (claude comes after eca-a2a) |

- **Parent to subdomain:** base names base/req, base/ext and base/home about 30 times, for example `base/call-abi.md`, `base/cmd/req.md` and `base/call.md:39-40`. agent/eca names its subdomains in `as-eca.md:33,41`, `main.md:15`, `main-screen.md:41` and `timeout.md:15,17`.
- **Uncounted cases:** mentions by concept rather than by path name are not counted here. Examples are `base/home/main.md:21` "kernel is a command", and base/req using "kernel, agent". See 02-spec-contradictions-3.md for the ones that matter.
