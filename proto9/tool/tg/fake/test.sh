#!/bin/bash
# test.sh: tg's unit test on the fake Telegram API, a stub aos and a tree made of plain files (no aos running, no network, no model); every check is also shown red once.
# usage: proto9/tool/tg/fake/test.sh DIR      DIR: a scratch folder, new or empty (left for you to look at)
# The checks are in test-line, test-bot, test-serve, test-route, test-keep.sh (sourced in that order); the real-tree test is test-tree.sh.
set -u
[ -n "$BASH_VERSION" ] || { echo "not bash, refuse" >&2; exit 2; }
for v in $(compgen -e | grep '^AOS_'); do unset "$v"; done
[ $# -eq 1 ] || { echo "usage: test.sh DIR" >&2; exit 2; }
mkdir -p "$1" && [ -z "$(ls -A "$1")" ] || { echo "test.sh: $1 is not a new or empty folder" >&2; exit 2; }
D=$(cd "$1" && pwd); TGD=$(cd "$(dirname "$(realpath "$0")")/.." && pwd); TG=$TGD/tg
export PYTHONDONTWRITEBYTECODE=1
. "$TGD/fake/common.sh"
trap 'serve_stop; fake_stop' EXIT

# a tree of plain files: user (with butler under it), repo-aos/{opus,argon,old}, lab/opus
X=$D/tree; U=$X/kernel/procs/user; B=$U/kernel/procs/butler; RA=$X/kernel/procs/repo-aos/kernel/procs; ST=$U/kernel/procs/tg/tg
mk() { mkdir -p "$1/agent"; echo "${2:-running}" > "$1/state"; }
mk "$U"; mk "$B"; mk "$RA/opus"; mk "$RA/argon"; mk "$RA/old" stopped; mk "$X/kernel/procs/lab/kernel/procs/opus"
echo running > "$X/kernel/procs/repo-aos/state"; echo running > "$X/kernel/procs/lab/state"; mkdir -p "$U/agent/mail_copy"
# a stub aos: records each call; mail ls prints $D/box.jsonl; mail send keeps argv and stdin in $D/letters (fails when $D/fail is there)
mkdir -p "$D/home/bin"; cat > "$D/home/bin/aos" <<EOF
#!/bin/bash
echo "\$*" >> "$D/calls"
case "\$*" in
  *"agent mail ls"*) cat "$D/box.jsonl" 2>/dev/null; exit 0;;
  *"agent mail send"*) [ -e "$D/fail" ] && { echo "error: stub refuses"; exit 1; }
     printf '%s\t%s\n' "\$*" "\$(cat)" >> "$D/letters"; echo 7; exit 0;;
esac
exit 1
EOF
chmod 755 "$D/home/bin/aos"; export AOS_HOME=$D/home
line() { "$TG" --env "$D/none.env" line --state "$ST" "$@"; }
rc() { local want=$1; shift; "$@" > "$D/rc.out" 2>&1; [ $? -eq "$want" ]; }
said() { grep -qF -- "$1" "$D/rc.out"; }

for part in line bot serve route keep; do . "$TGD/fake/test-$part.sh"; done
serve_stop; fake_stop
summary
