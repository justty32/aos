#!/bin/bash
# harness.sh: differential run of OLD (archive d319899c3) vs NEW (repo) for oaicli's and decl-check's CLI; one line per case.
[ -n "${BASH_VERSION:-}" ] || { echo "not bash" >&2; exit 2; }
for v in $(compgen -v | grep '^AOS_'); do unset "$v"; done
[ -z "$(compgen -v | grep '^AOS_')" ] || { echo "AOS_* remain" >&2; exit 2; }
D=$HOME/aos/scratch/aosargs-1221-1221/diff
OLD=$D/old/proto9; NEW=/home/guanyu/repo/aos/proto9
W=$D/w; mkdir -p "$W/out"; cd "$W"
export PYTHONDONTWRITEBYTECODE=1 HOME=$HOME PATH=/usr/bin:/bin
REQ='{"system":"s","history":[{"role":"user","text":"hi"}],"tools":[]}'
echo 'secret' > "$W/kf"; chmod 600 "$W/kf"
same=0; diff_=0
# case <name> <stdin text> <side script rel to proto9> args...
runone() { # root name stdin script args...
  local root=$1 name=$2 in=$3 script=$4; shift 4
  printf '%s' "$in" | env -i HOME=$HOME PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 python3 "$root/$script" "$@" >"$W/out/$name.$ROLE.out" 2>"$W/out/$name.$ROLE.err"
  echo $? >"$W/out/$name.$ROLE.rc"
  sed -i "s#$OLD#ROOT#g; s#$NEW#ROOT#g" "$W/out/$name.$ROLE.out" "$W/out/$name.$ROLE.err"
}
case_() { # name stdin script args...
  local name=$1 in=$2 script=$3; shift 3
  ROLE=old runone "$OLD" "$name" "$in" "$script" "$@"
  ROLE=new runone "$NEW" "$name" "$in" "$script" "$@"
  local ok=1 f
  for f in out err rc; do cmp -s "$W/out/$name.old.$f" "$W/out/$name.new.$f" || ok=0; done
  if [ $ok = 1 ]; then echo "SAME $name (rc $(cat "$W/out/$name.new.rc"))"; same=$((same+1))
  else echo "DIFF $name"; for f in out err rc; do diff "$W/out/$name.old.$f" "$W/out/$name.new.$f" | sed "s/^/   $f: /"; done; diff_=$((diff_+1)); fi
}
U='--url http://127.0.0.1:9/v1/chat/completions'
for P in openai-text openai-image; do
  S=lib/llm/$P; n=${P#openai-}
  case_ $n-noargs '' $S
  case_ $n-help '' $S help
  case_ $n-url-only '' $S --url u
  case_ $n-model-only '' $S --model m
  case_ $n-unknown-x '' $S --x
  case_ $n-abbrev-fla '' $S --fla
  case_ $n-abbrev-mod '' $S --mod m --url u
  case_ $n-eq-form '{}' $S --url=u --model=m
  case_ $n-timeout-x '' $S --url u --model m --timeout x
  case_ $n-timeout-0 "$REQ" $S --url u --model m --timeout 0
  case_ $n-maxtok-1.5 '' $S --url u --model m --max-tokens 1.5
  case_ $n-temp-abc '' $S --url u --model m --temperature abc
  case_ $n-keyfile-noval '' $S --url u --model m --key-file
  case_ $n-stray-pos '' $S --url u --model m foo
  case_ $n-both-key "$REQ" $S --url u --model m --key-file f --key-env E
  case_ $n-model-dash '' $S --url u --model -x
  case_ $n-model-eq-dash '' $S --url u --model=-x
  case_ $n-fresh-val '' $S --url u --model m --fresh x
  case_ $n-closed-port "$REQ" $S $U --model m --timeout 2
  case_ $n-closed-port-key "$REQ" $S $U --model m --timeout 2 --key-file "$W/kf"
  case_ $n-stdin-notjson 'not json' $S $U --model m --timeout 2
  case_ $n-stdin-array '[1]' $S $U --model m --timeout 2
  case_ $n-dashdash '' $S -- --url u
  case_ $n-lone-dash '' $S -
done
# decl-check
F=$W/f; rm -rf "$F"; mkdir -p "$F/x" "$F/y-pass" "$F/y-fail" "$F/y-none"
printf '%s\n' '{"use_way": "shell", "requires": ["test -d \"$AOS_OBJ\"", ["echo a;", " echo b"]]}' > "$F/y-pass/decl.json"
printf '%s\n' '{"use_way": "shell", "requires": ["echo before; exit 3", "true", "echo reason line >&2; exit 1"]}' > "$F/y-fail/decl.json"
dc() { # name args... ; time columns are blanked like the decl harness does
  local name=$1; shift
  for ROLE in old new; do
    local root=$OLD; [ $ROLE = new ] && root=$NEW
    env -i HOME=$HOME PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1 python3 "$root/lib/base/decl-check" "$@" >"$W/out/$name.$ROLE.out" 2>"$W/out/$name.$ROLE.err" </dev/null
    echo $? >"$W/out/$name.$ROLE.rc"
    sed -i "s#$OLD#ROOT#g; s#$NEW#ROOT#g; s/[0-9][0-9]*ms/Nms/g; s/[0-9][0-9]*\.[0-9][0-9]*s/Ns/g" "$W/out/$name.$ROLE.out" "$W/out/$name.$ROLE.err"
  done
  local ok=1 f
  for f in out err rc; do cmp -s "$W/out/$name.old.$f" "$W/out/$name.new.$f" || ok=0; done
  if [ $ok = 1 ]; then echo "SAME $name (rc $(cat "$W/out/$name.new.rc"))"; same=$((same+1))
  else echo "DIFF $name"; for f in out err rc; do diff "$W/out/$name.old.$f" "$W/out/$name.new.$f" | sed "s/^/   $f: /"; done; diff_=$((diff_+1)); fi
}
dc dc-noargs
dc dc-dash-x -x
dc dc-x x
dc dc-x-spec x --spec
dc dc-spec-y --spec y
dc dc-ab-spec a b --spec y
dc dc-missing x --spec y
dc dc-empty-x '' --spec y
dc dc-unknown x --spec y --bogus
dc dc-pass "$F/x" --spec "$F/y-pass"
dc dc-pass-v "$F/x" --spec "$F/y-pass" -v
dc dc-fail "$F/x" --spec "$F/y-fail"
dc dc-none "$F/x" --spec "$F/y-none"
dc dc-test "$F/x" --spec "$F/y-pass" --test
echo "total: SAME=$same DIFF=$diff_"
