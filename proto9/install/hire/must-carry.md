The rules every brief handed down carries, word for word (aos9-hire must-carry prints them without this line; 12-13).
# Rules this brief carries (word for word; from aos9-hire must-carry)
1. Start each Bash call with cd to your own scratch folder. Never run a command with its cwd in a repo (anything under ~/repo) or above one. Read a repo with your read tools or with git -C <repo> and a read-only subcommand (status, diff, log, show).
2. A file that holds shell commands or dangerous strings: write it with your file-writing tool. Never with a here-doc, echo or printf in the shell.
3. A Bash call that timed out or was moved to the background: check whether it still runs (note its pid). Still running: wait for it, or report its pid. Never write it off as gone.
4. In each Bash call, right after the cd, run:
for v in $(env | grep -o '^AOS[0-9A-Z_]*'); do unset "$v"; done; unset CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN CLAUDE_CODE_SESSION_ID CLAUDE_CODE_BRIDGE_SESSION_ID CLAUDE_CODE_CHILD_SESSION CLAUDE_PID
5. Stop only the processes you started and noted the pid of; never pkill or killall. Never push. Never delete anything outside your scratch folder.
6. Never a bare ls in the shell: write command ls, or use your list tool. Here ls is an alias that has hung a shell twice (12-13).
7. Coin no name a person will see (folder, command, flag, concept word). Need one: stop, report 2-3 candidates and what each holds to whoever sent you; use none until told.
