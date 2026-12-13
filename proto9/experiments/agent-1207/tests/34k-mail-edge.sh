# tests/34k-mail-edge.sh: run.sh section 34k (task 010 exp1, item 1): a letter right at the 1 MiB edge -- written compact (no blank after ":" and ","), it is 13 bytes larger as the mailbox keeps it; the limit counts the size as kept, so a letter of 1048564 bytes as sent is refused and says both sizes and the limit (it was "larger than 1048576 bytes", which a sender with a smaller file could not make sense of), and one that is exactly 1048576 bytes as kept is taken. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 34k. a letter at the 1 MiB edge: the limit counts the size as kept, and the refusal says both sizes"
# edge34k FILE KEPT: a compact letter (7 keys) whose JSON as the mailbox keeps it is KEPT bytes (13 more than as sent)
edge34k() { python3 -c 'import json, sys
d = {"id": 1, "from": "/e/edge", "to": "/y", "at": "t", "status": "DONE", "title": "edge " + sys.argv[2], "text": ""}
d["text"] = "x" * (int(sys.argv[2]) - len(json.dumps(d, ensure_ascii=False).encode()))
assert len(json.dumps(d, ensure_ascii=False).encode()) == int(sys.argv[2])
open(sys.argv[1], "w").write(json.dumps(d, separators=(",", ":")))' "$1" "$2"; }
edge34k "$W/edge34k-in.json" 1048576; edge34k "$W/edge34k-out.json" 1048577
c "34k.1 (the two letters: 1048563 and 1048564 bytes as sent, both under 1 MiB)" [ "$(stat -c %s "$W/edge34k-in.json")" = 1048563 ] && [ "$(stat -c %s "$W/edge34k-out.json")" = 1048564 ]
newagent; R34K=$P; D34K=$R34K/agent/mail/door; waitfor '[ -S "$D34K/.sock" ]' 100
xt "34k.1 1048564 bytes as sent, 1048577 as kept: mail-put -> 1, says both sizes and that the limit counts the size as kept" E1 '^error: mail put: not taken: the letter is 1048564 bytes as sent, but 1048577 bytes as the mailbox keeps it \(its JSON written out again: ", " and ": " between items, numbers such as 1e9 in full\), over the limit of 1048576 bytes, which counts the size as kept ' bash -c '"$0" "$1" < "$2"' "$ME/mail-put" "$R34K" "$W/edge34k-out.json"
c "34k.1 ... no \"larger than 1048576 bytes\" (the sender's file is not)" bash -c '! printf "%s" "$0" | grep -q "larger than"' "$OUT"
xt "34k.1 ... straight on its door's .sock: its own put says the same -> 1" E1 'the letter is 1048564 bytes as sent, but 1048577 bytes as the mailbox keeps it' bash -c '"$0" "$1" put < "$2"' "$C" "$D34K" "$W/edge34k-out.json"
c "34k.1 ... not in the mailbox" bash -c '! "$0" "$1" agent mail ls -a | grep -q "edge 1048577"' "$C" "$R34K"
xt "34k.2 exactly 1048576 bytes as kept (1048563 as sent): mail-put -> 0, taken" 0 '' bash -c '"$0" "$1" < "$2"' "$ME/mail-put" "$R34K" "$W/edge34k-in.json"
N34K=$("$C" "$R34K" agent mail ls -a | grep 'edge 1048576' | cut -f1)
c "34k.2 ... in the mailbox" [ -n "$N34K" ]
c "34k.2 ... mail show -j gives it whole (1048576 bytes of JSON as kept)" bash -c '"$0" "$1" agent mail show -j "$2" | python3 -c "import json, sys; d = json.load(sys.stdin); d = d.get(\"letter\", d); sys.exit(0 if len(json.dumps(d, ensure_ascii=False).encode()) == 1048576 else 1)"' "$C" "$R34K" "$N34K"
