#!/usr/bin/env bash
# p-wca-keep.sh: checks a wca's llm call hands --keep to the new session it opens and to no send that goes on in one.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init wca-keep "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
cat > "$W/t.py" <<'PY'
import json, os, sys, types
H, W = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(H, 'lib', 'base'))
def crashed(*exc):
    print('FAIL the script ran to its end', flush=True)
    sys.__excepthook__(*exc)
sys.excepthook = crashed
import aos_path      # puts every module folder on sys.path
import wcllmcall
import wcllmsession

r = lambda ok, name: print(('PASS ' if ok else 'FAIL ') + name)
sent = []      # the argv of each "webchat send"
def fake(w, argv, data, budget, cap=None):      # no request goes anywhere
    if argv[:2] == ['webchat', 'limit']:
        return 0, '-'
    if argv[:2] == ['webchat', 'send']:
        sent.append(list(argv))
        return 0, json.dumps({'session': 's1', 'text': 'ok'})
    return 1, 'not faked'
wcllmcall.call = fake

def two_calls(name, first, second):
    """A first call and the one that goes on from it, each with its own keep -> (the two argvs, both answered "ok")."""
    x = os.path.join(W, name); os.makedirs(x)
    hist = [{'role': 'user', 'text': 'hi'}]
    del sent[:]
    good = True
    for i, keep in enumerate((first, second)):
        args = types.SimpleNamespace(w=os.path.join(W, 'web'), model=None, effort=None, keep=keep)
        req = {'system': 's', 'history': list(hist), 'tools': [], 'round': [{'id': f'm{i + 1}'}]}
        rc, got = wcllmsession.answer(req, args, wcllmcall.Budget(60), x)
        good = good and rc == 0 and got['text'] == 'ok'
        hist += [{'role': 'assistant', 'text': 'ok'}, {'role': 'user', 'text': 'again'}]
    return list(sent), good

def opens(argv):
    return '--new' in argv and '--session' not in argv
def goes_on(argv):
    return '--new' not in argv and '--session' in argv and argv[argv.index('--session') + 1] == 's1'

got, good = two_calls('kept', True, True)
r(good and len(got) == 2, 'both calls are answered with one send each')
r(len(got) == 2 and opens(got[0]) and '--keep' in got[0], 'with keep the --new send has --keep')
r(len(got) == 2 and goes_on(got[1]) and '--keep' not in got[1], 'the next call goes on in s1 with no --keep')
got, good = two_calls('plain', False, False)
r(good and len(got) == 2 and opens(got[0]) and goes_on(got[1]) and not any('--keep' in a for a in got),
  'without keep no send has --keep')
got, good = two_calls('turned-on', False, True)
r(good and len(got) == 2 and goes_on(got[1]) and '--keep' not in got[1], 'turning keep on opens no new session')
got, good = two_calls('turned-off', True, False)
r(good and len(got) == 2 and goes_on(got[1]) and '--keep' not in got[1], 'turning keep off opens no new session')
PY
out=$(python3 -I "$W/t.py" "$H" "$W" 2>&1)
printf '%s\n' "$out" | while IFS= read -r l; do :; done
while IFS= read -r l; do
  case "$l" in PASS*) pass=$((pass+1)); echo "$l";; FAIL*) fail=$((fail+1)); echo "$l";; *) echo "  $l";; esac
done <<< "$out"
finish
