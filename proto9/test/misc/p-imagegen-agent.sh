#!/usr/bin/env bash
# p-imagegen-agent.sh: an agent takes in the pictures a model returns: copied into X/agent/media/, recorded, printed after the answer, refused when bad, shown as "not kept" without image.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init imagegen-agent "$1" "$2"
rm -rf "$W"; mkdir -p "$W/sp"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
chk() {   # chk NAME WANT-REGEX GOT
  if printf '%s' "$3" | grep -Eq "$2"; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf '  want /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
nochk() {   # nochk NAME UNWANTED-REGEX GOT
  if printf '%s' "$3" | grep -Eq "$2"; then fail=$((fail+1)); echo "FAIL $1"; printf '  unwanted /%s/\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'
  else pass=$((pass+1)); echo "PASS $1"; fi
}
eq() {   # eq NAME WANT GOT
  if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"; else fail=$((fail+1)); echo "FAIL $1"; printf '  want: %s\n  got: %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
aos-boot "$R" >/dev/null 2>&1 || { echo "FAIL boot"; echo "imagegen-agent: 0 pass, 1 fail"; exit 1; }
R=$(realpath "$R")
FAKE=$H/lib/llm/fake-llm
start() {   # start SRC -> the agent's endpoint (its log is PROC/log), its llm the fake one, with a hook on done and llm_failed writing $W/ev-<event>.log
  local k x i; k=$(aos req "$R" kernel exec --log log "$1") && x=$R/kernel/procs/$k
  for i in $(seq 100); do aos req "$x" agent status >/dev/null 2>&1 && break; sleep 0.1; done
  aos req "$x" agent llm set "$FAKE" fake >/dev/null 2>&1
  for e in done llm_failed; do aos req "$x" agent hook $e add -- "$W/hook.sh" >/dev/null 2>&1; done
  echo "$x"
}
printf '#!/bin/sh\ncat >> "%s/ev-$AOS_HOOK_EVENT.log"; echo >> "%s/ev-$AOS_HOOK_EVENT.log"\n' "$W" "$W" > "$W/hook.sh"; chmod +x "$W/hook.sh"
X=$(start "$H/src/fsm-image-gen")
A() { aos req "$X" agent "$@"; }
lastev() { python3 -I -c 'import sys,json; print(json.dumps([json.loads(l) for l in open(sys.argv[1]) if l.strip()][-1]))' "$W/ev-$1.log"; }
asst() {   # asst [N]: the Nth assistant entry (the last by default) as JSON
  A history ls -a -j | python3 -I -c '
import sys, json
es = [json.loads(l) for l in sys.stdin if l.strip()]
print(json.dumps([x for x in es if x["role"] == "assistant"][int(sys.argv[1])]))' "${1:--1}"
}
mcount() { ls "$X/agent/media" 2>/dev/null | grep -vc '^\.'; }
IMG="^\[image png [0-9]+B $X/agent/media/[0-9a-f]{16}\.png\]$"

# ----- the folder: one line starts it, its llm line names the capability -----
chk src-llm 'smart-and-can-draw-image' "$(aos exec "$H/src/fsm-image-gen" agent llm </dev/null 2>&1)"
chk src-ext-image '^image$' "$(A ext ls)"
eq src-same-as-fsm-image "$(diff -r "$H/src/fsm-image" "$H/src/fsm-image-gen" | grep -v '^diff\|^[<>-]\|^[0-9]' | tr -d '\n')" ""

# ----- taken in: copied, recorded, printed, in done -----
ID=$(A say 'drawpic one'); out=$(A listen "$ID"); rc=$?
eq draw-rc 0 "$rc"
chk draw-text-then-line "^echo: .*drawpic one
\[image png [0-9]+B $X/agent/media/[0-9a-f]{16}\.png\]\$" "$out"
P1=$(printf '%s\n' "$out" | sed -n 's/^\[image png [0-9]*B \(.*\)\]$/\1/p' | head -1)
eq draw-listen-again "$out" "$(A listen "$ID")"
eq draw-copy-mode "-r--r--r--" "$(stat -c %A "$P1" 2>/dev/null)"
eq draw-no-tmp-left 0 "$(ls -A "$X/agent/media" | grep -c '\.tmp$')"
eq draw-llm-file-left 1 "$([ -n "$(ls "${TMPDIR:-/tmp}/aos-fake-media-$(id -u)/" 2>/dev/null)" ] && echo 1)"
e=$(asst)
chk draw-history-media "\"media\": \[\{\"type\": \"image\", \"mime\": \"image/png\", \"path\": \"$P1\", \"bytes\": [0-9]+\}\]" "$e"
nochk draw-history-no-name '"name"' "$e"
nochk draw-history-text-clean '\[image png' "$(printf '%s' "$e" | python3 -I -c 'import sys,json; print(json.load(sys.stdin)["text"])')"
chk draw-ls-mark-no-name "^[0-9]+.assistant.\[image png [0-9]+B\] echo:" "$(A history ls -a | tail -1)"
sleep 0.5
ev=$(lastev done)
chk draw-done-media "\"media\": \[\{\"type\": \"image\", \"mime\": \"image/png\", \"path\": \"$P1\"" "$ev"
chk draw-done-answer-line '"answer": ".*\\n\[image png ' "$ev"
chk draw-next-sees-image '\[image image/png [0-9]+B\]' "$(A ask 'what did you draw')"
# a copy goes with its last entry: two entries of one picture share a copy
c0=$(mcount); n=$(A history ls -a | grep -n '^[0-9]*.assistant.\[image' | head -1 | cut -d: -f1)
A history rm "$n" >/dev/null 2>&1; sleep 0.3
eq draw-rm-entry-drops-copy "$((c0 - 1))" "$(mcount)"
A ask 'drawpic' >/dev/null; A ask 'drawpic' >/dev/null; c0=$(mcount)
n=$(A history ls -a | grep -n '^[0-9]*.assistant.\[image' | head -1 | cut -d: -f1)
A history rm "$n" >/dev/null 2>&1; sleep 0.3
eq draw-shared-copy-kept "$c0" "$(mcount)"
n=$(A history ls -a | grep -n '^[0-9]*.assistant.\[image' | head -1 | cut -d: -f1)
A history rm "$n" >/dev/null 2>&1; sleep 0.3
eq draw-shared-copy-goes-with-the-last "$((c0 - 1))" "$(mcount)"
A history rm 1- >/dev/null 2>&1      # the users' words of the entries taken out would ride into the next reply
out=$(A ask 'drawpic 2'); n=$(printf '%s\n' "$out" | grep -Ec "$IMG")
eq draw-two-lines 2 "$n"
eq draw-two-recorded 2 "$(asst | python3 -I -c 'import sys,json; print(len(json.load(sys.stdin)["media"]))')"
A ask 'plain words' >/dev/null
nochk draw-no-media-in-done '"media"' "$(lastev done)"
c0=$(mcount); A history append --role user 'x' >/dev/null
eq draw-copies-survive-save "$c0" "$(mcount)"
# ----- a bad picture: the whole reply does not count -----
h0=$(A history ls -a | wc -l); c0=$(mcount); t0=$(A tokens -j | python3 -I -c 'import sys,json; print(json.load(sys.stdin)["total"]["calls"])')
out=$(A ask 'badpic please'); rc=$?
eq badpic-rc 3 "$rc"
sleep 0.3
ev=$(lastev llm_failed)
chk badpic-exit-0 '"exit": 0' "$ev"
chk badpic-reason "the llm's reply image 1: " "$ev"
nochk badpic-reason-no-flag-word '"reason": "--image' "$ev"
eq badpic-nothing-copied "$c0" "$(mcount)"
eq badpic-no-assistant-entry "$((h0 + 1))" "$(A history ls -a | wc -l)"
eq badpic-usage-counted "$((t0 + 1))" "$(A tokens -j | python3 -I -c 'import sys,json; print(json.load(sys.stdin)["total"]["calls"])')"
A ctl cancel >/dev/null 2>&1

# ----- the summary reply with a picture is a failure -----
h0=$(A history ls -a | wc -l); c0=$(mcount)
out=$(A compact --keep 1 sumpic 2>&1); rc=$?
eq sumpic-rc 1 "$rc"
chk sumpic-reason 'has images' "$out"
eq sumpic-history-same "$h0" "$(A history ls -a | wc -l)"
eq sumpic-nothing-copied "$c0" "$(mcount)"

# ----- across models: one that draws, one that only sees, one that takes only text -----
A ask 'drawpic' >/dev/null
A llm set "$FAKE" >/dev/null 2>&1
chk see-keeps-images '\[image image/png [0-9]+B\]' "$(A ask 'what is in your history')"
A llm set "$FAKE" --no-media >/dev/null 2>&1
out=$(A ask 'now only words'); rc=$?
eq text-only-rc 3 "$rc"
chk text-only-says-why 'carries images' "$out"
ID=$(printf '%s\n' "$out" | tail -1)
A llm set "$FAKE" fake >/dev/null 2>&1
A ctl retry >/dev/null 2>&1
chk text-only-fixed '^echo: ' "$(A listen "$ID")"

# ----- an agent without image: the text and calls go on, each picture a "not kept" line, also in the log -----
Y=$(start "$H/src/fsm-text"); B() { aos req "$Y" agent "$@"; }
out=$(B ask 'drawpic'); rc=$?
eq noimage-rc 0 "$rc"
FM=${TMPDIR:-/tmp}/aos-fake-media-$(id -u)
L="^\[image png [0-9]+B $FM/[0-9a-f]+\.png not kept: this agent does not carry the extension image"
L="$L \(\"$Y agent ext add image\" takes it on\); the file stays there at least one hour\]\$"
chk noimage-line "$L" "$(printf '%s\n' "$out" | tail -1)"
chk noimage-text '^echo: ' "$out"
chk noimage-in-log 'not kept: this agent does not carry the extension image' "$(cat "$Y/log")"
eq noimage-no-media-in-history 0 "$(B history ls -a -j | grep -c '"media"')"
eq noimage-no-folder 0 "$([ -e "$Y/agent/media" ] && echo 1 || echo 0)"
nochk noimage-not-a-failure 'llm failed' "$out"
B ask 'drawpic 2' >/dev/null; rc=$?
eq noimage-second-ok 0 "$rc"

# ----- one-shot: checked, not copied; the llm's own path is printed -----
cp -a "$H/src/fsm-image-gen" "$W/s1"; printf '%s --model fake\n' "$FAKE" > "$W/s1/agent/llm"
out=$(aos exec "$W/s1" agent ask drawpic </dev/null 2>&1); rc=$?
eq oneshot-rc 0 "$rc"
chk oneshot-original-path "^\[image png [0-9]+B $FM/[0-9a-f]+\.png\]\$" "$(printf '%s\n' "$out" | tail -1)"
eq oneshot-no-folder 0 "$([ -e "$W/s1/agent/media" ] && echo 1 || echo 0)"
out=$(aos exec "$W/s1" agent ask badpic </dev/null 2>&1); rc=$?
eq oneshot-badpic-rc 1 "$rc"
chk oneshot-badpic-reason "the llm's reply image 1: " "$out"

# ----- a scripted model (sllm.py): replies as written in $W/sq/reply.N, every request kept in $W/sq/req.N -----
mkdir -p "$W/sq"
cat > "$W/sllm.py" <<'EOS'
import json, os, sys
d = sys.argv[1]
n = int(open(d + '/n').read()) + 1 if os.path.exists(d + '/n') else 1
open(d + '/n', 'w').write(str(n))
open(f'{d}/req.{n}', 'w').write(sys.stdin.read())
if os.path.exists(f'{d}/fail.{n}'):
    print('sllm: told to fail'); sys.exit(1)
f = f'{d}/reply.{n}'
print(open(f).read() if os.path.exists(f) else json.dumps({'text': f'plain {n}'}))
EOS
python3 -I -c '
import struct, zlib, sys
def ch(t, b): return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xffffffff)
for name, c in (("a", b"\xff\x00\x00"), ("b", b"\x00\xff\x00")):
    open(sys.argv[1] + "/" + name + ".png", "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(b"\x00" + c)) + ch(b"IEND", b""))
' "$W/sp"
PA=$W/sp/a.png; PB=$W/sp/b.png; SZ=$(stat -c %sB "$PA")
sq() {   # sq RESET: a fresh script folder
  rm -rf "$W/sq"; mkdir -p "$W/sq"
}
reply() {   # reply N TEXT CALLS-JSON PATH...: reply.N with those pictures (its "bytes" the real size)
  local n=$1 t=$2 c=$3; shift 3
  python3 -I -c '
import sys, json, os
a = sys.argv
print(json.dumps({"text": a[2], "calls": json.loads(a[3]), "media": [{"type": "image", "mime": "image/png", "path": x,
                  "bytes": os.path.getsize(x)} for x in a[4:]]}))' "$n" "$t" "$c" "$@" > "$W/sq/reply.$n"
}
Z=$(start "$H/src/fsm-image-gen"); C() { aos req "$Z" agent "$@"; }
C llm set /usr/bin/python3 "$W/sllm.py" "$W/sq" >/dev/null 2>&1

# one round, two replies with pictures: the lines of both follow the last answer
sq; reply 1 'first' '[{"id":"c1","name":"now","args":{}}]' "$PA"; reply 2 'second' '[]' "$PB"
out=$(C ask 'go'); rc=$?
eq merge-rc 0 "$rc"
paths() { C history ls -a -j | python3 -I -c 'import sys,json; print("\n".join(m["path"] for l in sys.stdin for m in json.loads(l).get("media") or []))'; }
eq merge-lines-after-last-answer "second
$(paths | sed "s/^/[image png $SZ /; s/\$/]/")" "$out"
chk merge-done-two-media '"media": \[\{.*\}, \{.*\}\]' "$(lastev done)"
# the same, but the second call fails: the round stops, ctl retry runs it, the first picture still follows the answer
sq; reply 1 'first' '[{"id":"c1","name":"now","args":{}}]' "$PA"; touch "$W/sq/fail.2"; reply 3 'after retry' '[]'
out=$(C ask 'go again'); rc=$?
eq stall-rc 3 "$rc"
ID=$(printf '%s\n' "$out" | tail -1)
C ctl retry >/dev/null 2>&1
out=$(C listen "$ID")
chk stall-retry-answer '^after retry
\[image png [0-9]+B .*/agent/media/[0-9a-f]{16}\.png\]$' "$out"
# a text-less reply with a picture is answered with the line alone; the next call is given the picture
sq; reply 1 '' '[]' "$PA"
out=$(C ask 'only a picture')
chk picture-only "^\[image png [0-9]+B $Z/agent/media/[0-9a-f]{16}\.png\]\$" "$out"
# bad replies: a relative path, a missing file, too many pictures, "media" that is not a list
sq; python3 -I -c 'import json; print(json.dumps({"text":"x","media":[{"type":"image","mime":"image/png","path":"rel/a.png"}]}))' > "$W/sq/reply.1"
out=$(C ask 'rel'); chk bad-relative "the llm's reply image 1: .*not the absolute path" "$out"; C ctl cancel >/dev/null 2>&1
sq; python3 -I -c 'import json; print(json.dumps({"text":"x","media":[{"type":"image","mime":"image/png","path":"/nonexistent/a.png"}]}))' > "$W/sq/reply.1"
out=$(C ask 'missing'); chk bad-missing "the llm's reply image 1: .*/nonexistent/a.png" "$out"; C ctl cancel >/dev/null 2>&1
sq; python3 -I -c 'import sys,json; print(json.dumps({"text":"x","media":[{"type":"image","mime":"image/png","path":sys.argv[1]}]*9}))' "$PA" > "$W/sq/reply.1"
out=$(C ask 'many'); chk bad-too-many 'too many images: 9' "$out"; C ctl cancel >/dev/null 2>&1
sq; echo '{"text":"x","media":"a.png"}' > "$W/sq/reply.1"
out=$(C ask 'notlist'); chk bad-not-list 'that is not a list' "$out"; C ctl cancel >/dev/null 2>&1
# the second picture is bad: the first is not copied either
c0=$(ls "$Z/agent/media" 2>/dev/null | wc -l)
sq; python3 -I -c '
import sys, json
m = lambda p: {"type": "image", "mime": "image/png", "path": p}
print(json.dumps({"text": "x", "media": [m(sys.argv[1]), m(sys.argv[2])]}))' "$PB" "$W/sllm.py" > "$W/sq/reply.1"
out=$(C ask 'second bad'); chk bad-second "the llm's reply image 2: " "$out"
eq bad-second-copies-none "$c0" "$(ls "$Z/agent/media" 2>/dev/null | wc -l)"
C ctl cancel >/dev/null 2>&1

# the one-shot, a reply with calls and a picture: the next call is given it again, with the llm's own path
cp -a "$H/src/fsm-image-gen" "$W/s2"; printf '/usr/bin/python3 %s %s\n' "$W/sllm.py" "$W/sq" > "$W/s2/agent/llm"
sq; reply 1 'first' '[{"id":"c1","name":"now","args":{}}]' "$PA"; reply 2 'second' '[]'
out=$(aos exec "$W/s2" agent ask go </dev/null 2>&1); rc=$?
eq oneshot-calls-rc 0 "$rc"
chk oneshot-calls-line "^second
\[image png $SZ $PA\]\$" "$out"
chk oneshot-calls-next-request "\"media\": \[\{\"type\": \"image\", \"mime\": \"image/png\", \"path\": \"$PA\"" "$(cat "$W/sq/req.2" 2>/dev/null)"
finish
