# test-bot.sh: tg me, setup, send against the fake API (the env file, the token never shown).
# Sourced by test.sh (its variables and helpers set); not run alone.
echo "== me, send, setup (fake API)"
fake_start
E=$D/tg.env
mkenv() { printf 'AOS_TG_TOKEN=%s\nAOS_TG_FROM=%s\nAOS_TG_TO=%s\nAOS_TG_MNT=%s\nAOS_TG_WAIT=2\nTG_API_BASE=http://127.0.0.1:%s\n%s' \
  "$TOKEN" "$U" "$B" "$D/mnt" "$PORT" "$1" > "$E"; chmod 600 "$E"; }
mkenv ""
ok "me: the bot's name" rc 0 "$TG" --env "$E" me;                    ok "  says fake_bot, chat not set" said "not set yet"
sed "s/^AOS_TG_TOKEN=.*/AOS_TG_TOKEN=${TOKEN}x/" "$E" > "$D/bad.env"
ok "me with a wrong token fails" rc 1 "$TG" --env "$D/bad.env" me;    ok "  HTTP 401, token not shown" eval "said 'HTTP 401' && ! said '$TOKEN'"
red "me with a wrong token (wrong exit 0)" rc 0 "$TG" --env "$D/bad.env" me
printf '%s' "$(cat "$E")" > "$D/e.tmp" && cat "$D/e.tmp" > "$E"; grep -m1 '^AOS_TG_TOKEN=' "$E" > "$D/tokline.before"
"$TG" --env "$E" setup --wait 15 > "$D/setup.out" 2>&1 & SP=$!
sleep 1; push --chat 4242 "/start"
ok "setup ends 0" wait "$SP";                                         ok "  wrote AOS_TG_CHAT=4242" grep -qx "AOS_TG_CHAT=4242" "$E"
ok "  said hello in Chinese" has "接上了"
ok "  env file had no last newline: its lines stay whole" eval "tail -n 2 '$E' | head -1 | grep -qx 'TG_API_BASE=http://127.0.0.1:$PORT'"
ok "  token line byte for byte" cmp -s "$D/tokline.before" <(grep -m1 '^AOS_TG_TOKEN=' "$E"); ok "  still 0600" eq "$(stat -c %a "$E")" 600
ok "  me works after" rc 0 "$TG" --env "$E" me
ok "setup again is refused" rc 2 "$TG" --env "$E" setup --wait 1;    red "setup again (wrong exit 0)" rc 0 "$TG" --env "$E" setup --wait 1
mkenv "AOS_TG_CHAT=42
"
ok "send 1001 chars refused" rc 2 eval "head -c 1001 /dev/zero | tr '\\0' a | '$TG' --env '$E' send"
ok "send 1001 chars --long" rc 0 eval "head -c 1001 /dev/zero | tr '\\0' a | '$TG' --env '$E' send --long"
ok "send with a title" rc 0 eval "echo body | '$TG' --env '$E' send --title Head";  ok "  title first" has "Head

body"
red "send 1000 chars (wrong: refused)" rc 2 eval "head -c 1000 /dev/zero | tr '\\0' a | '$TG' --env '$E' send"
