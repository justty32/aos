# tests/nocli.sh: keeps the test scripts (run.sh, install/test.sh, tool/test.sh) from ever reaching a real model CLI (claude, codex, pi: they spend the user's quota) or the live Claude Code session they run under (its inbox socket in the env) and from running with a scratch path too long for a unix socket; sourced by them -- only eca.sh and real.sh call the real CLIs, and they do not source this.
# A test that wants a CLI puts a stand-in of its own first on PATH; one that forgets gets "not on PATH", never the real one.

NOCLI_NAMES='claude codex pi'
NOCLI_SESSION_ENV='CLAUDE_CODE_MESSAGING_SOCKET CLAUDE_CODE_MESSAGING_TOKEN CLAUDE_CODE_SESSION_ID CLAUDE_CODE_BRIDGE_SESSION_ID CLAUDE_CODE_CHILD_SESSION CLAUDE_PID CLAUDECODE'   # a live Claude Code session's own names (its inbox socket, ids, pid; ecalib.FOREIGN_ENV): run from under one, a test must not carry them (line alt-leak-1212)
NOCLI_NEEDED='bash python3 tmux timeout'      # these must still be found once the folders of the CLIs are dropped
NOCLI_MAX=72          # the longest scratch run folder: an eca screen's tmux socket is 34 bytes below it (tmux/tmux-<uid>/aos-eca-<10>), a unix socket path is at most 107 and tmux, unlike aoslib, cannot go around that

# nocli_path WHO: unset NOCLI_SESSION_ENV; drop from PATH every folder that holds one of NOCLI_NAMES; then refuse (2) if
# one is still found or a needed tool went with it. Prints nothing when all is well.
nocli_path() {
  local who=$1 d x np= keep= dirs
  unset $NOCLI_SESSION_ENV
  for x in $NOCLI_NEEDED; do command -v "$x" > /dev/null 2>&1 && keep="$keep $x"; done
  IFS=: read -r -a dirs <<< "$PATH"
  for d in "${dirs[@]}"; do
    [ -n "$d" ] || continue
    for x in $NOCLI_NAMES; do [ -e "$d/$x" ] && continue 2; done
    np=$np${np:+:}$d
  done
  export PATH=$np
  hash -r
  for x in $NOCLI_NAMES; do
    if type -P "$x" > /dev/null 2>&1; then
      echo "$who: refused: a real $x is still on PATH ($(type -P "$x")); tests never call a real model CLI" >&2; return 2
    fi
  done
  for x in $keep; do
    command -v "$x" > /dev/null 2>&1 || { echo "$who: refused: $x shares a PATH folder with a model CLI (dropped from PATH); put it elsewhere" >&2; return 2; }
  done
  return 0
}

# nocli_scratch WHO DIR: refuse (2) if DIR, a run's scratch folder, is too long for the sockets made under it (a socket
# that cannot be made means a screen that does not open, and a test that goes on without it).
nocli_scratch() {
  if [ "${#2}" -gt "$NOCLI_MAX" ]; then
    echo "$1: refused: the scratch folder $2 is ${#2} bytes long, at most $NOCLI_MAX (a unix socket path is at most 107); use a shorter scratch" >&2
    return 2
  fi
  return 0
}
