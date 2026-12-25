#!/usr/bin/env bash
# p-llm-door.sh: the door L/llm/door of an llm kernel L takes only call/models/presets/status/help, writes stdin anew, names a boxed caller by its box, and serves ns boxes.
# Boots a root of its own at <work>/r: llm kernel L (models fake, rec = fake that keeps argv and stdin, pics = rec with pictures), S (1 MiB for all calls), agents. Fake llms only.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init llm-door "$1" "$2"
rm -rf "$W"; mkdir -p "$W/src/llm" "$W/small/llm" "$W/links" "$W/spy"
W=$(realpath "$W")
trap 'timeout 30 aos-shutdown "$W/r" >/dev/null 2>&1' EXIT
ok() { pass=$((pass+1)); echo "PASS $1"; }
no() { fail=$((fail+1)); echo "FAIL $1"; [ -z "$2" ] || printf '%s\n' "$2" | head -12 | cut -c1-400 | sed 's/^/  | /'; }
die() { no "$1" "$2"; echo "$NAME: $pass pass, $fail fail"; exit 1; }
chk() { if printf '%s' "$3" | grep -Eq -- "$2"; then ok "$1"; else no "$1" "want /$2/
got: $3"; fi; }
is() { if [ "$2" = "$3" ]; then ok "$1"; else no "$1" "want: $2
got: $3"; fi; }
upto() { local end=$((SECONDS+$1)); shift; while ! "$@" >/dev/null 2>&1; do [ "$SECONDS" -lt "$end" ] || return 1; sleep 0.1; done; }
rq() { out=$(timeout 30 aos req "$@" 2>&1); rc=$?; }      # sets out rc

printf '#!/bin/sh\nprintf "%%s\\n" "$@" > "%s/rec.argv"\ncat > "%s/rec.in"\nexec "%s/lib/llm/fake-llm" "$@" < "%s/rec.in"\n' "$W" "$W" "$H" "$W" > "$W/rec-llm"
chmod +x "$W/rec-llm"
cat > "$W/src/llm/conf.json" <<EOS
{"models": [{"name": "fake", "about": "fake", "llm": ["$H/lib/llm/fake-llm"]}, {"name": "rec", "about": "keeps stdin", "llm": ["$W/rec-llm"]},
 {"name": "pics", "about": "takes pictures", "media": ["image"], "llm": ["$W/rec-llm"]}],
 "presets": [{"name": "chore", "model": "fake", "args": [], "about": "for small chores"}]}
EOS
cp "$W/src/llm/conf.json" "$W/small/llm/conf.json"
ln -s "$H/lib/llm/kernel/llm-kernel" "$W/src/.exec"
cat > "$W/small/.exec" <<EOP
#!/usr/bin/env python3
import sys
K = '$H/lib/llm/kernel'
sys.dont_write_bytecode = True
sys.path[:0] = [K, '$H/lib/base']
import aos_path, llmkbody
llmkbody.BODY_WAIT = 2
llmkbody.read.__defaults__ = (llmkbody.BODY_MAX, 2, None)
llmkbody.Held.__init__.__defaults__ = (1 << 20,)
exec(compile(open(K + '/llm-kernel').read(), K + '/llm-kernel', 'exec'), {'__name__': '__main__', '__file__': K + '/llm-kernel'})
EOP
chmod +x "$W/small/.exec"

out=$(timeout 40 aos-boot "$W/r" 2>&1) || die boot "$out"
R=$(realpath "$W/r")
L=$R/kernel/procs/L; S=$R/kernel/procs/S; D=$L/llm/door
up() { rq "$R" kernel exec --name "$1" --log "$1.log" "$2"; [ $rc = 0 ] || die "exec-$1" "$out"; upto 15 timeout 5 aos req "$R/kernel/procs/$1" llm status || die "up-$1" "$out"; }
up L "$W/src"
[ -S "$D/.sock" ] || die door-there "$(ls -la "$L/llm" 2>&1; tail -5 "$L/L.log" 2>&1)"
H1='{"history":[{"role":"user","text":"hello"}]}'
door() { local in=$1; shift; out=$(printf '%s' "$in" | timeout 30 aos req "$D" "$@" 2>&1); rc=$?; }
plain() { local in=$1; shift; out=$(printf '%s' "$in" | timeout 30 aos req "$L" llm "$@" 2>&1); rc=$?; }
last() { cat "$L"/llm/ledger/* 2>/dev/null | tail -1 | python3 -I -c 'import json,sys; print(json.loads(sys.stdin.read())[sys.argv[1]])' "$1" 2>&1; }

# 1. words
for w in models "models -j" presets; do
  rq "$L" llm $w; want=$out; rq "$D" $w
  if [ $rc = 0 ] && [ -n "$out" ] && [ "$out" = "$want" ]; then ok "word-${w// /}"; else no "word-${w// /}" "rc=$rc door: $out
L: $want"; fi
done
rq "$D" status; chk word-status '^(idle|busy|stopping)$' "$(head -1 <<<"$out")"
for w in help "help call" "call help"; do
  rq "$D" $w
  if [ $rc = 0 ] && [ -n "$out" ] && ! grep -Eqw 'hold|hook' <<<"$out"; then ok "word-${w// /-}"; else no "word-${w// /-}" "rc=$rc $out"; fi
done
door "$H1" call --model fake; chk word-call '^0 .*echo: hello' "$rc $out"

# 2. refusals: 2, one line; nothing is done
snap() { for w in queue "hook ls" "limit ls"; do timeout 10 aos req "$L" llm $w 2>&1; done; ls "$L/llm/hold.json" "$L/llm/limits.json" 2>/dev/null; }
before=$(snap)
for w in hold go "drop 1" "move_to 1" "limit ls" queue "hook ls" "hook before_call add -- /bin/true" reload tokens "readings llm.tokens/v1" quiet state "" llm "llm llm call" "llm hook" "llm hold"; do
  out=$(printf '%s' "$H1" | timeout 20 aos req "$D" $w 2>"$W/.err"); rc=$?
  n=refused-$(tr -c 'a-zA-Z0-9_\n' '-' <<<"${w:-no-word}")
  if [ $rc = 2 ] && [ -n "$out" ] && [ "$(wc -l <<<"$out")" = 1 ]; then ok "$n"; else no "$n" "rc=$rc out: $out; err: $(cat "$W/.err")"; fi
done
is refused-changed-nothing "$before" "$(snap)"
# one leading "llm" is taken off, so the llm line of L's other sock works on the door
door "$H1" llm call --model fake; chk llm-call '^0 .*echo: hello' "$rc $out"
rq "$D" llm models; is llm-models "0 $(timeout 30 aos req "$D" models)" "$rc $out"
rq "$D" llm help; chk llm-help '^0 .*call' "$rc $(tr '\n' ' ' <<<"$out")"
rq "$D" help; chk help-says-leading-llm 'leading "llm"' "$out"
rq "$D" llm llm call; chk llm-twice-names-llm '^2 .*not "llm"' "$rc $out"
rq "$D" llm hook; chk llm-hook-names-hook '^2 .*not "hook"' "$rc $out"
rq "$D" llm; chk llm-alone-as-no-word '^2 .*not ""' "$rc $out"
for w in models status; do rq "$D" $w x; is "extra-argument-$w" 2 "$rc"; done

# 3, 4, 5. stdin through the door: pictures, written anew, wrong values
PYTHONDONTWRITEBYTECODE=1 timeout 60 python3 -I - "$L" "$W" <<'EOP' > "$W/stdin.out" 2>&1
import json, os, struct, subprocess, sys, zlib
L, W = sys.argv[1:]
D = L + '/llm/door'
def say(name, good, got=''):
    print(('PASS ' if good else 'FAIL ') + name + ('' if good else '\n  | ' + repr(got)[:600]), flush=True)
def run(at, stdin, *a):
    for f in ('rec.in', 'rec.argv'):
        if os.path.exists(f'{W}/{f}'):
            os.unlink(f'{W}/{f}')
    s = stdin if isinstance(stdin, str) else json.dumps(stdin)
    r = subprocess.run(['aos', 'req', *at, 'call', *a], input=s, capture_output=True, text=True, timeout=20)
    return r.returncode, r.stdout
def door(stdin, *a):
    return run([D], stdin, *(a or ('--model', 'rec')))
def plain(stdin, *a):
    return run([L, 'llm'], stdin, *a)
def ran():
    return os.path.exists(W + '/rec.argv')
def got():
    with open(W + '/rec.in') as f:
        return f.read()

def chunk(t, b):
    return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
with open(W + '/pic.png', 'wb') as f:
    f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b'\0' * 4)) + chunk(b'IEND', b''))
user = {'role': 'user', 'text': 'hello'}
good_agent = {'history': [user]}
def media(path):
    return [{'type': 'image', 'mime': 'image/png', 'path': path}]
places = {
    'user': lambda m: {'history': [dict(user, media=m)]},
    'assistant': lambda m: {'history': [user, {'role': 'assistant', 'text': 'x', 'media': m}, user]},
    'tool': lambda m: {'history': [user, {'role': 'assistant', 'text': '', 'calls': [{'id': 'c1', 'name': 't', 'args': {}}]},
                                   {'role': 'tool', 'id': 'c1', 'name': 't', 'text': 'x', 'media': m}]},
    'round': lambda m: {'history': [user], 'round': [{'id': 'r1', 'text': 'hello', 'media': m}]},
    'top': lambda m: {'history': [user], 'media': m},
    'string': lambda m: {'history': [dict(user, media=m[0]['path'])]},
}
for name, make in places.items():
    there = door(make(media(W + '/pic.png')), '--model', 'pics')
    ran1 = ran()
    gone = door(make(media(W + '/nop.png')), '--model', 'pics')
    say('picture-' + name, there[0] == 2 and gone[0] == 2 and not ran1 and not ran() and there[1].replace('pic.png', 'X') == gone[1].replace('nop.png', 'X')
        and 'pic.png' not in there[1], (there, gone, ran1))
rc, o = plain(places['user'](media(W + '/pic.png')), '--model', 'pics')
say('picture-control-ordinary-sock', rc == 0 and '[image image/png' in o and ran(), (rc, o))

hist = [{'role': 'user', 'text': 'u1', 'id': 'i1', 'name': 'n1', 'from': 'f1', 'zz_msg': 1},
        {'role': 'assistant', 'text': 'a1', 'calls': [{'id': 'c1', 'name': 't1', 'args': {'k': 'v'}, 'zz_call': 1}], 'ids': ['r1']},
        {'role': 'tool', 'text': 'done', 'id': 'c1', 'name': 't1', 'ok': True},
        {'role': 'user', 'text': 'hello'}]
tools = [{'name': 't1', 'description': 'd', 'inputSchema': {'type': 'object'}, 'zz_tool': 1}]
body = {'history': hist, 'tools': tools, 'round': [{'id': 'r1', 'text': 'hello', 'from': 'f2'}], 'zz_top': 1}
raw = '{"system": "sys-one", "system": "sys-two", ' + json.dumps(body)[1:]
rc, o = door(raw)
say('anew-call-answers', rc == 0 and ran(), (rc, o))
text = got() if ran() else '{}'
say('anew-extra-keys-gone', ran() and 'zz_' not in text, text)
say('anew-key-given-once', text.count('"system"') == 1, text)
q = json.loads(text)
def same(a, b, keys):
    return len(a or []) == len(b) and all(x.get(k) == y.get(k) for x, y in zip(a, b) for k in keys)
say('anew-kept-system', q.get('system') in ('sys-one', 'sys-two'), q.get('system'))
say('anew-kept-history', same(q.get('history'), hist, ('role', 'text', 'id', 'name', 'ok', 'ids')), q.get('history'))
calls = (q.get('history') or [{}, {}])[1].get('calls')
say('anew-kept-calls', same(calls, hist[1]['calls'], ('id', 'name', 'args')), calls)
say('anew-kept-tools', same(q.get('tools'), tools, ('name', 'description', 'inputSchema')), q.get('tools'))
say('anew-kept-round', same(q.get('round'), body['round'], ('id', 'text')), q.get('round'))
rc, o = plain(raw, '--model', 'rec')
say('anew-control-ordinary-sock', rc == 0 and ran() and 'zz_top' in got(), (rc, o))

rc, o = door(dict(good_agent, agent={'zz': 1}), '--model', 'rec', '--from', 'x')
say('wrong-agent-under-from', rc == 2 and not ran(), (rc, o))
far = '/' + 'far/' * 400 + 'end'      # the root of a proc far below, as the sender of a message and as the caller
rc, o = door({'history': [dict(user, **{'from': far})], 'round': [{'id': 'r1', 'text': 'hello', 'from': far}]})
say('far-root-in-from', rc == 0 and ran() and json.loads(got())['history'][0].get('from') == far, (rc, o))
rc, o = door(good_agent, '--model', 'rec', '--from', '/' + '\u754c' * 1279)
say('longest-from-fits-the-line', rc == 0 and ran(), (rc, o))
def tool(schema):
    return {'history': [user], 'tools': [{'name': 't', 'inputSchema': schema}]}
def rnd(i):
    return {'history': [user], 'round': [{'id': i, 'text': 'hello'}]}
good = {'history': [user]}
bad = {
    'role-system': {'history': [{'role': 'system', 'text': 'x'}]},
    'role-missing': {'history': [{'text': 'x'}]},
    'round-id-up': rnd('../../etc/passwd'),
    'round-id-dot': rnd('.x'),
    'round-id-slash': rnd('a/b'),
    'ids-up': {'history': [dict(user, ids=['../x'])]},
    'text-list': {'history': [{'role': 'user', 'text': ['x']}]},
    'ref-url': tool({'$ref': 'http://127.0.0.1:1/x'}),
    'ref-deep-file': tool({'type': 'object', 'properties': {'a': {'items': [{'$ref': 'file:///etc/passwd'}]}}}),
    'stdin-deep': '[' * 100000 + ']' * 100000,
    'stdin-not-json': 'not json',
}
for name, stdin in bad.items():
    rc, o = door(stdin)
    say('wrong-' + name, rc == 2 and not ran(), (rc, o, ran()))
for name, argv in {'effort-flag': ['--model', 'rec', '--effort=--bin'], 'effort-blank': ['--model', 'rec', '--effort', 'a b'],
                   'key-file': ['--model', 'rec', '--key-file', '/etc/hostname'], 'preset-path': ['/etc/passwd']}.items():
    rc, o = door(good, *argv)
    say('wrong-' + name, rc == 2 and not ran(), (rc, o, ran()))
rc, o = door(tool({'$ref': '#/$defs/a', '$defs': {'a': {'type': 'string'}}}))
say('ref-to-itself-passes', rc == 0 and ran(), (rc, o))
EOP
cat "$W/stdin.out"; pass=$((pass+$(grep -c '^PASS ' "$W/stdin.out"))); fail=$((fail+$(grep -c '^FAIL \|^Traceback' "$W/stdin.out")))

# 6. the ledger name of a caller in no box
A1='{"history":[{"role":"user","text":"hi"}],"agent":"viaagent"}'
door "$A1" call --model fake --from shellname; is name-from "0 shellname" "$rc $(last from)"
door "$A1" call --model fake; is name-agent "0 viaagent" "$rc $(last from)"

# 7. one total for both socks
up S "$W/small"
python3 -I -c 'import json; print(json.dumps({"history": [{"role": "user", "text": "a" * (1200 << 10)}]}))' > "$W/big.json"
rq "$S" llm hold
timeout 40 aos req "$S" llm call --model fake < "$W/big.json" > "$W/big.out" 2>&1 & BIG=$!
queued() { timeout 5 aos req "$S" llm queue | grep -q 'waiting 1'; }
upto 10 queued || no total-filled "$(timeout 5 aos req "$S" llm queue; cat "$W/big.out")"
out=$(printf '%s' "$H1" | timeout 15 aos req "$S/llm/door" call --model fake 2>&1); rc=$?
chk total-is-one-for-both '^1 .*too large together' "$rc $out"
for n in $(timeout 5 aos req "$S" llm queue | sed -n 's/^\([0-9]*\)\t.*/\1/p'); do rq "$S" llm drop "$n"; done
rq "$S" llm go; wait $BIG
rq "$R" kernel kill S

# 8. life
gone() { [ ! -e "$D/.sock" ] && [ ! -e "$L/llm/.sock" ]; }
answers() { [ "$(timeout 5 aos req "$D" status 2>/dev/null | head -1)" = idle ]; }
rq "$R" kernel kill L; upto 10 gone
if [ -d "$D" ] && [ ! -e "$D/.sock" ]; then ok life-killed-folder-stays-without-sock; else no life-killed-folder-stays-without-sock "$(ls -la "$D" 2>&1)"; fi
mkdir -p "$D"; rm -f "$D/.sock"; echo left > "$D/.sock"
rq "$R" kernel start L
if upto 15 answers && [ -S "$D/.sock" ]; then ok life-left-sock-replaced-and-door-answers; else no life-left-sock-replaced-and-door-answers "rc=$rc $out; $(tail -5 "$L/L.log")"; fi
printf '{"history":[{"role":"user","text":"slow 4"}]}' > "$W/slow.json"
timeout 30 aos req "$L" llm call --model fake < "$W/slow.json" > "$W/slow.out" 2>&1 & SLOW=$!
sending() { timeout 5 aos req "$L" llm queue | grep -q '^running 1/'; }
upto 10 sending || no life-slow-call-in-flight "$(cat "$W/slow.out")"
rq "$L" ctl stop
door "$H1" call --model fake; chk life-stopping '^1 .*stopping' "$rc $out"
wait $SLOW
upto 10 gone
again() { timeout 10 aos req "$R" kernel start L; }
upto 15 again; upto 15 answers || die life-start-again "$(tail -5 "$L/L.log")"

# 9. an agent that carries llm
agent() {   # agent NAME [exec flags...]: a fsm-text agent, answering
  local n=$1 i; shift
  rq "$R" kernel exec --name "$n" --log log "$@" "$H/src/fsm-text"; [ $rc = 0 ] || return 1
  upto 20 timeout 5 aos req "$R/kernel/procs/$n" agent status
}
if agent X; then
  X=$R/kernel/procs/X
  mkdir -p "$X/llm"; cp "$W/src/llm/conf.json" "$X/llm/"
  rq "$X" ext add llm
  if [ -S "$X/llm/door/.sock" ]; then ok carried-door-there; else no carried-door-there "rc=$rc $out; $(tail -5 "$X/log")"; fi
  rq "$X" ext rm llm; upto 10 test ! -e "$X/llm/door/.sock"
  if [ -d "$X/llm/door" ] && [ ! -e "$X/llm/door/.sock" ]; then ok carried-rm-takes-sock-leaves-folder; else no carried-rm-takes-sock-leaves-folder "rc=$rc $out; $(ls -la "$X/llm/door" 2>&1)"; fi
  rq "$R" kernel kill X
else no carried-agent "$out"; fi

# 10. the box
if ! command -v bwrap >/dev/null; then echo "NOTE llm-door box part skipped: no bwrap (no PASS counted)"; finish; exit; fi
box() { printf '{"fs": {"rest": "hidden", "ro": ["%s", "sys"]}, "net": "off", "ps": "own"}\n' "$1" > "$2"; }
box "$D" "$W/list.json"
agent A --ns "$W/list.json" || die box-agent-A "$out; $(tail -5 "$R/kernel/procs/A/log" 2>&1)"
A=$R/kernel/procs/A
line() { rq "$1" agent llm set "$H/bin/aos" req "$2" call --model rec --from somebodyelse; [ $rc = 0 ] || no llm-set "$out"; }
ask() { rm -f "$W/rec.in"; rq "$1" agent ask "$2"; }
agentkey() { python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1])).get("agent"))' "$W/rec.in" 2>&1; }
line "$A" "$D"; ask "$A" hello
chk box-answered 'echo: hello' "$out"
is box-ledger-names-the-box "$A" "$(last from)"
is box-stdin-agent-is-the-box "$A" "$(agentkey)"

cat > "$W/spy/.exec" <<EOP
#!/usr/bin/env bash
L='$L'; aos='$H/bin/aos'; key='$W/src/llm/conf.json'
cd "\$AOS_PROC_SELF" || exit 1
{
  for f in "\$L/llm/.sock" "\$L/.sock" "\$L/llm/conf.json" "\$L/conf.json" "\$key"; do [ -e "\$f" ] && echo "sees \$f"; done
  timeout 10 "\$aos" req "\$L" llm status >/dev/null 2>&1; echo "reach=\$?"
  rm -f "\$L/llm/door/.sock" 2>/dev/null; echo "unlink=\$?"
  timeout 10 "\$aos" req "\$L/llm/door" hold >/dev/null 2>&1; echo "hold=\$?"
  timeout 10 "\$aos" req "\$L/llm/door" status 2>&1 | head -1
} > got.new 2>&1
python3 -I - "\$L/llm/door/.sock" <<'EOQ' >> got.new 2>&1
import os, socket, sys, time      # connects, leaves the connection to a child and ends: the caller L sees is gone
s = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1])
if os.fork():
    os._exit(0)
time.sleep(1)
s.sendall(b'call --model fake --from somebodyelse\n{"history": [{"role": "user", "text": "gone"}]}')
s.shutdown(socket.SHUT_WR); s.recv(99)
open('gone.done', 'w').close()
EOQ
mv got.new got
exec sleep 100
EOP
chmod +x "$W/spy/.exec"
rq "$R" kernel exec --name spy --log log --ns "$W/list.json" "$W/spy"; P=$R/kernel/procs/spy
upto 20 test -e "$P/got" || no spy-ran "rc=$rc $out; $(cat "$P/log" 2>&1)"
got=$(cat "$P/got" 2>/dev/null)
if [ -n "$got" ] && ! grep -q '^sees ' <<<"$got"; then ok inside-no-other-sock-nor-conf; else no inside-no-other-sock-nor-conf "$got"; fi
chk inside-cannot-reach-L '^reach=[1-9]' "$got"
if grep -Eq '^unlink=[1-9]' <<<"$got" && [ -S "$D/.sock" ]; then ok inside-cannot-unlink-door-sock; else no inside-cannot-unlink-door-sock "$got"; fi
chk inside-hold-refused '^hold=2$' "$got"
chk inside-door-status '^idle$' "$got"
upto 10 test -e "$P/gone.done"; is inside-caller-gone-is-not-somebodyelse '?' "$(last from)"
rq "$R" kernel kill spy

rq "$R" kernel kill L; upto 10 gone; rq "$R" kernel start L; upto 15 answers || no box-L-back "$(tail -5 "$L/L.log")"
ask "$A" again; chk box-answers-after-L-restart 'echo: again' "$out"

ln -s "$D" "$A/llm-door"; line "$A" "$A/llm-door"; ask "$A" viaown
chk link-in-own-instance-to-listed-door 'echo: viaown' "$out"
ln -s "$D" "$W/links/door"; box "$W/links/door" "$W/listb.json"
B=$R/kernel/procs/B
if agent B --ns "$W/listb.json"; then line "$B" "$W/links/door"; ask "$B" vialisted; chk link-listed-outside-answers 'echo: vialisted' "$out"
else no link-listed-outside-answers "$out; $(tail -5 "$B/log" 2>&1)"; fi
rq "$R" kernel kill A
box "$A/llm-door" "$W/list.json"
rq "$R" kernel start A; if [ $rc != 0 ]; then ok listed-link-in-own-instance-refused; else no listed-link-in-own-instance-refused "$out"; rq "$R" kernel kill A; fi
box "$D" "$W/list.json"
rq "$R" kernel start A; upto 20 timeout 5 aos req "$A" agent status || die box-A-back "rc=$rc $out"

# a limit row for one caller: the box's name counts, not its --from
printf '[{"cost": "calls", "who": "%s", "per": "run", "max": 0, "then": "refuse"}]\n' "$A" > "$L/llm/limits.json"
rq "$A" agent say limited
refused() { [ "$(last from) $(last rc)" = "$A 5" ]; }
if upto 15 refused; then ok limit-on-the-box-refuses-5; else no limit-on-the-box-refuses-5 "say rc=$rc $out; ledger: $(cat "$L"/llm/ledger/* | tail -2)"; fi
ask "$B" other; chk limit-other-box-answers 'echo: other' "$out"
rm -f "$L/llm/limits.json"
finish
