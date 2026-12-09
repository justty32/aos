#!/bin/sh
# make-human.sh: builds the two examples of this line outside the repo: a source folder "human" (an agent with no model, its llm is human-llm) and a mail-only "userbox" (a folder with agent/mail/.exec only).
# Usage: make-human.sh <dir>   (AOS_HOME set to an installed tree; <dir> must not exist; makes <dir>/human and <dir>/userbox)
# Then: aoscall $K kernel exec <dir>/human   (ack mode; "agent llm set <dir>/human/human-llm --mode park" for the desk)
set -e
[ -n "$AOS_HOME" ] || { echo "make-human.sh: set AOS_HOME"; exit 2; }
[ -n "$1" ] && [ ! -e "$1" ] || { echo "usage: make-human.sh <new dir>"; exit 2; }
HERE=$(dirname "$(realpath "$0")")
mkdir -p "$1"; D=$(realpath -s "$1")
L=$AOS_HOME/lib/agent-1207
# the agent: .exec must be a link (agent-src finds its source folder from argv[0]); agent/llm one line, absolute path
mkdir -p "$D/human/agent/hooks/new_mail/notify"
ln -s "$L/agent-src" "$D/human/.exec"
echo '{"lookup": "shallow"}' > "$D/human/.aosm"
printf 'A human is behind this agent. There is no model.\n' > "$D/human/agent/system.md"
cp "$HERE/human-llm" "$HERE/hu" "$D/human/"
echo "$D/human/human-llm --mode ack" > "$D/human/agent/llm"
# the notice of new mail (mail rule 9); in park mode it puts a round on the desk for every letter: drop it then
ln -s "$L/builtin/mail_notify" "$D/human/agent/hooks/new_mail/notify/mail_notify"
# the mail-only box: put falls down to agent/mail/.exec (mail rule 4), which spools the letter; nothing runs
mkdir -p "$D/userbox/agent/mail"
ln -s "$L/mail-exec" "$D/userbox/agent/mail/.exec"
echo "made $D/human and $D/userbox"
