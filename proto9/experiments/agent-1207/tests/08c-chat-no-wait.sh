# tests/08c-chat-no-wait.sh: run.sh section 8c (running agent v0.1.0 chat does not just wait either (decide page question 6 b, part 91)); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 8c. running agent v0.1.0 chat does not just wait either (decide page question 6 b, part 91)"
newagent; PC=$P; "$C" "$PC" agent llm set "$ME/fake-llm" --fail
IN=$'c one\nc two\n' xt "8.12 chat, llm failing: a stopped line prints (llm failed: <reason>) and chat reads the next; the last still waits -> 3" T '^\(llm failed: fake-llm: told to fail \(--fail\)\)$' "$C" "$PC" agent chat
c "8.12 ... two notes, then the last line's id (m2)" [ "$(printf '%s\n' "$OUT" | tr '\n' '|')" = "(llm failed: fake-llm: told to fail (--fail))|(llm failed: fake-llm: told to fail (--fail))|m2|" ]
"$C" "$PC" agent llm set "$ME/fake-llm"
IN=$'c three\n' xt "8.12 llm back: the next line takes the stopped ones along; their one answer is printed once -> 0" 0 '^echo: c one \| c two \| c three$' "$C" "$PC" agent chat
c "8.12 ... (one line)" [ "$(lines)" = 1 ]
c "8.12 chat over .sock stays live: each answer is printed before the next line is sent (the trailer hold-back keeps only from a NUL)" python3 -c '
import select, subprocess, sys
p = subprocess.Popen(sys.argv[1:], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
got = []
for q in (b"live one", b"live two"):
    p.stdin.write(q + b"\n"); p.stdin.flush()
    r, _, _ = select.select([p.stdout], [], [], 10)
    got.append(p.stdout.readline() if r else b"(nothing within 10 s)")
p.stdin.close(); rc = p.wait(10)
ok = got == [b"echo: live one\n", b"echo: live two\n"] and rc == 0
print(got, rc) if not ok else None; sys.exit(0 if ok else 1)' "$C" "$PC" agent chat
"$C" "$PC" agent llm set "$ME/fake-llm" --fail
x bash -c "{ printf 'c four\n'; sleep 1; \"$C\" \"$PC\" agent llm set \"$ME/fake-llm\" >/dev/null; printf 'c five\n'; } | \"$C\" \"$PC\" agent chat"
t "8.12 in one chat: line 1 stops, the llm is fixed, line 2 takes it along -> 0" 0 '^\(llm failed: fake-llm: told to fail'
c "8.12 ... then the one answer for both" [ "$(printf '%s\n' "$OUT" | sed -n 2p)" = "echo: c four | c five" -a "$(lines)" = 2 ]
"$C" "$PC" agent hook before_llm add -b "$W/h/always-no" >/dev/null
IN=$'c six\n' xt "8.12 blocked by before_llm: (llm blocked: ...) -> 3" T '^\(llm blocked: the before_llm hook "always-no" blocked it: always-no: not now\)$' "$C" "$PC" agent chat
"$C" "$PC" agent hook before_llm rm always-no; "$C" "$PC" agent ctl cancel >/dev/null
"$C" "$PC" agent llm set "$ME/fake-llm" --fail
( printf 'c seven\n' | "$C" "$PC" agent chat -k > "$W/ck.out" 2>&1; echo "rc=$?" >> "$W/ck.out" ) & CK=$!; BG+=("$CK")
c "8.12 chat -k: its round stops too, but it keeps waiting" waitfor '"$C" "$PC" agent status | grep -qE "^waiting: m[0-9]+ \(their round stopped"'
sleep 1
c "8.12 ... (nothing printed 1 s later)" [ ! -s "$W/ck.out" ]
"$C" "$PC" agent llm set "$ME/fake-llm"
xt "8.12 ... llm back, someone says the next sentence" 0 '^echo: c seven \| wake$' "$C" "$PC" agent ask -t 5 wake
c "8.12 ... chat -k prints that answer and ends 0" waitfor '[ "$(tr "\n" "|" < "$W/ck.out")" = "echo: c seven | wake|rc=0|" ]'
"$C" "$PC" agent hook before_received add -b "$W/h/deny-word" >/dev/null
IN=$'fine one\nforbidden one\nfine two\n' xt "8.12 a refused line: (refused: ...), the others answered -> 1" 1 '^\(refused: not taken: the before_received hook "deny-word" blocked it: deny-word: the word is forbidden\)$' "$C" "$PC" agent chat
c "8.12 ... (fine one, the refusal, fine two)" [ "$(printf '%s\n' "$OUT" | tr '\n' '|')" = "echo: fine one|(refused: not taken: the before_received hook \"deny-word\" blocked it: deny-word: the word is forbidden)|echo: fine two|" ]
"$C" "$PC" ctl stop >/dev/null
