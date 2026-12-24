#!/usr/bin/env bash
# reload.sh: harness llm-reload: llm reload reads the model list again while L runs, all or nothing, and no call is lost.
# "Reload" in aos-spec/llm/kernel/impl/reload.md. Boots a root of its own at <work>/r with an llm kernel L (copy of src/llm,
# 1 sent at once); the models are one script of the test's own that names itself, can wait for a file, and keeps the key it got.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init llm-reload "$1" "$2"
unset LLM_API_KEY
rm -rf "$W"; mkdir -p "$W/src" || exit 1
R=$W/r; L=$R/kernel/procs/L
trap 'touch "$W/gate" 2>/dev/null; aos-shutdown "$R" >/dev/null 2>&1' EXIT
die() { echo "FAIL $1"; shift; printf '%s\n' "$*" | sed 's/^/  | /'; fail=$((fail+1)); finish; exit 1; }
chk() {   # chk NAME WANT GOT (exact)
  if [ "$2" = "$3" ]; then pass=$((pass+1)); echo "PASS $1"
  else fail=$((fail+1)); echo "FAIL $1"; printf 'want: %s\ngot:  %s\n' "$2" "$3" | sed 's/^/  | /'; fi
}
has() {   # has NAME PART GOT
  case "$3" in *"$2"*) pass=$((pass+1)); echo "PASS $1" ;;
  *) fail=$((fail+1)); echo "FAIL $1"; printf 'want part: %s\ngot: %s\n' "$2" "$3" | sed 's/^/  | /' ;; esac
}

cat > "$W/say" <<'EOS'
#!/bin/sh
# say NAME [GATE]: a model that answers with its name and its key; with GATE it says it is here and waits for that file.
d=$(dirname "$0"); cat >/dev/null
printf '%s\n' "$LLM_API_KEY" > "$d/got.$1"
if [ -n "$2" ]; then : > "$2.in"; i=0; while [ ! -e "$2" ] && [ $i -lt 600 ]; do sleep 0.1; i=$((i+1)); done; fi
printf '{"text": "%s key=%s", "calls": []}\n' "$1" "$LLM_API_KEY"
EOS
chmod +x "$W/say"
K1=madeupkeyone; K2=madeupkeytwo
printf '%s\n' "$K1" > "$W/key"; chmod 600 "$W/key"

m() {   # m NAME [keyed] -> one model entry
  printf '{"name": "%s", "llm": ["%s/say", "%s"], "flags": []%s}' "$1" "$W" "$1" "${2:+, \"key_file\": \"$W/key\"}"
}
HELD="{\"name\": \"held\", \"llm\": [\"$W/say\", \"held\", \"$W/gate\"], \"flags\": []}"
list() {   # list LIMIT PRESET-MODEL MODEL-ENTRY...
  local lim=$1 p=$2 IFS=,; shift 2
  printf '{"limit": %s, "models": [%s], "presets": [{"name": "p", "model": "%s"}]}\n' "$lim" "$*" "$p" > "$W/src/llm/conf.json"
}

cp -a "$H/src/llm/." "$W/src/"; ln -sf "$H/lib/llm/kernel/llm-kernel" "$W/src/.exec"
list 1 a "$HELD" "$(m gone keyed)" "$(m a)" "$(m k keyed)"
out=$(timeout 30s aos-boot "$R" 2>&1) || die boot "$out"
out=$(timeout 30s aos req "$R" kernel exec --name L --log L.log "$W/src" 2>&1) || die exec-L "$out"
for i in $(seq 100); do timeout 2s aos req "$L" llm status >/dev/null 2>&1 && break; sleep 0.1; done
timeout 2s aos req "$L" llm status >/dev/null 2>&1 || die ready-L 'The llm kernel did not answer status.'

req() { timeout 30s aos req "$L" llm "$@" 2>&1; }
call() { printf '{"history":[{"role":"user","text":"hello"}]}\n' | req call "$@"; }
reload() { out=$(req reload --from tester); rc=$?; printf '%s\n' "$out" >> "$W/out.all"; }
rest() { printf '%s\n' "$out" | tail -n +2; }      # what follows the "read <path>: ..." line

got=$(call --model b); rc=$?
has 'a model not in the list is unknown' 'unknown model "b"' "$got"
chk 'unknown before the reload: 2' 2 "$rc"
list 1 a "$HELD" "$(m gone keyed)" "$(m a)" "$(m k keyed)" "$(m b)"
reload
chk 'reload: 0 and the model added' '0 added: b' "$rc $(rest)"
has 'first line: the list and its counts' '/llm/conf.json: 5 models, 1 presets' "$(printf '%s\n' "$out" | head -n 1)"
has 'the new model answers' '"text": "b ' "$(call --model b)"
has 'llm models shows it' $'\nb\t' "$(req models)"
chk 'L/llm/models is the same' "$(req models)" "$(cat "$L/llm/models")"
list 1 b "$HELD" "$(m gone keyed)" "$(m a)" "$(m k keyed)" "$(m b)"
reload
chk 'preset re-pointed: said' '0 presets changed: p' "$rc $(rest)"
has 'preset re-pointed: it goes to the new model' '"text": "b ' "$(call p)"

# one running (held), one waiting, both for models the reload takes away; the key file rotated in the same reload
( call --model held > "$W/c1"; echo $? > "$W/c1.rc" ) & p1=$!
for i in $(seq 100); do [ -e "$W/gate.in" ] && break; sleep 0.1; done
( call --model gone > "$W/c2"; echo $? > "$W/c2.rc" ) & p2=$!
for i in $(seq 100); do req queue | grep -q 'waiting 1' && break; sleep 0.1; done
n=$(req queue | sed -n 2p | cut -f1)
case "$n" in ''|*[!0-9]*) die queue "$(req queue)" ;; esac
printf '%s\n' "$K2" > "$W/key"
list 1 b "$(m a)" "$(m k keyed)" "$(m b)"
reload
chk 'models gone, a rotated key counts as changed' $'0 gone: held, gone\nchanged: k' "$rc $(rest)"
( call --model a > "$W/c3"; echo $? > "$W/c3.rc" ) & p3=$!
for i in $(seq 100); do req queue | grep -q 'waiting 2' && break; sleep 0.1; done
chk 'the queue keeps its calls and the numbers go on' "$n:running:held $((n+1)):waiting:gone $((n+2)):waiting:a" \
  "$(req queue | tail -n +2 | cut -f1,2,4 | tr '\t' : | tr '\n' ' ' | sed 's/ $//')"
touch "$W/gate"
wait "$p1" "$p2" "$p3"
chk 'the calls all answered' '0 0 0' "$(cat "$W/c1.rc") $(cat "$W/c2.rc") $(cat "$W/c3.rc")"
has 'the running call: the old record' '"text": "held ' "$(cat "$W/c1")"
has 'the waiting call: the old record, its key masked' '"text": "gone key=***"' "$(cat "$W/c2")"
chk 'the waiting call got the key it came in with' "$K1" "$(cat "$W/got.gone")"
got=$(call --model gone); rc=$?
chk 'the removed model is unknown to a new call' 2 "$rc"
has 'the rotated key: masked in the reply' '"text": "k key=***"' "$(call --model k)"
chk 'the rotated key: the model gets the new one' "$K2" "$(cat "$W/got.k")"

# refused reloads change nothing
cp "$L/llm/models" "$W/models.was"; cp "$L/llm/presets" "$W/presets.was"
same() { cmp -s "$W/models.was" "$L/llm/models" && cmp -s "$W/presets.was" "$L/llm/presets" && echo same || echo changed; }
printf '{"models": [%s, %s, {"name": "bad"}], "presets": [{"name": "q", "model": "nosuch"}]}\n' "$(m a)" "$(m c)" > "$W/src/llm/conf.json"
reload
chk 'a bad entry: 1' 1 "$rc"
has 'the bad model is named' "model 'bad' left out" "$out"
has 'the bad preset is named too' "preset 'q' left out" "$out"
has 'a bad entry: the old list still answers' '"text": "b ' "$(call p)"
got=$(call --model c); rc=$?
chk 'a bad entry: the good new one is not taken either' 2 "$rc"
chk 'a bad entry: the files as they were' same "$(same)"
echo '{"models": [' > "$W/src/llm/conf.json"
reload
chk 'not JSON: 1' 1 "$rc"
has 'not JSON: said' 'is not JSON' "$out"
echo '{"models": 5}' > "$W/src/llm/conf.json"
reload
chk '"models" not a list: 1' 1 "$rc"
has '"models" not a list: said' 'is not a list' "$out"
chk 'after those: the files as they were' same "$(same)"

list 3 b "$(m a)" "$(m k keyed)" "$(m b)"
reload
chk '"limit" changed: one line, not taken' $'0 no change\n"limit" in the list is 3; 1 stays in use until the next start' "$rc $(rest)"
chk 'llm queue still shows the old limit' 'running 0/1 waiting 0' "$(req queue)"
echo '[{"cost": "calls", "who": "all", "per": "total", "max": 100, "then": "refuse", "model": "b"}]' > "$L/llm/limits.json"
list 1 a "$(m a)" "$(m k keyed)"
reload
chk 'limits.json names a model that goes: 1' 1 "$rc"
has 'the model is named' 'limits.json names b' "$out"
has 'and it still answers' '"text": "b ' "$(call --model b)"
rm -f "$L/llm/limits.json"
list 1 b "$(m a)" "$(m k keyed)" "$(m b)"
reload
chk 'nothing differs' '0 no change' "$rc $(rest)"
got=$(req reload now); rc=$?
chk 'an extra word: 2' 2 "$rc"

has 'the log says who reloaded' 'reload by tester: ' "$(grep -rhs -D skip 'reload by' "$R")"
chk 'no output, log or file of L holds a key' '' "$(grep -rls -D skip -e "$K1" -e "$K2" "$R" "$W/out.all" "$W/c1" "$W/c2" "$W/c3")"
finish
