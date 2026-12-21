#!/usr/bin/env bash
# Checks generic registration plus before_call admission, envelope, opt-in content and blocking.
. "$AOS_SPEC/test/check.sh"
begin "${TL_KERNEL:-}"
save_ledger
get_preset
base=$(l hook ls -a) || fail 'hook listing'
[[ -z $base ]] || fail 'fixture already has hooks'
bash "$1" --part reg before_call llm || fail 'generic hook registration'
cat > "$tmp/record" <<'SH'
#!/bin/sh
# Saves the hook payload atomically and prints a fixed reason for the test.
cat > "$1.tmp" && mv -- "$1.tmp" "$1" || exit 1
printf '%s\n' 'Fixture hook reason.'
exit "$2"
SH
chmod +x "$tmp/record" || fail 'make recorder executable'
add_hook "$tag-plain" -b -- "$tmp/record" "$tmp/plain" 0
add_hook "$tag-content" -b --content -- "$tmp/record" "$tmp/content" 1
listing=$(l hook before_call ls) || fail 'hook listing'
awk -F '\t' -v n="$tag-content" '$1 == n && NF == 4 && $2 == "blockable" && $4 == "content" {ok=1} END {exit !ok}' <<< "$listing" || fail 'content column'
secret="Fixture private text $tag."
body='{"system":"'"$secret"'","history":[{"role":"user","text":"'"$secret"'"}],"tools":[]}'
call --model "$preset_model" --tl-invalid 1 >/dev/null 2>&1; [[ $? == 2 ]] || fail 'invalid call admitted'
[[ ! -e $tmp/plain && ! -e $tmp/content ]] || fail 'invalid call fired before_call'
out=$(call "$preset" --from "$tag" --temperature 0.7); rc=$?
[[ $rc == 5 && $out == *"$tag-content"* && $out == *'Fixture hook reason.'* ]] || fail 'block did not return 5 with the hook and reason'
[[ $out != *"$secret"* ]] || fail 'blocked reply leaked conversation'
empty_queue || fail 'blocked call left work in the queue'
python3 - "$tmp" "$AOS_OBJ" "$tag" "$preset" "$preset_model" "$body" "$TL_SENT" <<'PY' || fail 'wrong hook payload, blocked ledger, or forwarded content'
from pathlib import Path
import json, sys
work, obj, tag, preset, model, body, sent = sys.argv[1:]
work, root = Path(work), Path(obj)
body = json.loads(body)
secret = body['system']
want = dict(llm=obj, preset=preset, model=model, args={'temperature': .7, 'top_p': .9}, **{'from': tag})
assert json.loads((work / 'plain').read_text()) == want
content = json.loads((work / 'content').read_text())
assert content == dict(want, content=body) and list(content)[-1] == 'content'
rows = [line for p in (root / 'llm/ledger').iterdir() for line in p.read_text().splitlines()]
row, = [json.loads(line) for line in rows if json.loads(line)['from'] == tag]
assert row['rc'] == 5 and row['in'] is None and row['out'] is None, row
logs = (root / 'log').read_text()
assert any(tag + '-content' in line and 'before_call' in line for line in logs.splitlines())
assert secret not in logs and not any(secret in line for line in rows)
assert not any(secret in p.read_text() for p in Path(sent).iterdir())
PY
l hook before_call rm "$tag-content" >/dev/null || fail 'remove content hook'
hook_names=("$tag-plain")
out=$(call "$preset" --from "$tag") || fail 'successful hook stdout prevented a model reply'
python3 -c 'import json,sys; assert json.loads(sys.argv[1])["text"] == "echo: " + sys.argv[2]' "$out" "$secret" || fail 'successful hook changed the call'
l hook before_call rm "$tag-plain" >/dev/null || fail 'remove plain hook'
hook_names=()
[[ $(l hook ls -a) == "$base" ]] || fail 'hooks not restored'
