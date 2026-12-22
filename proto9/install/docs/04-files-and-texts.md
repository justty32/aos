This page explains what each file in `proto9/install` does and how to edit the system prompts and handbook.

English | [繁體中文](04-files-and-texts.zh-TW.md)

← [Index](../README.md) | Covers: Files in this folder and rules for editing these texts | Previous [03-update-and-faq](03-update-and-faq.md) | Next [05-eca-kernel](05-eca-kernel.md)

## Files in this folder

| File | What it does |
|---|---|
| `install` | Installer entry point: checks arguments and the destination folder, creates `bin/ lib/ src/ tool/ doc/`, runs the next three steps in order in the same shell (none runs on its own), and writes `doc/installed-from` |
| `install-copy` | First step: copies `lib/`, the tool pack, `src/` (including system prompts), `doc/`, and `iface/` |
| `install-bin` | Second step: creates `bin/` with one relative link per command to the file of the same name under `lib/`. The names are `aos` or start with `aos-`: `aos`, `aos-kernel`, `aos-boot`, `aos-shutdown`, `aos-mount`, `aos-unmount`, `aos-mcp`, `aos-eca-llm`, `aos-eca-usage`, `aos-llm-kernel`, `aos-webchat`, `aos-webchat-llm`, `aos-layout-check`, `aos-me`, `aos-peer-setup`, `aos-eca-kernel`, `aos-eca-run`. The old transitional links are gone. |
| `install-end` | Last step: precompiles modules, removes write permissions for others, and checks that every tool set in `proto9/tool/` is classified (`install` reports any unclassified sets and exits with code 3) |
| `system.md`, `eca-claude-system.md` | System prompts: the shared prompt for agents with a shell, and the extra text for eca-claude |
| `system-noshell.md` | Shared system prompt for agents without a shell (fsm, wca). The installer copies it as-is to `agent/system.md` in `src/fsm-text`, `src/fsm-image`, and `src/fsm-image-gen`. The example `proto9/example/fsm/agent/system.md` is a copy (examples stay portable and do not link out), as is the first half of `proto9/example/wca/agent/system.md`. Update both examples when changing this file. Authors wire it up themselves in other source folders. |
| `handbook/` | Handbook for agents, installed as `doc/handbook/`. It has an entry page, `readme.md`, and one page for each of thirteen objects in tldr style: an opening sentence, `# what` for what it is, `# req` or `# exec` with a line for each "- Do something:" item, and `# works` for how it works. The `kernel-agent.md` how-to covers starting an agent under yourself. Write only in English. The installer creates `doc/agent.md` as a link to `handbook/readme.md` for agents that still have the old system prompt. Remove it only after all running agents have restarted and the user approves (on the same day as the old-name links are removed in promotion batch 11). Do not list it in `old-names.tsv` (plan: thinking/2026-12/17/handbook-1217). |

## Rules for editing these texts

- Size limits: 200 words for a shared prompt (`system.md` or `system-noshell.md`), 100 words for an agent type's extra text, and 300 words total per agent. The handbook entry page `handbook/readme.md` is limited to 4 KB, and each other page to 8 KB. At the limit, split the page as the spec describes: move text to `<object>-<word>.md` and leave one line pointing to it. A `what` has at most two sentences; a `req` or `exec` heading has at most four action items, two `Mind:` lines, and 900 bytes; a `works` has at most seven steps and 1 KB.
- Put only things that rarely change in system prompts: three commands, a few principles, and where to look (the handbook entry page). Leave out flags, spec headings, and file names other than the entry page. Running agents keep the prompt they started with until they restart.
- Write the handbook only in English. It is the only authoritative copy. For user review, put a separate Chinese translation in the current `thinking/` folder. Do not install it or treat it as authoritative.

How to keep the handbook and the specs in sync (use only these six rules; do not write a check script):

1. **The handbook does not set rules.** If the two disagree, the spec wins (the entry page says so). Fix the handbook if you find a difference. The sentences in `what` and each step in `works` say only what the spec already says.
2. **End each answer with a `Spec:` line, and put a reference after each `works` step.** Use the full form `iface/<file>.md#/<heading>` (relative to `$AOS_HOME`, accepted directly by `json_get`). Give one reference per heading, with no abbreviations or relative Markdown links. To find references when editing a spec section, use `grep -rn '<filename>.md#/<heading>' proto9/install/handbook`.
3. **Use only words and flags listed in that spec section on example lines.** Leave out anything the spec does not list. Do not put a colon followed by a space or a `/` in the action phrase (the file reader uses the phrase as a name). When done, list the names with `json_ls <page>#/req` at depth 2 to check that none were cut short.
4. **Do not copy numbers or defaults.** Thresholds, times in seconds, and limits are in `impl.md`; point to it from the handbook.
5. **Do not write `lib/` paths or prototype names.** Use only command names, `iface/…`, `$AOS_HOME/bin/<command>`, `src/<name>`, and `tool/<pack>/<tool>` (see "Paths pointing in are an interface" in `base/home`).
6. **Update the handbook when editing the spec.** If a file or heading is renamed, update its references. If an action word is added, add an item to the object page. If one is removed, delete the item (see "Headings" in `spec/structure.md`: update every mention).
