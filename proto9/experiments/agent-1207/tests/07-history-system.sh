# tests/07-history-system.sh: run.sh section 7 (running agent v0.1.2: history, system); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 7. running agent v0.1.2: history, system"
newagent; P7=$P
for i in $(seq 25); do IN="line $i" x "$C" "$P7" agent history append; done
xt "7.1 history ls: last 20 by default" 0 "^6${TAB}user${TAB}line 6\$" "$C" "$P7" agent history ls
c "7.1 ... 20 lines" [ "$(lines)" = 20 ]
xt "7.1 ls -a" 0 "^1${TAB}user${TAB}line 1\$" "$C" "$P7" agent history ls -a
c "7.1 ... 25 lines" [ "$(lines)" = 25 ]
xt "7.1 ls -n 3" 0 "^23${TAB}" "$C" "$P7" agent history ls -n 3; c "7.1 ... 3 lines" [ "$(lines)" = 3 ]
xt "7.1 ls N" 0 "^2${TAB}user${TAB}line 2\$" "$C" "$P7" agent history ls 2; c "7.1 ... 1 line" [ "$(lines)" = 1 ]
xt "7.1 ls A-B" 0 "^4${TAB}" "$C" "$P7" agent history ls 2-4; c "7.1 ... 3 lines" [ "$(lines)" = 3 ]
xt "7.1 ls A-" 0 "^25${TAB}" "$C" "$P7" agent history ls 24-; c "7.1 ... 2 lines" [ "$(lines)" = 2 ]
xt "7.1 bad range -> 2" E 'outside' "$C" "$P7" agent history ls 30-40
LONG=$(printf 'x%.0s' $(seq 300))
IN=$LONG x "$C" "$P7" agent history append
xt "7.1 a long one is cut at 200 chars" 0 "^26${TAB}user${TAB}x{200}\.\.\.\$" "$C" "$P7" agent history ls 26
xt "7.1 -l does not cut" 0 "^26${TAB}user${TAB}x{300}\$" "$C" "$P7" agent history ls -l 26
xt "7.1 -j prints one entry per line as JSON" 0 '^\{"role": "user", "text": "line 1"\}$' "$C" "$P7" agent history ls -j 1
IN='as the assistant' xt "7.2 append --role assistant" 0 '^27$' "$C" "$P7" agent history append --role assistant
xt "7.2 ... shown with its role" 0 "^27${TAB}assistant${TAB}as the assistant\$" "$C" "$P7" agent history ls 27
xt "7.3 rm 1-5" 0 '' "$C" "$P7" agent history rm 1-5
x "$C" "$P7" agent history ls -a; c "7.3 ... 22 left, line 1 is old line 6" [ "$(lines)" = 22 -a "$(printf '%s\n' "$OUT" | head -1)" = "1${TAB}user${TAB}line 6" ]
IN='replaced one' xt "7.4 set 1" 0 '' "$C" "$P7" agent history set 1
xt "7.4 ... replaced" 0 "^1${TAB}user${TAB}replaced one\$" "$C" "$P7" agent history ls 1
IN='a summary of 2-20' xt "7.5 summarize 2-20" 0 '' "$C" "$P7" agent history summarize 2-20
x "$C" "$P7" agent history ls -a; c "7.5 ... 4 left, line 2 is the summary" [ "$(lines)" = 4 -a "$(printf '%s\n' "$OUT" | sed -n 2p)" = "2${TAB}user${TAB}a summary of 2-20" ]
xt "7.6 the edits reach the model at the next call" 0 'replaced one / user:a summary of 2-20' "$C" "$P7" agent ask show history
"$C" "$P7" agent tools add "$ME/tools/fail" >/dev/null
x "$C" "$P7" agent ask 'use echo {"text": "hi"}'
x "$C" "$P7" agent ask 'use fail {}'
xt "7.1 --tools brief (default): a call is one line" 0 "${TAB}assistant${TAB}\[call echo\]\$" "$C" "$P7" agent history ls
c "7.1 ... the result says ok" bash -c "printf '%s\n' \"\$0\" | grep -qE '${TAB}tool${TAB}echo: ok\$'" "$OUT"
c "7.1 ... a failed one says failed" bash -c "printf '%s\n' \"\$0\" | grep -qE '${TAB}tool${TAB}fail: failed\$'" "$OUT"
xt "7.1 --tools full" 0 "${TAB}tool${TAB}error \(exit 3\): boom\$" "$C" "$P7" agent history ls --tools full
c "7.1 ... calls shown in full" bash -c "printf '%s\n' \"\$0\" | grep -q 'calls=\[{\"id\"'" "$OUT"
xt "7.1 --tools skip" 0 "${TAB}assistant${TAB}tool results: hi\$" "$C" "$P7" agent history ls --tools skip
c "7.1 ... no tool lines, no call-only lines" [ -z "$(printf '%s\n' "$OUT" | grep -E "${TAB}tool${TAB}|\[call")" ]
xt "7.7 agent system" 0 '^You are alice' "$C" "$P7" agent system
IN='PIRATE mode' xt "7.7 agent system set (stdin)" 0 '' "$C" "$P7" agent system set
xt "7.7 ... printed" 0 '^PIRATE mode$' "$C" "$P7" agent system
xt "7.7 ... and used at the next call" 0 '^system=PIRATE mode$' "$C" "$P7" agent ask show system
