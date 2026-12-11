# tests/34b-media.sh: run.sh section 34b (12-11, user paragraph 412, agent 0.8.0 rules 62-66): pictures given to an agent with --image -- copied in when taken, kept in history as "media", read by the llm (fake-llm shows each one it read), cleaned when no message points to it, an llm that takes none (fails, nothing dropped quietly, the way out), then the OpenAI conversion (llm/litellm, an openai model of the llm kernel) and the llm kernel's list of models that take pictures. Sourced by run.sh in order; the number is 34b because run-webchat.sh sources 35-49. Not a script of its own.
echo; echo "# 34b. agent 0.8.0: pictures given with a message (agent rules 62-66)"

M=$W/pic; mkdir -p "$M"
python3 - "$M" <<'PY'
import struct, sys, zlib
def png(rgb, n=8):
    raw = b''.join(b'\x00' + bytes(rgb) * n for _ in range(n))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', n, n, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b'')
d = sys.argv[1]
for name, rgb in (('red', (255, 0, 0)), ('green', (0, 255, 0)), ('blue', (0, 0, 255)), ('yellow', (255, 255, 0))):
    open(f'{d}/{name}.png', 'wb').write(png(rgb))
open(f'{d}/big.png', 'wb').write(b'\x89PNG\r\n\x1a\n' + bytes((5 << 20) + 1 - 8))      # 5 MiB + 1 byte
open(f'{d}/note.txt', 'w').write('this is words, not a picture\n')
PY
RB=$(stat -c %s "$M/red.png"); BB=$(stat -c %s "$M/blue.png"); GB=$(stat -c %s "$M/green.png"); YB=$(stat -c %s "$M/yellow.png")
nf() { ls -A "$1/agent/media" 2>/dev/null | wc -l; }          # files in X/agent/media/
MK="\[image image/png [0-9]+B\]"
hdl="$W/h/m34-hold"; cat > "$hdl" <<'HEOF'
#!/bin/sh
# m34-hold: blockable hook: blocks a sentence with "block" in it at once; lets any other through after 2 s
if grep -q block; then echo "m34-hold: blocked"; exit 1; fi
sleep 2
HEOF
cat > "$W/h/m34-log" <<HEOF
#!/bin/sh
# m34-log: notify hook: append the event JSON to $W/m34.log
e=\$(cat); printf '%s\n' "\$e" >> "$W/m34.log"
HEOF
chmod +x "$hdl" "$W/h/m34-log"

newagent; PM=$P; IM=$ID; MD=$PM/agent/media
xt "34b.1 ask --image: the llm read the picture (its mark in the answer)" 0 "^echo: 這是什麼 \[image image/png ${RB}B\]\$" "$C" "$PM" agent ask --image "$M/red.png" 這是什麼
c "34b.1 ... history: the user entry has media {type, mime, path in X/agent/media/, name, bytes}, a copy of the file, read-only" hj "$PM" 'L[0]["role"] == "user" and L[0]["text"] == "這是什麼" and (lambda m: m["type"] == "image" and m["mime"] == "image/png" and m["name"] == "red.png" and m["bytes"] == '"$RB"' and m["path"].startswith("'"$MD"'/") and open(m["path"], "rb").read() == open("'"$M"'/red.png", "rb").read() and not __import__("os").stat(m["path"]).st_mode & 0o222)(L[0]["media"][0]) and "media" not in L[1]'
cp "$M/yellow.png" "$W/yellow-gone.png"
xt "34b.2 a second picture, then its file deleted" 0 "^echo: y \[image image/png ${RB}B\] \[image image/png ${YB}B\]\$" "$C" "$PM" agent ask --image "$W/yellow-gone.png" y
rm -f "$W/yellow-gone.png"
xt "34b.2 ... ask again: the copies are still read (both marks)" 0 "^echo: 再說一次 \[image image/png ${RB}B\] \[image image/png ${YB}B\]\$" "$C" "$PM" agent ask 再說一次

newagent; P3=$P; MD3=$P3/agent/media
xt "34b.3 the same picture given twice" 0 "^echo: twice ${MK} ${MK}\$" "$C" "$P3" agent ask --image "$M/red.png" --image "$M/red.png" twice
c "34b.3 ... one file kept, two media items pointing to it" bash -c '[ "$(ls -A "$1" | wc -l)" = 1 ]' _ "$MD3"
c "34b.3 ... (the entry has two items)" hj "$P3" 'len(L[0]["media"]) == 2 and L[0]["media"][0]["path"] == L[0]["media"][1]["path"]'
xt "34b.3 two different pictures" 0 "^echo: two \[image image/png ${RB}B\] \[image image/png ${RB}B\] \[image image/png ${GB}B\] \[image image/png ${BB}B\]\$" "$C" "$P3" agent ask --image "$M/green.png" --image "$M/blue.png" two
c "34b.3 ... three files now (red, green, blue)" bash -c '[ "$(ls -A "$1" | wc -l)" = 3 ]' _ "$MD3"

xt "34b.4 a picture and no words -> 0" 0 "^echo: +\[image image/png ${RB}B\]" "$C" "$PM" agent ask --image "$M/red.png"
N5=$(nf "$PM")
x sh -c "cd \"$M\" && \"$C\" \"$PM\" agent ask --image red.png hi"
t "34b.5 a relative path -> 2, says use an absolute path" E2 'is a relative path; only absolute paths.*realpath red.png'
xt "34b.5 a file that is not there -> 2" E2 'not a file' "$C" "$PM" agent ask --image "$M/none.png" hi
xt "34b.5 a text file -> 2 (the first bytes, not the name)" E2 'not a png, jpeg, gif or webp picture' "$C" "$PM" agent ask --image "$M/note.txt" hi
ARGS9=(); for i in 1 2 3 4 5 6 7 8 9; do ARGS9+=(--image "$M/red.png"); done
xt "34b.5 nine pictures -> 2 (limit 8)" E2 'too many pictures: 9, limit 8' "$C" "$PM" agent ask "${ARGS9[@]}" hi
xt "34b.5 5 MiB + 1 byte -> 2" E2 'image too large: 5242881 bytes, limit 5242880' "$C" "$PM" agent ask --image "$M/big.png" hi
xt "34b.5 one bad picture among good ones: the whole message is not taken -> 2" E2 'not a png' "$C" "$PM" agent say --image "$M/blue.png" --image "$M/note.txt" hi
c "34b.5 ... no file was added to X/agent/media/, and no sentence went in" bash -c '[ "$(ls -A "$1/agent/media" | wc -l)" = "$2" ]' _ "$PM" "$N5"
x "$C" "$PM" agent history ls -a; c "34b.5 ... the history has none of those sentences" bash -c '! printf "%s\n" "$0" | grep -qE "[[:space:]]hi$"' "$OUT"

IN='' xt "34b.6 chat --image -> 2 (chat takes no pictures)" E2 'chat' "$C" "$PM" agent chat --image "$M/red.png"
IN='an answer' xt "34b.6 history append --role assistant --image -> 2" E2 'user' "$C" "$PM" agent history append --role assistant --image "$M/red.png"
x "$C" "$PM" agent history ls -a; NL=$(lines)
IN='a note' xt "34b.6 history append --image (user) -> 0, the new length" 0 "^$((NL + 1))\$" "$C" "$PM" agent history append --image "$M/blue.png"
c "34b.6 ... the new entry has media" hj "$PM" 'L[-1]["text"] == "a note" and L[-1]["media"][0]["name"] == "blue.png"'
xt "34b.7 history ls: [image png <bytes>B <name>] before the words" 0 "^$((NL + 1))${TAB}user${TAB}\[image png ${BB}B blue.png\] a note\$" "$C" "$PM" agent history ls -a
c "34b.7 ... history ls -j has the media as it is" bash -c 'printf "%s\n" "$0" | tail -1 | grep -q "\"media\": \[{\"type\": \"image\", \"mime\": \"image/png\""' "$("$C" "$PM" agent history ls -a -j)"

newagent; P8=$P; MD8=$P8/agent/media
"$C" "$P8" agent ask --image "$M/green.png" to set >/dev/null
c "34b.8 (a picture in entry 1)" bash -c '[ "$(ls -A "$1" | wc -l)" = 1 ]' _ "$MD8"
IN='plain words' xt "34b.8 history set 1: words only -> 0" 0 '' "$C" "$P8" agent history set 1
c "34b.8 ... the media field is gone from the entry, and the file with it" bash -c '[ "$(ls -A "$1" | wc -l)" = 0 ]' _ "$MD8"
c "34b.8 ... (text replaced too)" hj "$P8" 'L[0]["text"] == "plain words" and "media" not in L[0]'
"$C" "$P8" agent ask --image "$M/blue.png" to rm >/dev/null
c "34b.8 (a picture in entry 3)" bash -c '[ "$(ls -A "$1" | wc -l)" = 1 ]' _ "$MD8"
xt "34b.8 history rm 3-4 -> 0" 0 '' "$C" "$P8" agent history rm 3-4
c "34b.8 ... the file is gone" bash -c '[ "$(ls -A "$1" | wc -l)" = 0 ]' _ "$MD8"

newagent; P9=$P; I9X=$ID; MD9=$P9/agent/media
"$C" "$P9" agent llm set "$ME/fake-llm" --no-media >/dev/null
x "$C" "$P9" agent ask --image "$M/red.png" show me; I9=$(printf '%s\n' "$OUT" | tail -1)
t "34b.9 the llm takes no pictures: ask -> 3, the first line says why (llm rule 8)" T '^llm failed: fake-llm: this llm does not accept images \(history entry 1\)$'
c "34b.9 ... the last line is its id" [ "$(printf '%s\n' "$OUT" | head -1)" != "$I9" ] && lastis "$I9"
c "34b.9 ... the sentence and its picture are kept" bash -c '[ "$(ls -A "$1" | wc -l)" = 1 ]' _ "$MD9"
xt "34b.9 ctl cancel <id> -> 0" 0 '' "$C" "$P9" agent ctl cancel "$I9"
c "34b.9 ... the picture is gone" bash -c '[ "$(ls -A "$1" | wc -l)" = 0 ]' _ "$MD9"
newagent; P9B=$P; MD9B=$P9B/agent/media
"$C" "$P9B" agent llm set "$ME/fake-llm" --no-media >/dev/null
x "$C" "$P9B" agent ask --image "$M/red.png" show me; I9B=$(printf '%s\n' "$OUT" | tail -1)
"$C" "$P9B" agent llm set "$ME/fake-llm" >/dev/null
xt "34b.9b a llm that takes pictures, then ctl retry -> 0" 0 '' "$C" "$P9B" agent ctl retry
xt "34b.9b ... listen <id>: the answer has the picture's mark" 0 "^echo: show me ${MK}\$" "$C" "$P9B" agent listen "$I9B"

newagent; P10=$P; MD10=$P10/agent/media; : > "$W/m34.log"
"$C" "$P10" agent hook before_received add -b "$W/h/deny-word" >/dev/null
"$C" "$P10" agent hook received add "$W/h/m34-log" >/dev/null
xt "34b.10 before_received blocks a sentence with a picture -> error" E 'before_received hook "deny-word" blocked it' "$C" "$P10" agent ask --image "$M/blue.png" a forbidden thing
c "34b.10 ... no file left" bash -c '[ "$(ls -A "$1" | wc -l)" = 0 ]' _ "$MD10"
xt "34b.10 a sentence it lets through" 0 "^echo: fine words ${MK}\$" "$C" "$P10" agent ask --image "$M/green.png" fine words
c "34b.10 ... the received event JSON has media" waitfor 'python3 -c "import json,sys; L=[json.loads(l) for l in open(sys.argv[1])]; sys.exit(0 if any(e.get(\"event\") == \"received\" and e[\"media\"][0][\"mime\"] == \"image/png\" and e[\"media\"][0][\"path\"].startswith(sys.argv[2]) for e in L) else 1)" "$W/m34.log" "$MD10/"'

newagent; P11=$P; I11=$ID; MD11=$P11/agent/media
"$C" "$P11" agent ask --image "$M/red.png" before the stop >/dev/null
"$C" "$P11" ctl stop >/dev/null; waitfor 'lsl "$K" "$I11${TAB}stopped${TAB}$S"' 200
c "34b.11 stopped: the picture is still in X/agent/media/" bash -c '[ "$(ls -A "$1" | wc -l)" = 1 ]' _ "$MD11"
"$C" "$K" kernel start "$I11" >/dev/null; waitfor '[ "$(ast "$P11")" = idle ]' 200
c "34b.11 started again: the picture is still there and the entry still points to it" hj "$P11" 'open(L[0]["media"][0]["path"], "rb").read()[:4] == b"\x89PNG"'
xt "34b.11 ... asked again: the llm still reads it" 0 "^echo: after the start ${MK}\$" "$C" "$P11" agent ask after the start

newagent; P12=$P; MD12=$P12/agent/media
"$C" "$P12" agent ask --image "$M/red.png" c1 >/dev/null
for i in 2 3 4 5; do "$C" "$P12" agent ask "c$i" >/dev/null; done
xt "34b.12 compact -k 4: the llm that writes the summary gets the picture" 0 '^compacted 6 entries into 1, kept 4$' "$C" "$P12" agent compact -k 4
c "34b.12 ... the summary has the picture's mark; the entry is words only" hj "$P12" 'L[0]["text"].endswith(" [image image/png '"$RB"'B]") and "media" not in L[0]'
c "34b.12 ... and the picture's file is gone" bash -c '[ "$(ls -A "$1" | wc -l)" = 0 ]' _ "$MD12"

newagent; P13=$P; MD13=$P13/agent/media
"$C" "$P13" agent say slow 3 >/dev/null; waitfor '[ "$(ast "$P13")" = busy ]'
xt "34b.13 ask -t 1 --image while the llm is busy: it times out and is withdrawn -> 124" 124 '' "$C" "$P13" agent ask -t 1 --image "$M/green.png" later
c "34b.13 ... the picture is gone" bash -c '[ "$(ls -A "$1" | wc -l)" = 0 ]' _ "$MD13"
waitfor '[ "$(ast "$P13")" = idle ]' 100

newagent; P14=$P; MD14=$P14/agent/media
"$C" "$P14" agent hook before_received add -b "$hdl" >/dev/null
( "$C" "$P14" agent ask -t 20 --image "$M/yellow.png" hold the picture > "$W/m34-14.out" 2>&1; echo "rc=$?" >> "$W/m34-14.out" ) & M14=$!; BG+=("$M14")
sleep 0.7
xt "34b.14 (the first message is in its before_received hook; a save is made now: history ls)" 0 '' "$C" "$P14" agent history ls
xt "34b.14 a second message with the same picture is blocked by the hook" E 'blocked it: m34-hold: blocked' "$C" "$P14" agent ask --image "$M/yellow.png" block this
c "34b.14 ... the first message's picture is still there (not cleaned while it is being taken in)" bash -c '[ "$(ls -A "$1" | wc -l)" = 1 ]' _ "$MD14"
c "34b.14 ... the first ask gets its answer with the picture's mark" waitfor "grep -q '^rc=0\$' \"$W/m34-14.out\" && head -1 \"$W/m34-14.out\" | grep -qE '^echo: hold the picture \[image image/png ${YB}B\]\$'" 200

xt "34b.15 a URL -> 2 (no URLs in this version)" E2 'no URLs' "$C" "$PM" agent ask --image https://x.example/a.png hi

NT=$(ls -d "${TMPDIR:-/tmp}"/aos-media-* 2>/dev/null | wc -l)
xt "34b.16 a one-shot: S agent ask --image" 0 "^echo: one shot ${MK}\$" "$CX" "$S" agent ask --image "$M/red.png" one shot
c "34b.16 ... its copies are taken away when it is over" bash -c '[ "$(ls -d "${TMPDIR:-/tmp}"/aos-media-* 2>/dev/null | wc -l)" = "$1" ]' _ "$NT"
xt "34b.16 a one-shot with a relative path -> 2" E2 'relative path' "$CX" "$S" agent ask --image red.png one shot

# --- step 3: the OpenAI conversion (oailib: llm/litellm and an openai model of the llm kernel) ---
mkdir -p "$W/oai34"; python3 -I "$W/fakeoai.py" "$W/oai34" > "$W/fakeoai34.log" 2>&1 & FO34=$!; BG+=("$FO34")
waitfor '[ -s "$W/oai34/oai.port" ]' 200 || echo "fakeoai (34) did not come up"
URL34=http://127.0.0.1:$(cat "$W/oai34/oai.port")/v1/chat/completions
newagent; P3L=$P; MD3L=$P3L/agent/media
xt "34b.17 llm set llm/litellm against the fake OpenAI" 0 '' "$C" "$P3L" agent llm set "$ME/llm/litellm" --url "$URL34" --model chatgpt-test
xt "34b.17 ask --image: the answer comes back (the fake server saw the request)" 0 '^final: ' "$C" "$P3L" agent ask -t 15 --image "$M/red.png" what colour
c "34b.17 ... the last user message: content is a list, text first, then image_url with a png data URL that decodes to the file" python3 -c 'import json,sys,base64; m=[x for x in json.load(open(sys.argv[1]))["body"]["messages"] if x["role"]=="user"][-1]; c=m["content"]; assert isinstance(c,list) and len(c)==2 and c[0]=={"type":"text","text":"what colour"} and c[1]["type"]=="image_url", m; u=c[1]["image_url"]["url"]; h="data:image/png;base64,"; assert u.startswith(h) and base64.b64decode(u[len(h):])==open(sys.argv[2],"rb").read()' "$W/oai34/oai.req" "$M/red.png"
xt "34b.17 a message with no picture goes as a plain string (as before)" 0 '^final: ' "$C" "$P3L" agent ask -t 15 just words
c "34b.17 ... the earlier picture is sent again, the new message is a plain string" python3 -c 'import json,sys; m=json.load(open(sys.argv[1]))["body"]["messages"]; assert [type(x["content"]).__name__ for x in m if x["role"]=="user"]==["list","str"] and [x for x in m if x["role"]=="user"][-1]["content"]=="just words", m' "$W/oai34/oai.req"
xt "34b.17 a picture and no words: no text block, only the image" 0 '^final: ' "$C" "$P3L" agent ask -t 15 --image "$M/blue.png"
c "34b.17 ... (the last message has one block, an image_url)" python3 -c 'import json,sys; c=[x for x in json.load(open(sys.argv[1]))["body"]["messages"] if x["role"]=="user"][-1]["content"]; assert len(c)==1 and c[0]["type"]=="image_url", c' "$W/oai34/oai.req"
rm -f "$MD3L"/*
xt "34b.18 the agent's copy is gone: ask -> 3, the reason says it cannot send the picture" 3 'litellm: cannot send the picture of history entry [0-9]+: picture 1 \(red.png\) cannot be read' "$C" "$P3L" agent ask -t 15 again
J34="{\"history\": [{\"role\": \"user\", \"text\": \"a\", \"media\": [{\"type\": \"image\", \"mime\": \"image/png\", \"path\": \"$M/red.png\", \"name\": \"red.png\"}]}"
A34=", {\"role\": \"assistant\", \"text\": \"b\", \"media\": [{\"type\": \"image\", \"mime\": \"image/png\", \"path\": \"$M/red.png\"}]}]}"
IN="$J34$A34" xt "34b.18 media on an assistant entry -> 1, names the entry (2)" 1 '^litellm: cannot send the picture of history entry 2: ' "$ME/llm/litellm" --url "$URL34" --model chatgpt-test
IN="$J34, {\"role\": \"user\", \"text\": \"c\", \"media\": [{\"type\": \"image\", \"mime\": \"image/bmp\", \"path\": \"$M/red.png\", \"name\": \"x.bmp\"}]}]}" xt "34b.18 a mime that is not one of the four -> 1, entry 2, picture 1" 1 'history entry 2: picture 1 \(x.bmp\) has mime' "$ME/llm/litellm" --url "$URL34" --model chatgpt-test

# --- step 4: the llm kernel takes pictures only for a model that lists "image" ---
LS34=$W/lk34; mkdir -p "$LS34/llm"; ln -s "$ME/llm-kernel" "$LS34/.exec"
cat > "$LS34/llm/conf.json" <<EOF
{"models": [
  {"name": "yes", "about": "fake-llm, takes pictures", "llm": ["$ME/fake-llm"], "flags": [], "media": ["image"]},
  {"name": "no", "about": "fake-llm, no pictures listed", "llm": ["$ME/fake-llm"], "flags": []},
  {"name": "oaiyes", "about": "an OpenAI upstream, takes pictures", "openai": {"url": "$URL34", "model": "up-1"}, "flags": [], "media": ["image"]},
  {"name": "oaino", "about": "an OpenAI upstream, no pictures listed", "openai": {"url": "$URL34", "model": "up-1"}, "flags": []},
  {"name": "badmedia", "about": "media lists a kind that is not known", "llm": ["$ME/fake-llm"], "media": ["audio"]},
  {"name": "badtype", "about": "media is not a list", "llm": ["$ME/fake-llm"], "media": "image"}
 ]}
EOF
x "$C" "$K" kernel exec "$LS34"; I34=$(printf '%s\n' "$OUT" | tail -1); L34=$K/kernel/procs/$I34
waitfor '[ -S "$L34/.sock" ]' 200
x "$C" "$L34" llm models
c "34b.19 a model whose media is not [\"image\"] is left out of the list (badmedia, badtype)" bash -c 'printf "%s\n" "$0" | cut -f1 | paste -sd, | grep -qx "yes,no,oaiyes,oaino"' "$OUT"
R34="{\"history\": [{\"role\": \"user\", \"text\": \"look\", \"media\": [{\"type\": \"image\", \"mime\": \"image/png\", \"path\": \"$M/red.png\", \"name\": \"red.png\"}]}]}"
P34="{\"history\": [{\"role\": \"user\", \"text\": \"plain\"}, {\"role\": \"assistant\", \"text\": \"ok\"}, {\"role\": \"user\", \"text\": \"look\", \"media\": [{\"type\": \"image\", \"mime\": \"image/png\", \"path\": \"$M/red.png\", \"name\": \"red.png\"}]}]}"
LG34=$L34/llm/ledger/$(date -u +%F)
IN="$R34" xt "34b.19 a model that lists image: a call with a picture -> 0, the fake model read it" 0 '\[image image/png' "$C" "$L34" llm call --model yes
N34=$(wc -l < "$LG34")
IN="$P34" xt "34b.19 a model that does not: -> 2, names the model and the entry (3)" 2 'model "no" does not accept images \(history entry 3\)' "$C" "$L34" llm call --model no
c "34b.19 ... the refused call is not in the ledger" bash -c '[ "$(wc -l < "$1")" = "$2" ]' _ "$LG34" "$N34"
IN='{"history": [{"role": "user", "text": "plain"}]}' xt "34b.19 ... a call without pictures to that model is fine" 0 'plain' "$C" "$L34" llm call --model no
IN="$R34" xt "34b.20 an openai model that lists image: the picture goes out as image_url" 0 '^\{"text"' "$C" "$L34" llm call --model oaiyes
c "34b.20 ... the upstream saw a list with a png data URL, and the model name up-1" python3 -c 'import json,sys; b=json.load(open(sys.argv[1]))["body"]; c=b["messages"][-1]["content"]; assert b["model"]=="up-1" and c[1]["image_url"]["url"].startswith("data:image/png;base64,"), b' "$W/oai34/oai.req"
IN="$R34" xt "34b.20 an openai model that does not list image -> 2" 2 'model "oaino" does not accept images \(history entry 1\)' "$C" "$L34" llm call --model oaino
IN="$J34$A34" xt "34b.20 a picture that cannot go (media on an assistant entry) -> 1, not 2" 1 'cannot send the picture of history entry 2' "$C" "$L34" llm call --model oaiyes
"$C" "$K" kernel rm --kill "$I34" >/dev/null 2>&1
kill "$FO34" 2>/dev/null; wait "$FO34" 2>/dev/null

for i in "$IM" "$I11"; do "$C" "$K" kernel rm --kill "$i" >/dev/null 2>&1; done
