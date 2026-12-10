# tests/33-ext-subdomain.sh: run.sh section 33 (12-09, user paragraph 336 "以後可能還有更多子領域，所以寫程式的時候不可以寫死", line p9-ext-switch-1209): a subdomain with an ext list of its own is one entry in agentext.DOMS (agentext.register) -- here a made-up one, "fake" (knows f1, f2), registered by the source folder's own .exec before it runs agent-src; nothing else changed: X ext ls lists it, X fake ext ls|add, its list from S/fake/.aosm "meta", its register X/fake/meta.json with X/fake/.aosm, X/meta.json registers it, kept across kill / start.
echo; echo "# 33. a subdomain registered in one place (agentext.register): a made-up \"fake\""
mk30 "$W/s33" '{"ext": []}' '{"ext": ["agent", "fake"]}'
rm "$W/s33/.exec"
cat > "$W/s33/.exec" <<EOS
#!/usr/bin/env python3
import sys
sys.path.insert(0, '$ME')
import agentext
agentext.register('fake', ('f1', 'f2'))
P = '$ME/agent-src'     # run as it is (not runpy: that sets argv[0], and agent-src takes S from argv[0])
exec(compile(open(P).read(), P, 'exec'), {'__name__': '__main__', '__file__': P})
EOS
chmod +x "$W/s33/.exec"
mkdir -p "$W/s33/fake"; echo '{"meta": "meta.json"}' > "$W/s33/fake/.aosm"; echo '{"ext": ["f1", "nosuch"]}' > "$W/s33/fake/meta.json"; up30 "$W/s33"
x "$C" "$X30" ext ls
c "33.1 X ext ls: agent, fake (a registered subdomain is listed)" [ "$OUT" = "agent
fake" ]
x "$C" "$X30" fake ext ls
c "33.2 X fake ext ls: f1 (read from S/fake/.aosm \"meta\"; nosuch not taken on)" [ "$OUT" = f1 ]
xt "33.2 ... agent status: a warning for nosuch in the fake list" 0 '"nosuch" in the fake ext list is not known here \(known: f1, f2\); not taken on' "$C" "$X30" agent status
xt "33.3 X fake ext add f2 -> 0" 0 '^carries f2 now$' "$C" "$X30" fake ext add f2
xt "33.3 X fake ext add goal -> 1 (each level knows its own)" E1 'is not known at this level' "$C" "$X30" fake ext add goal
xt "33.3 X ext add fake -> 0, already (a subdomain there is carried, like agent)" 0 '^it carries fake already$' "$C" "$X30" ext add fake
c "33.4 X/fake/meta.json has the four keys' worth, X/fake/.aosm beside it" eval 'grep -qx "{\"ext\": \[\"f1\", \"f2\"\], \"ext-original\": \[\"f1\"\], \"ext-added\": \[\"f2\"\]}" "$X30/fake/meta.json" && grep -qx "{\"meta\": \"meta.json\"}" "$X30/fake/.aosm"'
c "33.4 ... X/meta.json registers fake" grep -qx '{"ext": \["agent", "fake"\], "ext-original": \["agent", "fake"\]}' "$X30/meta.json"
"$C" "$K" kernel kill "$I30" > /dev/null; "$C" "$K" kernel start "$I30" > /dev/null; waitfor '[ "$(ast "$X30")" = idle ]' 200
x "$C" "$X30" fake ext ls
c "33.5 kill + start: X fake ext ls still f1, f2" [ "$OUT" = "f1
f2" ]
"$C" "$K" kernel rm --kill "$I30" > /dev/null
mk30 "$W/s33n" '{"ext": []}' '{"ext": ["agent", "fake"]}'; up30 "$W/s33n"
xt "33.6 an agent that did not register it: X fake ext ls -> 2 (unknown call)" E2 'unknown call' "$C" "$X30" fake ext ls
c "33.6 ... no X/fake/" [ ! -e "$X30/fake" ]
xt "33.6 ... and its top list naming fake is a warning (not known here)" 0 '"fake" in the top-level ext list is not known here' "$C" "$X30" agent status
"$C" "$K" kernel rm --kill "$I30" > /dev/null
