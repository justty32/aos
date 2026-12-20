Item 4 of alt-audit-1220: a defensive security review of proto9, part 2 of 2 (LOW findings, unverified leads, what was checked and found clean).

# 04 — security review of proto9 (part 2)

## LOW

### L1. With `rest:"ro"` or `rest:"open"`, the user's own sockets stay reachable, which is a complete escape

- **Spec:** `proto9/spec/proc/ns/main-detail.md:42` says "`"ro"` and `"open"` do not block requests to visible socks." The spec accepts this, but it understates the cost.
- **Code:** `proto9/lib/proc/ns/nsbwrap.py:112-115`. Only K is covered (`kernns.py:103-104`); a parent kernel's tree and `/run/user/$UID` are not.
- **Attack:** inside a `ro` box, any of these runs a command outside the sandbox:
  - `systemd-run --user sh -c '…'` over `/run/user/$UID/bus`. `connect()` is not blocked by a read-only mount.
  - A request to a parent kernel's `.sock`.
  - `SSH_AUTH_SOCK`.
- **Fix:** always cover `/run/user/$UID` and the parent kernels' trees in `ro`, or have the spec state plainly that `ro` is no boundary.
- **Confidence:** verified by reading.

### L2. Without `"ps"`, a boxed proc can signal its own kernel and every other agent

- **Spec:** `main-detail.md:68` makes this promise only for `ps:"own"`.
- **Code:** `nsbwrap.py:111`.
- **Attack:** `kill -STOP <kernel pid>` (found in `/proc`) freezes the whole tree. This is denial of service.
- **Fix:** default to `ps:"own"` whenever `fs` is set.
- **Confidence:** the sub-reviewer ran `kill -STOP` from inside bwrap against an outside process in a temp setup, and it stopped.

### L3. A proc can rewrite its own `--ns` list file when that file lies somewhere it may write

- **Spec:** `proto9/spec/proc/ns/kernel.md:71` says "If one points inside the old instance, the caller is responsible."
- **Code:** `proto9/lib/proc/ns/kernns.py:24-30` and `nslist.read`. The list is re-read at every start, and `open()` follows links.
- **Attack:** the list sits inside an `rw` path. The proc writes `{"fs":{"rest":"open"}}`, and its next `wake` runs it unconfined.
- **Fix:** refuse a list file that lies under any rw-given path or proc instance of this kernel, or copy the list at `exec`.
- **Confidence:** verified by reading.

### L4. The eca steps secret masker misses common forms

- **Code:** `proto9/lib/agent/eca/steps/ecastepsmask.py:131` (`MASKS`) and `:203` (`mask_str`). The files are written 0600 (`eca-steps-hook:151`), which limits the damage.
- **Input:** I ran `mask_str` in a `mktemp -d`.
  - These come back unmasked: `PASS=hunter2hunter2` and `curl -d {"key":"abcdefghijklmnop12345"} x`.
  - The sub-reviewer also found these unmasked:
    - `export KEY=…`, `AUTH=…`, `GITHUB_PAT=…`
    - `?api%5Fkey=…`
    - `<<<` and heredoc bodies
    - `| base64`
    - an `sk-` key shorter than 12 characters
  - These are masked correctly: `*_API_KEY=` and `--key sk-…`.
- **Fix:** add a JSON `"key"`/`"token"`/`"password"` field rule, the bare words `KEY|AUTH|PASS|PAT` before `=`, and here-strings.
- **Confidence:** verified by running a snippet.

### L5. `oaimask` hides a key only on an exact match

- **Spec:** `proto9/spec/llm/kernel/key.md:24` says "replace any string equal to a key with `***`". The code meets the spec.
- **Code:** `proto9/lib/llm/oaimask.py:43-46`.
- **Input:** an upstream error that echoes the key percent-encoded, split by a newline, or in a different case comes back unmasked to the caller.
- **Fix:** optionally also mask after URL-decoding and after removing whitespace.
- **Confidence:** the sub-reviewer verified this by running a snippet.

### L6. Secrets and prompts end up in argv, which every local account can read in `/proc/*/cmdline`

- **Spec:** `proto9/spec/proc/kernel/exec.md:82` says "A value may be a secret". The kernel keeps values out of its log, but not out of argv.
- **Code:**
  - `proto9/tool/llm/llm-setup:112-113` (`--env NAME=VALUE` passed as argv to `aos req`), and the same in `tool/peer/peer-setup`.
  - `proto9/lib/agent/eca/ecaargv.py:56-76`: the whole system text is passed as argv to claude, codex and pi.
  - `ecallmturn.py:69-70`: pi also gets the user prompt in argv. A prompt over 128 KiB fails with E2BIG.
- **Fix:** add a stdin or file form for `kernel exec --env`, and pass the system text and prompt through stdin or a 0600 file.
- **Confidence:** verified by reading.

### L7. Conversation state is written with the umask's mode, and the run tree is created 0755

- **Spec:** logs must be 0600 (`proto9/spec/proc/log.md:119`). Nothing is said about `save.json`.
- **Code:**
  - `proto9/lib/base/aosfile.py:15` uses `open(tmp,'w')`, so the mode comes from the umask.
  - `proto9/lib/agent/agentsave.py:51` writes `agent/save.json`, which holds the full history and mail.
  - `proto9/lib/proc/kernel/aos-boot:155` uses `os.makedirs(root)`.
  - No `umask` is set at run time; `install/install:27` sets one only for the install.
- **Attack:** with umask 022 and a home folder others can enter (Ubuntu's 0750 with a shared group, or 0755), another account runs `cat …/agent/save.json`.
- **Fix:** `os.umask(0o077)` in `aos-boot` and in the kernel.
- **Confidence:** verified by reading.

### L8. Timer and hook name checks accept one trailing newline

- **Code:**
  - `proto9/lib/agent/timer/timercmds.py:12,114` uses `re.match(r'^…$')`, and `$` matches before a final `\n`.
  - `proto9/lib/proc/hook/prochook.py:13,83,122` and `lib/agent/agentbaseconst.py:11` have the same pattern.
- **Input:** `agent timer add --name "t1\n" …`, sent as a JSON-string argv piece, is accepted. The tab-separated `timer ls` rows (`timercmds.py:145`) then break across lines. This is not a path issue; it lets a caller forge rows in line-oriented output.
- **Fix:** use `fullmatch` (or `\Z`).
- **Confidence:** verified by running a snippet: `'t1\n'` matches.

## Unverified leads

- **setuid bwrap:** the code never passes `--unshare-user`. Where bwrap is setuid, a box without `"ps"` could read `/proc/<kernel pid>/environ` and `/proc/<pid>/root`, which here give EPERM only because of the user namespace.
- **Runtime binds by path:** `kernns.py:116` binds the source folder, `$AOS_HOME` and `lib/` read only by path, so bwrap follows links when it sets up. A proc that can write its own source folder might expose one extra file read only.
- **Webchat token handling:** the token comparison (`wcpage.py:224`) is not constant-time, and `wcconf.read_token` does not check the token file's mode.
- **eca-a2a closing tag:** the escape in `ecaa2awire.py:30-34` is case-sensitive (`</Cross-Session-Message>` is left as it is). Whether Claude Code's parser cares is unknown.
- **`aosfile.write_file` temp file:** the `.name.tmp` file is opened without `O_NOFOLLOW`. I found no unconfined writer into a proc's `P` that uses it (the kernel side uses fds and `O_NOFOLLOW`), so I left it out.

## Checked and found clean

- **Shell and deserialization:** no `shell=True`, `os.system`, `os.popen`, `eval`/`exec`, pickle or `yaml.load` in lib, tool, src or install. Every subprocess gets a list argv.
  - `ecakspawn.py:15,54` passes paths to `sh -c` as positional arguments.
  - `aos.lua:78` quotes with `'…'` and runs a script from `os.tmpname()`, which is mkstemp.
  - tmux `send-keys` uses `-l --` (`ecausage.py:132`).
- **Names used as path parts:**
  - `kernel exec --name` is checked against `NAME_RE` (`kernexec.py:10,26`).
  - Peer addresses use `peeraddr.NAME_RE`/`rel_ok`, so there is no `..` or `/` in a name.
  - Mail spool names are made by the writer (`mailspool.py:141-177`, `O_EXCL|O_NOFOLLOW`, 0600). The reader opens with `O_NOFOLLOW|O_NONBLOCK` through a folder fd.
  - Peer bundle reads use `O_NOFOLLOW` (`peerfile.py:7-28`).
  - Media copies are named by their sha256 (`agentmedia.py:169`).
- **Sockets:**
  - Unix sockets rely on the umask, and `connect` needs write permission on the socket.
  - The p9ft control socket is chmod 0600 (`ctl.py:78`).
  - aos-mcp speaks only over stdio.
  - Webchat binds to 127.0.0.1 only (see M1 for what is still open).
- **Peer git:** `core.hooksPath=/dev/null`, `GIT_TERMINAL_PROMPT=0`, and `clean -fdx` after checkout. The one gap is symlinks (M4).
- **Installer:** `umask 022`, `chmod -R go-w`, a symlinked or non-empty destination is refused, no downloads, no sudo.
- **Key files:** `oaicli`/`llmkconf` refuse a key file that others can read, read it through `fstat`, and remove keys from L's own env.
- **`/tmp`:** only `mkdtemp`, `mkstemp` and `TemporaryFile`; no predictable names.
