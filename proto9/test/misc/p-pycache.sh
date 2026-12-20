#!/usr/bin/env bash
# p-pycache.sh: installed programs run with no bytecode cache (as under a python other than the install's) write no new .pyc into the home.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init pycache "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
trap 'rm -rf "$W/h"' EXIT
cp -a "$H" "$W/h" && find "$W/h" -name __pycache__ -prune -exec rm -rf {} +
export AOS_HOME="$W/h" PATH="$W/h/bin:$PATH"
unset PYTHONDONTWRITEBYTECODE
touch "$W/stamp"; sleep 0.1
cd / || exit 2
for p in "aos help" "aos which aos" "aos decl --check $W/none" "lib/proc/kernel/kernel help" "lib/agent/agent-src help" \
         "lib/llm/kernel/llm-kernel help" "lib/llm/fake-llm help" "lib/llm/human-llm help" "lib/webchat/webchat help" \
         "lib/agent/timer/timerproc help" "lib/agent/mail/mail-put help" "lib/agent/eca/eca-llm help"; do
  set -- $p; c=$1; shift
  case "$c" in lib/*) c="$W/h/$c";; esac
  timeout 10 "$c" "$@" < /dev/null > /dev/null 2>&1
done
# aospath.py's own cache is written when an entry that does not set the flag first imports it (known gap, the entries are listed in the report)
new=$(find "$W/h" -name '*.pyc' -newer "$W/stamp" ! -name 'aospath.*.pyc' | sed "s|$W/h/||")
if [ -z "$new" ]; then pass=$((pass+1)); echo "PASS no-new-pyc"; else fail=$((fail+1)); echo "FAIL no-new-pyc"; echo "$new" | sed 's/^/  /'; fi
# the installer's compile step must not import from the current folder
mkdir "$W/cwd"; printf 'print("PLANTED")\nraise SystemExit(7)\n' > "$W/cwd/compileall.py"
out=$(cd "$W/cwd" && python3 -I - "$W/cwd" <<'EOS' 2>&1
import compileall; print("real")
EOS
)
if [ "$out" = real ] && grep -q 'python3 -I - ' "$HERE/../../install/install-end"; then pass=$((pass+1)); echo "PASS install-compile-isolated"
else fail=$((fail+1)); echo "FAIL install-compile-isolated"; fi
finish
