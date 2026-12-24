fable's text of round 1 of judging the sort of hardrules-1224 (ids: the list as it stood then; the final sort is in ../findings.md).

Cited lines read; nothing run.

## 1. C that is a fixed choice

- **C11** [K6]: no promise. spec/proc/kernel/as-kernel.md:11 says "Any level can carry it; there is no precondition"; the code refuses (agentext.py:20). Case: a service proc running its own workers. The ext list decides. Move to A.
- **C15** [M17]: the promise is not held: attention_core.py:149-151 runs `answer` for any caller. Case: a tree's own user node answered by whoever grew the tree. Who holds the full socket decides (after B2). Owner's ruling.
- **C6**, mem/cpu half [N16]: a choice of systemd. Case: the kernel inside a shut-in tree capping its children (no session bus there). A delegated cgroup decides when there is one.
- **C7**: the caller is the one protected, and `| cat` already gives raw. A caller-side flag decides.
- **C1**: promise right, but the table is code (aos_box.py:12); the install's registry decides.

## 2. Holes

- **A1, A4, B9, one hole: loosening launders.** A shut-in agent writes `P/x/.exec`. Later the owner drops `fs` from the list file (A1; reread at each start), or sets no `--ns` (A4; kernns.py:69-71 then deletes the record), or does `rm --keep` to a folder that no longer matches `.*/kernel/procs/[^/]+` (B9; aos_box.py:11). His next `aos call` there runs the agent's file with his rights: C1 broken. Wording: "an instance once started shut in stays marked, in the kernel's registry and in a kept folder, until someone outside clears it by name; an unreadable record counts as shut in."
- **A1 predicate.** `{"net":"off"}` or `rest: open` with `hide ~/.ssh` loses the treatment: the agent's `.exec`, run by the owner's `aos call`, has the net and `.ssh`. Wording: "untreated only when the list names nothing but `mem`, `cpu`, `env`."
- **A2.** The list has no sock key; socks are paths. The runtime needs `U/.sock` to ask and the llm or kernel sock to work. As worded, the model's shell command gets them: it answers its own ask (B2), or runs `kernel exec` without `--ns` where the kernel's root is listed (C9): out of the box. Wording: "paths as the list gives, minus every instance and kernel folder; socks and net only when named for the shell (tool argv)."
- **A7.** A composer (blueprint, a parent agent) appends requested paths to the file holding its fixed hides: the requester asks `rw` below a hide and gets it. Add: "each give-back is printed at start; hides that must hold go in a file of their own."
- **A8.** A cwd or entry that is `/tmp` itself gives the host's `/tmp`: tmux, ssh-agent, X11 socks, so the whole account. Wording: "below `/tmp` only; `/tmp` itself is refused with a message."
- **B2.** `--from` is the asker's own word (attention_calls.py:53, unchecked). On the ask socket a shut-in agent asks as sibling X; the user's answer goes to X as a user-node letter with the confirm text. Wording: "one ask socket per asker, made by the node; it takes no `--from`."
- **B5.** `--env NODE_OPTIONS`, `LD_PRELOAD`, `PATH`, or `CLAUDE_CODE_DISABLE_CRON=0` (set by ecaclaudellm.py:83; C14), written by whoever may `agent llm set`: guard `block` and cron-off go without a word. Wording: "aos's own names win; with guard `block`, `--env` is refused, as an own `--settings` is."

## 3. D

- **D1** settles by the principle (names in a file at the top root, the three as default), but aos_srv.py:5 records his earlier ruling: one yes/no.
- **D2** is his, and urgent: `top_of` is textual (aos_srv.py:21-33), so a shut-in tree looks for links at an outer top it cannot see.
- The owner's, though sorted elsewhere: A1's line (spec/proc/ns/main-detail.md:44 says only `hidden` with `net off` shuts in; A1 says `hidden` or `ro`); A13's restart inside a paid round (cost: HELD); C15.

## 4. Not worth his time; wrong

- No ruling, do when hit: A14, A15, A16, B12 to B20, C14, C21.
- **A6** wrong: with `rest: open`, a cwd listed `ro` is read only already (kernns.py:125).
- **A10** overstated: `ctl cancel <id>` exists for stopped rounds (agentctl.py:106-109); only inbox messages cannot be taken back.

## 5. First five

1. B2, per-asker socket: every tree agent must reach U.
2. B1: the tree's own user node.
3. A1, with the mark and the narrower predicate.
4. A2 with A3, socks named.
5. The D2 ruling, then A4 with the mark.
