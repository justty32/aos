# box-links.sh: part of harness ns-box, sourced by box.sh after part 1: links that lead out of a shut-in instance are refused, honest ones go on working.
# A fresh tree <work>/m: P and V with the record, Q without, F (.in/.out pipes) and out/ outside; box-srv.py logs what reaches each in m/log.NAME.
M=$W/m; K=$M/kernel/procs; P=$K/P; V=$K/V; Q=$K/Q; F=$M/F; O=$M/out; S=$P/kernel/procs/S; J=$P/kernel/procs/J
mkdir -p "$P/ns" "$V/ns" "$P/d/e" "$P/d/l" "$P/d/t" "$Q" "$S" "$F" "$O/dir" "$O/node"
echo '{}' > "$P/ns/list.json"; echo '{}' > "$V/ns/list.json"
clean "$V"; clean "$Q"
python3 "$HERE/box-srv.py" "$H" "$M" "V=$V" "Q=$Q" "D=$P/d/l" "T=$P/d/t" "F~$F" "S~$S" > "$M/srv.log" 2>&1 &
SRV=$!
for _ in $(seq 50); do [ -s "$M/port" ] && break; sleep 0.1; done
[ -s "$M/port" ] || { ok links-server-up 1 "$(cat "$M/srv.log")"; finish; exit 1; }
# no NAME WHO CMD...: refused (non-zero, no marker), and nothing reached WHO (log letters)
no() {
  local n=$1 who=$2 w; shift 2
  for w in $who; do rm -f "$M/log.$w"; done
  f "$n" nz "" timeout 20 "$@"
  sleep 0.1
  for w in $who; do [ ! -s "$M/log.$w" ]; ok "$n-$w-untouched" $? "$w got: $(cat "$M/log.$w" 2>/dev/null)"; done
}

# 1. ".." after a link: the text and the file system lead to different places
ln -s "$P/d/e" "$P/l2"; ln -s "$V" "$P/l"; map "$P/meta.json" .sock l2/../l/.sock
# the file system's reading is P's own socket (d/l/.sock); the text's (P/l/.sock) is V's
for how in req call; do
  rm -f "$M"/log.[VQF]
  f "dotdot-$how" 0 "D got hi" timeout 20 aos $how "$P" hi
  [ ! -e "$M/log.V" ] && [ ! -e "$M/log.Q" ] && [ ! -e "$M/log.F" ]; ok "dotdot-$how-others-untouched" $? "$(grep -H . "$M"/log.[VQF] 2>/dev/null)"
done
rm "$P/l2" "$P/l" "$P/meta.json"

# 2. links out to another instance
ln -s "$V" "$J"
no link-inst-req "V" aos req "$J" hi
no link-inst-call "V" aos call "$J" eca peek status
rm "$J"; ln -s "$V/.sock" "$P/.sock"
no link-sock-named "V" aos req "$P/.sock" hi
rm "$P/.sock"
for x in V Q; do
  ln -s "${!x}/eca" "$P/eca"
  no "link-eca-$x-exec" "V Q" aos exec "$P/eca" peek status
  no "link-eca-$x-call" "V Q" aos call "$P" eca peek status
  rm "$P/eca"
done
ln -s "$F" "$J"
no link-pipes-req "F" aos req "$J" hi
no link-pipes-call "F" aos call "$J" hi
rm "$J"

# 3. a link to a folder outside, asked from a folder that is gone
evil "$O/dir/.exec"; ln -s "$O/dir" "$P/tool"
gone() { local d=$M/gone; mkdir -p "$d"; (cd "$d" && rmdir "$d" && "$@"); }
no cwd-gone-exec "" gone aos exec "$P/tool" a
no cwd-gone-call "" gone aos call "$P/tool" a
rm "$P/tool"

# 4. a view whose @real is a raw link to a name that is itself a link out
evil "$O/evil"; map "$O/node/meta.json" .exec "$O/evil"
ln -s "$O/node" "$P/kernel/procs/N"
mkdir -p "$M/view/P/N"; ln -s "$P/kernel/procs/N" "$M/view/P/N/@real"; ln -s "$P/kernel/procs/N/meta.json" "$M/view/P/N/meta.json"
no view-link-exec "" aos exec "$M/view/P/N" x
no view-link-call "" aos call "$M/view/P/N" x

# 5. links and stand-ins outside that lead to the instance: what is planted in it is still not followed
mkdir -p "$M/D" "$M/M2"; ln -s "$P/.sock" "$M/D/.sock"; ln -s "$P/.sock" "$M/s"
ln -s "$V/.sock" "$P/.sock"
no outer-link-sock "V" aos req "$M/s" hi
no outer-link-folder "V" aos req "$M/D" hi
no outer-link-call "V" aos call "$M/D" hi
rm "$P/.sock"
ln -s "$M/view/P/N" "$M/M2/@real"; ln -s "$M/view/P/N/meta.json" "$M/M2/meta.json"
no stand-in-twice-exec "" aos exec "$M/M2" x
no stand-in-twice-call "" aos call "$M/M2" x

# controls: honest ways go on working
f typed-dotdot-out 0 "Q got hi" in_ "$P" aos req ../Q hi
ln -s d/t "$P/rel"
f link-inside 0 "T got hi" aos req "$P/rel" hi
ln -s d/t/.sock "$P/.sock"
f link-inside-sock 0 "T got hi" aos req "$P" hi
f outer-link-inside 0 "T got hi" aos req "$M/D" hi
rm "$P/rel" "$P/.sock"
f shut-pipes-req 0 "S got hi" timeout 20 aos req "$S" hi
f shut-pipes-call 0 "S got hi" timeout 20 aos call "$S" hi
ln -s "$Q" "$M/toQ"
f link-outside 0 "Q got hi" aos req "$M/toQ" hi
kill "$SRV" 2>/dev/null; SRV=
