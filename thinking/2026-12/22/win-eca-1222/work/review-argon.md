Short review by argon for win-eca-1222 (its reply, saved by opus word for word).

### Picks

1. **Screen backend — Fable (own `pywinpty` ConPTY holder; defer `pyte` until `/usage`).** `eca` needs only 7 verbs. `psmux` needs PowerShell 7 (Store `pwsh` escapes jobs, `facts.md:18,25`), sets `TMUX`, has unconfirmed `-L`/`capture-pane -e`/`send-keys -l`, and its daemon fights `KILL_ON_JOB_CLOSE`. A small holder keeps the CLI in a controlled job, passes env/cwd cleanly to `CreateProcess`, and streams `attach` from Windows Terminal or WSL. (Still run E3/E4 early.)
2. **Send-while-open without inbox — Astra (never paste into the input box; keep a2a off).** ConPTY has capability-query and first-submit-lost races (`facts.md:27`); pasting corrupts user drafts/modals and races viewer attach. Blocking while open and retrying on close already matches `codex`/`pi` (`ecallmscreen.py:35`); enable a2a only if E2 finds a usable named pipe.
3. **`--eca-kernel` before port — Astra (reject).** Silently falling back to `plain` bypasses configured limits, violating no-silent-drop (same reason fable §4 refuses `guard` block mode). Fail fast instead.

### Holes both missed

1. **`agy` breaks natively in [ecaagy.py](file:////wsl.localhost/Ubuntu/home/guanyu/repo/aos/proto9/lib/agent/eca/ecaagy.py):**
   - `mcp_servers()` (`:41`): without `WSL_DISTRO_NAME`, it passes `#!` script `E.AOS_MCP` directly to `agy.exe`, which `CreateProcess` cannot run (fable's `prog_argv` missed `ecaagy.py`); must pass `sys.executable` + `[E.AOS_MCP, root]`.
   - `Acp` (`:66,126`): bypasses `ecallmrun.spawn` (no job / `CREATE_NO_WINDOW`) and `close()` only `p.kill()`s `agy.exe`, stranding `aos-mcp`/children on cancel.
   - Shared daemon: `agy.exe` uses one per-user background server and `%USERPROFILE%\.gemini\antigravity-cli`, shared with WSL `argon` (shared quota and server restarts); test concurrent `agy acp` turns before enabling.
2. **UTF-8 on Chinese Windows (`cp950`):** enforce `PYTHONUTF8=1` and explicit `utf-8` on all CLI/hook/MCP pipes, or non-ASCII mail/prompts break.
3. **Screen job ownership:** state whether `eca-screen` runs in the agent's `KILL_ON_JOB_CLOSE` job (agent crash kills screen) or its own job (needs orphan cleanup).
