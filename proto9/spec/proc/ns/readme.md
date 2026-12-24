This file is the aos namespace spec: run a proc shut in with listed paths, write access, network access, process visibility, memory and CPU limits, and environment variables.

# ns: namespace spec

← [proc](../readme.md)

The domain name is `ns`. A proc's namespace defines what it can see and use. Unless shut in, it shares the namespace of what starts it. What starts it can restrict it using a JSON list with freely combined components: `fs` (paths), `net` (network), `ps` (processes), `ipc` (shared memory outside files), `mem` and `cpu` (usage limits), and `env` (environment variables).

Shutting in changes no paths; the proc remains a proc. It can give things it starts only access it has itself. If any listed restriction cannot be applied, do not start it. The branch covers how a kernel shuts in its procs.

Read this to write a list, build something that starts procs (for example a kernel), or find out how your proc is shut in.

This spec requires system support for controlling one process tree's visibility and usage without administrator rights. Linux supports all six components through user, mount, network, and pid namespaces and cgroup v2. Other systems support some components.

## Why

Procs sharing a machine and account can access each other's files, the home folder, and network; only asking them not to can stop them. This spec defines lists of permitted access so what starts a proc can enforce them. System-specific and implementation-specific mechanisms are outside this spec.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Namespace and list, components (`fs`, paths, `net`, `ps`, `ipc`, `mem`, `cpu`, `env`), merging, nested restrictions, startup failures, proc behavior, and record |
| Details | [main-detail.md](main-detail.md) | List format, system differences, merging example, failure explanations |
| Details, paths | [main-detail-fs.md](main-detail-fs.md) | Path formats, place names, `rest`, devices, what `fs` always gives |
| Branch | [kernel.md](kernel.md) | `exec --ns`, shared `X/kernel/ns.json`, what a list can give of the kernel, programs run from outside, restarting, and `ls -j` |
| Branch, details | [kernel-detail.md](kernel-detail.md) | The finer rules of each section of kernel.md |
| Implementation | [impl.md](impl.md) | Not required by the spec: system mechanisms (bwrap, namespaces, delegated cgroup v2, AppContainer, job object), nested Linux `mem` and `cpu` limits, and where the Windows implementation differs |
| Declaration | [decl.json](decl.json) | Read-only checks of a proc started shut in: `X/ns/list.json` exists and holds keys and values in the formats of the list, `X/ns/` holds only `list.json` and `tmp/`, ns takes no requests. What the proc sees or cannot do inside, and the kernel side (kernel.md), are not asked |

Runnable files: none.
