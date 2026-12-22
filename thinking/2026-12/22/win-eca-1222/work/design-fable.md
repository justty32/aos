Design by fable for win-eca-1222: native eca on Windows, off-screen turns first, then a screen held by our own ConPTY holder behind one seam.

## 1. Screen
Recommend: **own ConPTY holder**, built after off-screen turns work. eca asks tmux for seven verbs only: start (agentecaopen.py:97), up (`agenteca.screen_up`), pids and end (`agentscreen.screen_shut`), text and keys (`ecausage.capture`, `keys`; ecaa2aesc.py:71), attach (`ecascreen.attach`). A holder `eca-screen` answers the same seven as requests on `X/eca/screen/.sock` (pointer file, win-proc/aosnet.py). Why:
- attach is an aos request with stdin open (`L.req_stream`, as eca-attach `forward`): it works from Windows Terminal and from WSL.
- env and cwd go straight to CreateProcess; the `env -u`, `-e` tricks (agentecaopen.py:88-97) go away.
- close is ClosePseudoConsole plus the job (win-kernel/kernjob.py).
- psmux is young, needs PowerShell 7 (Store pwsh escapes the job) and sets TMUX; `-L`, `capture-pane -e`, `send-keys -l` are unconfirmed, and each miss forks a call site.
Fallback: psmux behind the same seam, if E3 passes and E4 fails.

## 2. Words
- open: the agent starts the holder in a job; ConPTY 200x50; the name stays `aos-eca-<sha1>` (eca-attach checks it).
- close: request `end`: ClosePseudoConsole, 5 s, then end the job.
- watch, peek, interject: unchanged (history, files, pipes); `attach_cmd` becomes `aos exec X eca open -a`.
- attach: eca-attach sets the console to raw VT and streams `attach`; the holder resizes once to force a repaint; detach stays Ctrl-] d.
- send while open: only `deliver()` changes (ecaa2awire.py:46-62). Receipts and answers come from hooks reading the prompt text (`ecaa2a.ack_id`), so they hold for any way in. By E2: a named pipe -> write to it as a file; no inbox -> the holder pastes the envelope (bracketed paste, CR) after the `start` event, only with no viewer attached; else blocked as codex is (ecallmscreen.py:35).
- Esc: request `keys` writes one `\x1b`. Off-screen cancel: the job kill, already there.
- /usage: deferred, it needs `text` (pyte); eca-usage says so, exit 1.

## 3. eca-kernel
Not at first: without `--eca-kernel` no extra process starts (eca-run `plain`). Later:
- take: the client is portable already (ecakconn.py:35-44). The server's POLLHUP (ecaktake.py:123) becomes a blocking `recv() == b''`.
- sigtimedwait (eca-run:72) becomes `Popen.wait(0.5)`; nothing to forward: eca-run and the CLI share a job and die together, the connection drops, K frees the slot.
- cgroup becomes a nested job object: `cpu_usec` = user + kernel time, `mem_peak` = PeakJobMemoryUsed, populated = ActiveProcesses > 0.

## 4. Hooks
Git Bash (to confirm in E2): the hook strings are sh, git is installed, pi needs it. What breaks:
- `#!` files: hook and mcp commands (ecaa2aset.py:47-74, `ecaargv.mcp_argv`) must be `python.exe <file> ...`.
- root checks `startswith('/')` (eca-a2a-hook:74, eca-guard-hook:57, eca-run:39) reject `C:\`.
- `fcntl` (ecaa2aevents.py:90): put_event and mark_busy die.
- Tail keeps events.jsonl open while the hook renames over it (ecaa2aevents.py:83): PermissionError.
- `setsid -f` (ecaclaude.py:77-90): absent; the hook must detach itself.
- guard: `os.O_NONBLOCK` (ecaguardstart.py:35), `select` on stdin (eca-guard-hook:42), SIGALRM: it would pass everything silently. On Windows say "cannot be attached" (`ecaguardstart.unattached`): block refuses the start, log warns. Port later, with steps.

## 5. CLIs
1 Claude Code. 2 agy: ACP over pipes; native, the interop branches (ecaagy.py:34-50) do not fire; no screen (ecalib.py:19). 3 codex exec. 4 pi.
Quota: `claude.exe` logs in under %USERPROFILE%\.claude; if that is the WSL subscription, it shares the 5-hour window with every WSL eca.

## 6. Steps
Keep the pinned AOS_COMMIT and shadows, but aos makes seams first so that shadows are small files.
0. E1-E4 (section 8). Windows opus, scratch, haiku.
1. proto9 (aos); unix behaviour unchanged, test/eca stays green:
   a. the seven verbs into `ecascreen.py`; the five callers use it.
   b. `prog_argv(path)` for hook and mcp commands.
   c. one root check for the three `/` tests.
   d. the lock in one module; Tail reopens at each read.
   e. `deliver()` chosen by address form.
2. comp-wsl `win-eca/`: off-screen claude; bump AOS_COMMIT. Test: a fake stream-json CLI (join, cancel kills the tree, session kept), then one haiku turn.
3. comp-wsl: claude's hooks off-screen; agy native.
4. comp-wsl: holder and the Windows `ecascreen.py`: open, close, attach, Esc. Test: a fake TUI; late attach from Windows Terminal and from WSL.
5. comp-wsl: send while open, by E2.
6. proto9: "The Windows implementation" in spec/agent/eca/impl (template proc/ns/impl.md:35-48); main.md:17 reworded.
7. Later: text and /usage, eca-kernel, guard, steps, codex, pi.
User rulings: (a) this replaces win-agent-1221.md:94; (b) which login Windows claude uses; (c) pywinpty in the holder (win-kernel is stdlib-only) or ctypes.

## 7. Fallbacks compared
- WSL eca driving claude.exe: only the pipe path works; hooks would run on Windows with Linux paths. Better only for pipe-only CLIs (agy) or as a stopgap before step 2.
- WSL eca by mail: works today at no cost. Better when the job needs no Windows-native tool and WSL is up. Worse when the agent must run with WSL off, sit in the Windows job and cage, or be watched on the desktop.

## 8. Risks
1. No reachable inbox. E2: start claude with a SessionStart hook that dumps env and `$0`; no model call. It tells the socket's shape and the hook shell.
2. ConPTY: late-attach repaint, first submit lost. E4: a 60-line pywinpty script: start claude, attach late, resize, look for a full redraw; type after `start`; one haiku turn.
3. Drift: a bump costs 0.5-1 day (win-agent-1221.md:76). After step 1, import every module eca-llm needs on Windows Python and count the failures.
E1: `claude -p` stream-json from Popen. E3: the seven tmux calls against psmux.
