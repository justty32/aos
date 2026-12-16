This file is the aos namespace spec: run a proc shut in, with only what a list gives it: which paths it sees, which it can write, whether it reaches the network, whether it sees other processes, how much memory and CPU it may use, and which environment variables it gets.

# ns: namespace spec

← [proc](../readme.md)

The domain name of ns is `ns`. A proc's namespace is the world it can see and use; a proc that is not shut in has the same one as what starts it. What starts it can shut it in by a list. The list is a JSON object in which each key is a component that controls one thing, and components combine freely: `fs` (paths), `net` (network), `ps` (processes), `mem` and `cpu` (usage limits), `env` (environment variables).

Shutting a proc in changes no path, and it is still a proc. A proc shut in gives what it starts only what it has itself. If one thing on the list cannot be done, the proc is not started. How a kernel shuts in the procs it starts is in the branch.

Read this if you write a list, build something that starts procs (for example a kernel), or are a proc that wants to know how it is shut in.

This spec needs a system that can set, for one tree of processes, what it sees and how much it may use, without administrator rights. Linux can do all six components: with user, mount, network and pid namespaces and cgroup v2. Other systems can do some of them.

## Why

Procs started on one machine under one account can reach each other's files, the home folder and the network; the only way to stop them is to tell them not to. This spec defines how to write "this one gets only these", so that what starts a proc can shut it in accordingly. How each system and each implementation does it is outside this spec.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Namespace and list (what it is, shutting in, the list), components (`fs` and what it always gives, paths do not change, `net`, `ps`, `mem` and `cpu`, `env`), rules (merging, only narrower, not started when it cannot be done, a proc shut in is still a proc, the record) |
| Details | [main-detail.md](main-detail.md) | Edge cases of some rules in main: how lists and paths are written, what differs by system, a merging example, what is said on failure |
| Branch | [kernel.md](kernel.md) | How a kernel shuts in: `exec --ns`, the shared list `X/kernel/ns.json` (every proc it starts is shut in), the kernel itself is never given away, programs those outside run from P, stopping and starting again, `ls -j`; details at the end of the file |
| Implementation | [impl.md](impl.md) | Not required by the spec: what the standard implementation relies on in each system for each component (bwrap, namespaces, cgroup v2 with a systemd user session, AppContainer, job object), and how nested `mem` and `cpu` come out on Linux |

Runnable files: none.
