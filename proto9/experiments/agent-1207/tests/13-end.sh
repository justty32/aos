# tests/13-end.sh: run.sh section 13 (the end: stop everything, nothing left); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 13. the end: stop everything, nothing left"
xt "13.1 kernel ls before the end" 0 '' "$C" "$K" kernel ls
KIDS=$(printf '%s\n' "$OUT" | wc -l)
kill "$KP"; waitfor '! kill -0 $KP 2>/dev/null' 200
c "13.1 the kernel ended on SIGTERM" bash -c "! kill -0 $KP 2>/dev/null"
c "13.1 its $KIDS procs ended with it (put to sleep; subagents too)" waitfor '[ -z "$(procof "$K/kernel/procs/.*")" ]' 200
kill "$SKP" 2>/dev/null; wait "$SKP" 2>/dev/null       # the test .sock servers
sleep 0.5
LEFT=$(pgrep -af "$W|$ME/" | grep -v -e "^$$ " -e 'run\.sh' -e pgrep)
c "13.2 no process left behind" [ -z "$LEFT" ]
[ -n "$LEFT" ] && printf '     left: %s\n' "$LEFT"
echo "     pgrep -af \"<scratch>|<this folder>/\" (but run.sh): ${LEFT:-nothing}"
BUGS=$(find "$W" -name '*log' -type f -exec grep -h ': BUG \|^Traceback' {} + 2>/dev/null)
c "13.3 no handler raised an exception (the servers log a BUG line for one)" [ -z "$BUGS" ]
[ -n "$BUGS" ] && printf '     %s\n' "$BUGS"
