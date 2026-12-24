# mv_move.sh: part of mv.sh: (1) a paused agent moved while letters keep coming, (2) a proc named by an llm line and a srv link, (3) a sub-kernel.
new_agent "$R" a --log log --env FOO=bar
chk ask-before '^echo: one' "$(A "$P/a" agent ask one)"
A "$P/a" agent timer add --name tt --after 1h -- "$H/tool/base/now/.exec" >/dev/null || die timer failed
next() { python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["timers"][0]["next"])' "$1/agent/timer/list.json"; }
T0=$(next "$P/a"); I0=$(stat -c %i "$P/a"); first() { A "$1" agent history ls -a | head -2 | cut -f2,3; }
H0=$(first "$P/a")
A "$P/s" agent mail send --to "$P/a" pre >/dev/null || die pre-letter failed
rm -f "$W/stop"; : >"$W/ok"; : >"$W/failed"
( i=0; while [ ! -e "$W/stop" ]; do i=$((i+1)); d=$P/a; [ -e "$d" ] || d=$N/b
    if A "$P/s" agent mail send --to "$d" "L$i" >>"$W/send.txt"; then echo "L$i" >>"$W/ok"; else echo "L$i" >>"$W/failed"; fi; done ) &
LB=$!
sleep 1
out=$(A "$P/a" agent ctl pause -t 60); chk move-pause '^0$' "$?"
chk move-paused '^paused$' "$(A "$P/a" agent status | head -1)"
sleep 1      # letters arrive while it is paused
chk move-paused-still '^paused$' "$(A "$P/a" agent status | head -1)"
out=$(M --stop "$P/a" "$N/b"); rc=$?
sleep 1; touch "$W/stop"; wait $LB
printf '%s\n' "$out" >"$W/move-a.out"
chk move-exit '^[01]$' "$rc"
chk move-steps '^9/9 ' "$out"
chk move-new-old 'there gone' "$(has "$N/b") $(has "$P/a")"
chk move-old-entry '^kn s $' "$(ids "$R")"
chk move-new-entry '^b $' "$(ids "$KN")"
chk move-inode "^$I0\$" "$(stat -c %i "$N/b")"
chk move-env '"FOO": "bar"' "$(entry "$KN" b env)"
chk move-log '^"log" there$' "$(entry "$KN" b log) $(has "$N/b/log")"
up "$N/b"
chk move-history-had '^user.one$' "$(printf '%s\n' "$H0" | head -1)"
chk move-history '^same$' "$([ "$H0" = "$(first "$N/b")" ] && echo same || first "$N/b")"
chk move-timer-next "^$T0\$" "$(next "$N/b")"
chk move-timer-listed 'tt' "$(A "$N/b" agent timer ls)"
chk move-not-paused '^(idle|busy)$' "$(A "$N/b" agent status | head -1)"
chk ask-after '^echo: (.* \| )?two' "$(A "$N/b" agent ask two)"
for i in $(seq 100); do letters "$N/b" 'L[0-9]+' | sort >"$W/got"; [ -z "$(comm -23 <(sort "$W/ok") "$W/got")" ] && break; sleep 0.1; done
echo "letters: sent-ok $(wc -l <"$W/ok") failed $(wc -l <"$W/failed") arrived $(wc -l <"$W/got")"
chk letters-some '^[1-9]' "$(wc -l <"$W/ok")"
chk letters-none-lost '^$' "$(comm -23 <(sort "$W/ok") "$W/got" | tr '\n' ' ')"
chk letters-once '^$' "$(uniq -d "$W/got" | tr '\n' ' ')"
chk letters-failed-not-in '^$' "$(comm -12 <(sort "$W/failed") "$W/got" | tr '\n' ' ')"
chk letter-pre '^pre$' "$(letters "$N/b" pre)"
sort "$W/send.txt" | sed 's/[0-9]\+/N/g' | sort | uniq -c | sort -rn | head -4 | sed 's/^/  send said: /'

# (2) a fsm-text used as an llm: named in another agent's llm line, and a kernel/srv link to it
new_agent "$R" m
new_agent "$R" q
A "$P/q" agent llm set "$H/bin/aos" req "$P/m" llm call work >/dev/null || die llm-q failed
mkdir -p "$R/kernel/srv"; ln -s ../procs/m "$R/kernel/srv/role"
out=$(M --stop "$P/m" "$N/m2"); rc=$?
chk llm-exit '^1$' "$rc"
chk llm-step7 '^7/9 links repointed$' "$out"
chk llm-left '^aos-mv: moved; left: aos-refs exit 1' "$out"
chk llm-listed "^unknown.no.$R.kernel/srv/role#" "$out"
chk llm-advice "edit that and run aos-link; else make the link again by hand; the new path is $N/m2\$" "$out"
chk llm-link '^\.\./procs/m$' "$(readlink "$R/kernel/srv/role")"
words() { python3 -I -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1]))["llm"][1:]))' "$1/agent/save.json"; }
chk llm-line "^req $N/m2 llm call work\$" "$(words "$P/q")"
rm "$R/kernel/srv/role"

# (3) a sub-kernel with a child agent
A "$R" kernel exec --name g "$H/src/kernel" >/dev/null || die exec-g failed
up "$P/g"; new_agent "$P/g" c
chk child-ask '^echo: keepme' "$(A "$P/g/kernel/procs/c" agent ask keepme)"
new_agent "$P/g" old; A "$P/g/kernel/procs/old" agent timer add --name past --after 1s -- "$H/tool/base/now/.exec" >/dev/null
A "$P/g" kernel kill old >/dev/null; sleep 1      # a stopped child with a passed timer and "stopping" as its status: no reason to refuse
out=$(M --stop "$P/g" "$N/g2"); rc=$?
chk kernel-exit '^0$' "$rc"
[ "$rc" = 0 ] || printf '%s\n' "$out" | sed 's/^/  | /'
up "$N/g2"; up "$N/g2/kernel/procs/c"
chk kernel-child-history 'keepme' "$(A "$N/g2/kernel/procs/c" agent history ls -a)"
chk kernel-child-ask '^echo: again' "$(A "$N/g2/kernel/procs/c" agent ask again)"
chk kernel-old-gone '^gone$' "$(has "$P/g")"
