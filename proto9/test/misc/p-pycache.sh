#!/usr/bin/env bash
# p-pycache.sh checks that the installed programs and the internal declaration checker write no new bytecode caches.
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
timeout 10 "$DECL_CHECK" "$W/none" --spec "$W/none" < /dev/null > /dev/null 2>&1
for p in "aos help" "aos which aos" "lib/proc/kernel/kernel help" "lib/agent/agent-src help" \
         "lib/llm/kernel/llm-kernel help" "lib/llm/fake-llm help" "lib/llm/human-llm help" "lib/webchat/webchat help" \
         "lib/agent/timer/timerproc help" "lib/agent/mail/mail-put help" "lib/agent/eca/eca-llm help"; do
  set -- $p; c=$1; shift
  case "$c" in lib/*) c="$W/h/$c";; esac
  timeout 10 "$c" "$@" < /dev/null > /dev/null 2>&1
done
new=$(find "$W/h" "${DECL_CHECK%/*}" \( -name '*.pyc' -o -name __pycache__ \) -newer "$W/stamp" | sed "s|$W/h/||")
if [ -z "$new" ]; then pass=$((pass+1)); echo "PASS no-new-pyc"; else fail=$((fail+1)); echo "FAIL no-new-pyc"; echo "$new" | sed 's/^/  /'; fi
# static: an installed entry (not a .py module) that imports aos_path sets dont_write_bytecode first, so aos_path.py's own cache is not written either
late=$(find "$H/lib" "$H/tool" "$H/src" -type f ! -name '*.py' ! -name '*.pyc' 2>/dev/null | python3 -c '
import re, sys
for f in sys.stdin.read().split("\n"):
    try: t = open(f, encoding="utf-8").read()
    except (OSError, ValueError): continue
    m = re.search(r"^[ \t]*import aos_path\b", t, re.M)
    if m and "dont_write_bytecode" not in t[:m.start()]: print(f)')
if [ -z "$late" ]; then pass=$((pass+1)); echo "PASS entries-set-no-bytecode-before-aos_path"
else fail=$((fail+1)); echo "FAIL entries-set-no-bytecode-before-aos_path"; echo "$late" | sed "s|$H/||; s/^/  /"; fi
# the installer's compile step must not import from the current folder
mkdir "$W/cwd"; printf 'print("PLANTED")\nraise SystemExit(7)\n' > "$W/cwd/compileall.py"
out=$(cd "$W/cwd" && python3 -I - "$W/cwd" <<'EOS' 2>&1
import compileall; print("real")
EOS
)
if [ "$out" = real ] && grep -q 'python3 -I - ' "$HERE/../../install/install-end"; then pass=$((pass+1)); echo "PASS install-compile-isolated"
else fail=$((fail+1)); echo "FAIL install-compile-isolated"; fi
finish
