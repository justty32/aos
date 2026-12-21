This file holds the per-sub-line part of the wave 2 briefs (line decl-wave2-1221): folders, pages, objects and pitfalls of each of the twelve sub-lines; read it after brief-common.md.

# decl-wave2-1221 / sub-line briefs

← [plan](plan.md)｜[shared part](brief-common.md)

Each sub-line `<sub>` owns: the `test/` of its folders, the one file-table row for `test/` in each folder's readme.md or index.md, `proto9/test/fit/tests-<sub>.tsv`, `proto9/test/fit/tree-test-<sub>.sh`, notes `<sub>.md` here. Pages and T counts are from plan.md §3; the inventory files under `thinking/2026-12/20/decl-all-1220/inventory/` list them per page. Pick the round trips first; skip what plan.md §1 puts out of wave 2 and say so in the notes.

## base

- Folders: `base` (call.md, main-detail.md), `base/req` (main.md, main-detail.md; later*.md only where a word registers a run-later line, else noted), `base/ext` (main.md, main-detail.md). Wave 1: `decl-base-1220`.
- Generic script: `base/ext/test/<name>.sh <ext-name> <level words…>` (ext add, ls shows it, rm, ls no longer shows it, refusals of a bad name); base/ext's own `test/*.json` calls it for X's top. Levels call it later with their own `../` path. Write its usage in the script's header lines.
- base main-detail rules are metatable operations on files: every test probes X's kind first so it fails on `folder`.
- Objects: ext add/rm only on your own `tree-test-base.sh` objects (e.g. a small kernel or proclib proc that has ext at its top).

## proc

- Folders: `proc` (main.md, main-detail.md, pause.md, cwd.md, log.md), `proc/hook` (main.md, main-detail.md). Wave 1: `decl-proc-1220` (proclib does not write X/state; prochook lets a non-`before_` `-b` through: known faults).
- Generic script: `proc/hook/test/<name>.sh <event> <level words…>` (hook add, ls, fire, the hook ran, rm; blockable event refused when the hook says no). Wave 1 checks hooks on `R/D`: read `tree-proc-hookns.sh`.
- Build in `tree-test-proc.sh` a holder that can fire its events on request (a proclib proc with a word that fires), up to 4 objects.

## cmd

- Folder: `base/cmd` (main.md, req.md, shell.md). Wave 1: `decl-cmd-1220` (aos stat without a path does not mean cwd: known fault).
- X is the `aos` executable (`aos-cmd` object). Tests that change files work in a temp folder they make and remove; they still probe X first.
- shell.md: zsh is at /usr/bin/zsh; the checker gives stdin /dev/null, so run zsh in a Python `pty` inside the script. If it cannot be done in ≤10 s per cell, leave shell.md and say why.

## kernel-a

- Folder: `proc/kernel` pages main.md, main-detail.md, exec.md (not the restart pages). Wave 1: `decl-proc-1220`.
- Tests exec, start, stop, kill, rm children of X; X itself is never stopped. Use your own kernel in `tree-test-kernel-a.sh`; child names `decl-test-$$-…`; every child removed in the trap.
- Generic ext script from sub-line base exists: `proto9/spec/base/ext/test/`.

## kernel-b

- Folder: `proc/kernel` pages registry.md, rename.md, log.md, as-kernel.md. Add files beside kernel-a's; the `proc/kernel` cell (all files on one object) stays ≤10 s together with kernel-a's: measure the whole cell.
- as-kernel: an agent carrying `kernel` (wave 1 object `agent-kernel`); make your own in `tree-test-kernel-b.sh` if you add or remove anything.

## agent-main

- Folders: `agent/main` (main.md, ctl.md, llm.md, detail.md), `agent` (from.md, tokens.md). Wave 1: `decl-agent-1220` (mail show prints n, dir first: known fault).
- say/ask/chat now allowed, on fake-llm only, on your own fsm-text agents in `tree-test-agent-main.sh` (copy how `tree-core.sh` builds `agent`). Never ctl stop or restart X (wave 3).

## agent-branch

- Folder `agent`: hook.md, hook-tool.md, park.md, timeout.md (only waits ≤10 s), ext.md. Use the generic hook script of sub-line proc and the ext script of sub-line base where they fit.
- Own agents in `tree-test-agent-branch.sh`.

## agent-sub

- Folders: `agent/mail` (main/main.md, main/send.md, main/event.md), `agent/goal` (main.md), `agent/timer` (main.md, main-detail.md: what `late` does not cover). Do not edit `tests-core.tsv`; the `agent/timer` cell on `agent` must stay ≤10 s with `late` in it, or list timer on your own agent instead.
- Own agents in `tree-test-agent-sub.sh` for mail and goal.

## llm-kernel

- Folder: `llm/kernel` (main.md, queue.md, tokens.md, hook.md, as-llm.md). Not `llm/` top (no decl files), not image-gen. Wave 1: `decl-llm-1220` (`--from` takes a blank name; a button without `--from` prints unknown: known faults).
- Own llm kernel on `fake-llm` in `tree-test-llm-kernel.sh`; never a real model list.

## attention

- Folder: `agent/attention` (main.md, main-user.md, as-attention.md, standard.md; not butler.md). Wave 1: `decl-agentext-1220`.
- Own nodes in `tree-test-attention.sh` (copy `tree-agentext-attention.sh`'s way).

## agentext

- Folders: `agent/compact`, `agent/tools-call`, `agent/llm-self`, `agent/aos-mcp`, `agent/image` (main.md only). Wave 1: `decl-agentext-1220`.
- Own agents in `tree-test-agentext.sh`, fake-llm only.

## eca-lite

- Folders: `agent/eca/kernel` (main.md, queue.md), `agent/eca` top pages: only words that run on the stub CLI (it exits 1 at once: no screen, no turn); `webchat` on the page-less W: hook add/rm, settings, limits, nothing behind send. Wave 1: `decl-eca-1220`, `decl-llm-1220` (webchat part).
- Own objects in `tree-test-eca-lite.sh`; the stub claude first on PATH, as `tree-eca.sh` does.
