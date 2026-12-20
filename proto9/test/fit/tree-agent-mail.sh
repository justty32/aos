#!/usr/bin/env bash
# tree-agent-mail.sh: the agent/mail fixture builder: agent-mail, an fsm-text agent (llm on the fake, never a round) with letters in its mailbox.
# The letters come by its delivery program (put) and one sent to itself with --keep.
S3_ID=$(aos req "$R" kernel exec "$H/src/fsm-text") && S3_X=$R/kernel/procs/$S3_ID && obj agent-mail "$S3_X"
waitfor 10 aos req "$S3_X" agent status
aos req "$S3_X" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null 2>&1
s3_put() { printf '%s' "$1" | "$S3_X/agent/mail/.exec" put; }
s3_put '{"id":7,"from":"/x/y","to":"'"$S3_X"'","title":"plain letter","text":"body","zz":{"a":[1,null]}}' >/dev/null
s3_put '{"id":8,"from":"/x/z","to":"'"$S3_X"'","title":"second letter","at":"2026-12-07T14:46:38Z","topic":"tp","status":"DONE"}' >/dev/null
echo body | aos req "$S3_X" agent mail send --keep --to "$S3_X" selfmail >/dev/null
s3_rows() { aos req "$S3_X" agent mail ls -a | wc -l; }
waitfor 10 test "$(s3_rows)" -ge 4
s3_row() { aos req "$S3_X" agent mail ls -a | awk -F'\t' "$1" | grep -q .; }
need agent-mail test "$(s3_rows)" -eq 4
need agent-mail aos req "$S3_X" agent mail ls
need agent-mail s3_row '$2=="in" && $3=="new" && $5=="-" && $6=="plain letter" && NF==6'
need agent-mail s3_row '$2=="in" && $5=="2026-12-07T14:46:38Z" && $6=="second letter" && $7=="tp" && NF==7'
need agent-mail s3_row '$2=="out" && $3=="-" && $6=="selfmail" && NF==6'
need agent-mail s3_row '$2=="in" && $6=="selfmail"'
need agent-mail sh -c 'aos req "$1" agent mail ls -a -j | grep -q "\"zz\"" && aos req "$1" agent mail ls -a -j | grep -q "\"status\""' x "$S3_X"
need agent-mail sh -c 'aos req "$1" agent hook new_mail ls | grep -q "^mail_notify"' x "$S3_X"
need agent-mail test -x "$S3_X/agent/mail/.exec"
