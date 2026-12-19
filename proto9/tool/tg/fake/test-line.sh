# test-line.sh: tg line on a tree of files (no env file, no network) and where the state folder is by default.
# Sourced by test.sh (its variables and helpers set); not run alone.
echo "== tg line (no env file)"
ok "line: default is the butler" eq "$(line)" butler;                red "line: default (wrong)" eq "$(line)" repo-aos/opus
ok "names: three running agents" eq "$(line names | cut -f1 | tr '\n' ' ')" "lab/opus repo-aos/argon repo-aos/opus "
red "names: (wrong) butler listed" eq "$(line names | cut -f1 | tr '\n' ' ')" "lab/opus repo-aos/argon repo-aos/opus user/butler "
ok "connect opus: ambiguous, exit 1" rc 1 line connect opus;          ok "  says several" said 'several agents match "opus": lab/opus, repo-aos/opus'
red "connect opus (wrong exit 0)" rc 0 line connect opus
ok "connect old: not running" rc 1 line connect old;                  ok "  says not running" said "not running: repo-aos/old"
ok "connect nosuch: exit 1" rc 1 line connect nosuch;                 ok "  lists the names" said "names: lab/opus, repo-aos/argon, repo-aos/opus"
ok "connect butler: not connectable" rc 1 line connect butler;        ok "connect with no name: exit 2" rc 2 line connect
ok "connect ARGON: exit 0" rc 0 line connect ARGON;                   ok "  says connected" said "connected: repo-aos/argon ($RA/argon)"
ok "line shows argon, by user" eq "$(line | cut -f1,4)" "repo-aos/argon	by user"
ok "skip.json names argon" grep -qF "\"$RA/argon\"" "$U/agent/mail_copy/skip.json"
red "skip.json (wrong) names opus" grep -qF "\"$RA/opus\"" "$U/agent/mail_copy/skip.json"
ok "over: back" eq "$(line over)" "back to the butler";              ok "  skip.json gone" test ! -e "$U/agent/mail_copy/skip.json"
ok "over again: already" eq "$(line over)" "already on the default line"
ok "line.json is 0600" eq "$(stat -c %a "$ST/line.json")" 600
rm -rf "$U/kernel/procs/tg"


echo "== the state folder's default"
st() { python3 -B -c "import sys; sys.path.insert(0, '$TGD'); import tgstate as S; print(S.$1('$2'))"; }
ok "default: the proc's folder" eq "$(st default_dir "$U")" "$ST";    red "default (wrong): <user>/tg" eq "$(st default_dir "$U")" "$U/tg"
mkdir "$U/tg"; ok "  <user>/tg while there is no proc" eq "$(st default_dir "$U")" "$U/tg"
mkdir "$U/kernel/procs/tg"; ok "  the proc's once it is there" eq "$(st default_dir "$U")" "$ST"; rmdir "$U/tg" "$U/kernel/procs/tg"
ok "user_of: both layouts, else none" eq "$(st user_of "$ST") $(st user_of "$U/tg") $(st user_of "$U/x")" "$U $U None"
ok "tg line --user: the default folder" eq "$("$TG" --env "$D/none.env" line connect argon --user "$U")" "connected: repo-aos/argon ($RA/argon)"
ok "  written there" test -s "$ST/line.json";                          ok "  over" eq "$(line over)" "back to the butler"
rm -rf "$ST" "$U/kernel/procs/tg"
