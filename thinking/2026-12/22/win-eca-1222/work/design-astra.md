Design by astra for win-eca-1222 (astra could not write into the repo; opus saved its reply here word for word).


**1. Screen choice**

Ship without a screen first. Claude's ordinary turn already uses pipes, not tmux (`ecallmrun.py:13`); this delivers a native agent before solving terminal emulation, desktop access or Claude's private inbox protocol.

Then try **psmux**. Its server/client arrangement fits eca's ownership and attach model better than adding another desktop application. Do not assume compatibility from the executable name. Require private servers, detached creation with correct cwd/env, liveness, capture, literal input, Escape, interactive attach/detach and complete teardown. Check the actual PowerShell dependency and job containment.

Fallback: a small per-screen holder using pywinpty ConPTY and pyte. Continuously drain output, maintain a terminal grid, serve authenticated local capture/input/resize requests, repaint on attach and stream subsequent VT output. One interactive writer; disconnect does not close the CLI. More work, especially Unicode width and terminal queries. Zellij/WezTerm offer neither tmux compatibility nor a smaller dependency than this experiment.

**2. Words**

- `open`: initially refuse before touching session state, like agy (`agentecaopen.py:42`). Later start a private screen with the same session, account, effective system, cwd and MCP as off-screen. Pass argv/env structurally to a Windows launcher, not Unix `env` and `shlex.quote` (`agentecaopen.py:96`).
- `close`: retain busy refusal, conversation and retry of screen-blocked rounds. End only this screen's job, including MCP descendants; monitor spontaneous CLI exit too (`agentscreen.py:81`). Unknown liveness is not evidence of closure.
- `watch` already follows agent history; `peek status` reports actual capabilities and session; `peek usage` returns agent tokens, **not** account quota (`agentecapeek.py:16`, `agentecapeek.py:62`).
- `eca-attach`: print a command the user runs in Windows Terminal on their desktop. Its interactive client attaches to the private server. Do not launch a GUI from the hidden kernel job (`win-kernel/kernjob.py:9`).
- Send while open: default a2a off. Block and retry on closure as for codex/pi. Probe SessionStart's `CLAUDE_CODE_MESSAGING_SOCKET`; if a usable named pipe exists, implement its observed framing behind `deliver` (`eca-a2a/ecaa2awire.py:46`). Require correlated receipt and answer hooks. Never substitute typing a round into someone's input box or resend an uncertain delivery.
- Interject off-screen: preserve stream-json UUID replay/started acknowledgement, not merely successful writes (`ecallmstream.py:69`). Cancel off-screen via the call job. On-screen send one Escape only for our confirmed active turn; a person's Interrupt drops the matching round (`eca-a2a/ecaa2aesc.py:52`).
- `/usage`: enable only after capture tests. Preserve idle, empty-box and busy checks, verify literal `/usage` before Enter, parse settled windows, Escape out (`claude/eca-usage:52`). Prefer a spare unattended screen.

**3. Kernel**

No eca-kernel initially; reject configured `--eca-kernel` rather than silently bypass limits. Later use aosnet's authenticated loopback pointer and hold the take connection; detect EOF with socket readiness, preserving queue, adoption and orphan semantics (`kernel/ecaktake.py:123`). Replace `sigtimedwait`/`waitpid` with process-handle waits and a stop event in the wrapper. The wrapper owns the CLI job; K remains a limiter, not a launcher.

Query job user+kernel CPU and peak job memory before closing its handle (`win-kernel/kernjob.py:18`). Report unavailable readings as unknown. Document Windows commit-memory semantics separately; do not label them Linux cgroup memory.

**4. Hooks**

Use Git Bash for the existing Bash-facing hooks, invoking explicit Windows Python with quoted paths. PowerShell 5.1 is an alternative launcher with separately generated quoting, not a Bash parser. Replace `setsid`, `/proc` ancestry, flock and stdin select/SIGALRM with explicit session identity, Windows file locking and bounded worker reads/timeouts (`guard/eca-guard-hook:33`). Keep session tracking even without a2a (`eca-a2a/ecaa2aset.py:65`). Steps can record other tools; guard must not claim PowerShell coverage. Refuse requested block mode until its hook can actually be installed.

**5. CLIs and accounts**

Claude first, codex next (`exec --json`), then pi with Git Bash; agy via ACP only, not `-p`. Ask which Windows login/config directory, shared quota and concurrency are authorized. Keep account selection identical across both paths; never copy WSL credentials automatically. Scratch trials only, cheapest approved model, no wca development work.

**6. Delivery order**

1. **aos/proto9:** extract screen availability/start/probe/stop/attach/capture/keys behind one module; retain Unix implementations and run existing Linux eca tests. Keep session and retry decisions shared.
2. **comp-wsl:** bump the pin once (`win-proc/install.py:17`), shadow that module with no-screen support. Fix entry bootstrap (`eca-llm:21` assumes Unix root), MCP executable invocation and drive paths. Test fake CLI resume, Unicode, interject, cancellation and MCP grandchildren. User ruling: accept headless first and select account.
3. **comp-wsl:** port hooks; replay fixtures including timeout, `/clear`, concurrent events and Bash denial. Run one approved native round and resume.
4. **comp-wsl:** qualify psmux or holder, then enable screen, usage and independently a2a. Test attach from desktop, crash and restart. User approves terminal dependency and inbound messaging.
5. **comp-wsl:** add other CLIs and optional K when demanded; test quota-one contention, wrapper death and ledger. **aos** documents OS differences and later absorbs proven shared changes.

**7. Fallbacks**

WSL driving `claude.exe` suits Windows-only CLI access with Linux orchestration, as `ecaagy.py:34` does for agy; cwd, MCP and hooks cross the boundary. Mail to an existing WSL eca is cheaper when only delegation matters and Linux tools/account suffice. Neither gives a Windows-owned agent lifecycle.

**8. Three early rejection tests**

- Screen incompatibility: fake TUI under a hidden job; capture Unicode, attach twice, Escape, kill and verify no descendants.
- Inbox incompatibility: inspect scratch SessionStart endpoint and correlate one approved message through Stop; absent or ambiguous means a2a stays off.
- Native process integration: fake CLI starts MCP and a sleeping grandchild in a spaced drive path; cancel mid-stream and verify all exit, with no duplicate accepted sentence.
