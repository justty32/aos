# Exercises both ext levels and lets an already-running tool finish after its extension is removed.
set -o pipefail
. "${BASH_SOURCE[0]%/*}/branch-check.sh"
setup_branch AB2
base=$AOS_SPEC/../base/ext/test/ext-main.sh
top=$(x ext ls) || fail 'read X ext list'
agent=$(a ext ls) || fail 'read agent ext list'
cp -- "$AOS_OBJ/meta.json" "$tmp/top" && cp -- "$AOS_OBJ/agent/meta.json" "$tmp/agent" || fail 'snapshot instance meta'
cp -- "$AB_SRC/meta.json" "$tmp/src-top" && cp -- "$AB_SRC/agent/meta.json" "$tmp/src-agent" || fail 'snapshot source meta'
[[ $top == agent && $agent == compact ]] || fail 'unexpected extension baseline'
model=$(a llm) || fail 'read fake model'
out=$(x ext rm agent); rc=$?
[[ $rc != 0 && $out =~ [[:alpha:]] ]] || fail 'ext rm agent was not refused'
eq "$(x ext ls)" "$top" 'fixed agent domain was kept'

# eca is a declaration here: only its ext requests are used, never its adapter or screen.
ext_top=1
bash "$base" eca || fail 'generic ext check at X'
x eca ext ls >/dev/null && fail 'eca words accepted before declaration'
x ext add eca >/dev/null || fail 'declare eca at X'
x eca ext ls >/dev/null || fail 'eca words rejected once declared'
[[ -d $AOS_OBJ/eca ]] || fail 'missing eca aspect folder'
eq "$(a llm)" "$model" 'declaration did not change the model'
eq "$(a ext ls)" "$agent" 'top-level declaration did not change agent extensions'
x ext rm eca >/dev/null || fail 'remove eca declaration'
ext_top=0
x eca ext ls >/dev/null && fail 'eca words accepted after removal'

ext_agent=1
bash "$base" tools-call agent || fail 'generic ext check at agent level'
add_tool
a ext add tools-call >/dev/null || fail 'add tools-call'
eq "$(x ext ls)" "$top" 'agent extension did not change top-level list'
printf '%s\n' '{"text":"hold"}' > "$tmp/args"
a tools call "$tool" < "$tmp/args" > "$tmp/held-out" &
bg=$!
wait_file "$tmp/tool-ready"
a ext rm tools-call >/dev/null || fail 'remove extension while outside tool call runs'
ext_agent=0
out=$(printf '%s\n' '{"text":"new"}' | a tools call "$tool"); rc=$?
[[ $rc != 0 && $out == *tools-call* ]] || fail "new tool call was not refused: $out"
: > "$tmp/tool-release"
wait "$bg" || fail 'in-flight tool failed after extension removal'
bg=
eq "$(cat "$tmp/held-out")" '{"text":"hold"}' 'in-flight tool result'
one_event tool-input >/dev/null || exit 1
eq "$(a ext ls)" "$agent" 'agent ext list restored'
eq "$(x ext ls)" "$top" 'top ext list restored'
cmp -s "$tmp/top" "$AOS_OBJ/meta.json" && cmp -s "$tmp/agent" "$AOS_OBJ/agent/meta.json" || fail 'instance ext records did not return to their seeded baseline'
cmp -s "$tmp/src-top" "$AB_SRC/meta.json" && cmp -s "$tmp/src-agent" "$AB_SRC/agent/meta.json" || fail 'ext commands changed source meta'
