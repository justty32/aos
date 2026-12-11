# test-aos.sh: install/test.sh section 8: the aos command in the installed tree (bin/aos -> lib/aos). Sourced by test.sh after section 7. Not a script of its own.
echo; echo "# 8. the aos command (lib/aos, bin/aos)"
c "8.1 bin/aos is a link into lib/aos, executable; there is no bin/aoscall" \
  bash -c '[ -L "$0/bin/aos" ] && [ -x "$0/bin/aos" ] && [ "$(realpath "$0/bin/aos")" = "$(realpath "$0/lib/aos/aos")" ] && [ ! -e "$0/bin/aoscall" ] && [ ! -L "$0/bin/aoscall" ]' "$H"
c "8.2 lib/aos has aoswire.py, aosreq.py, aosmt.py, aosops.py" bash -c 'for f in aoswire aosreq aosmt aosops; do [ -f "$0/lib/aos/$f.py" ] || exit 1; done' "$H"
c "8.3 lib/aos has no tests/, no test.sh, no __pycache__ (compileall ran after the copy, so none is checked at the copy)" \
  bash -c '[ ! -e "$0/lib/aos/tests" ] && [ ! -e "$0/lib/aos/test.sh" ]' "$H"
c "8.4 the installed agent-1207 finds lib/aos (aoslib.AOS_DIR is realpath of lib/aos)" \
  bash -c '[ "$(python3 -c "import sys; sys.path.insert(0, sys.argv[1] + \"/lib/agent-1207\"); import aoslib; print(aoslib.AOS_DIR)" "$0")" = "$(realpath "$0/lib/aos")" ]' "$H"
OUT=$(aos which ls "$H" 2>&1); rc=$?
[ $rc = 1 ] && ok "8.5 aos which ls \$AOS_HOME -> 1 (a plain folder has no ls)" || no "8.5 aos which ls" "rc=$rc: $OUT"
OUT=$(aos req "$W/nowhere" state 2>&1); rc=$?
[ $rc = 127 ] && ok "8.6 aos req <nothing> state -> 127" || no "8.6 aos req nothing" "rc=$rc: $OUT"
