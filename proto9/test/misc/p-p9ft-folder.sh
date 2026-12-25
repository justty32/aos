#!/usr/bin/env bash
# p-p9ft-folder.sh checks how p9ft and aos-mount show a plain folder for tidying ("folder" in its meta.json, aos-spec/other/folder):
# nested, links, loops, views; nodes without it show as before; the kernel leaves it alone.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init p9ft-folder "$1" "$2"
rm -rf "$W"; mkdir -p "$W" || exit 1
export HOME=$W      # a wrong program never reaches the real ~/aos (W was checked against it by init)
cd "$W" || exit 1
P=$H/lib/p9ft
R=$W/r
M=$W/mnt
mounted() { grep -qF " $M fuse.p9ft " /proc/self/mounts; }
cleanup() {
  if mounted; then "$P/aos-unmount" --lazy "$M" >/dev/null 2>&1; fi
  if [ -e "$W/k/state" ]; then "$H/bin/aos-shutdown" "$W/k" >/dev/null 2>&1; fi
}
trap cleanup EXIT

node() { mkdir -p "$1"; if [ -n "$2" ]; then printf '{"ext": [%s]}\n' "$2" >"$1/meta.json"; fi; }
K=$R/kernel/procs
node "$K/a" '"agent"'                        # a registered agent
mkdir -p "$K/bare/agent"                     # not registered: goes by its folders
node "$K/k" '"kernel"'; node "$K/k/kernel/procs/a" '"agent"'
mkdir -p "$K/raw/sub/agent"                  # not registered as a folder: sub does not show
node "$K/box" '"folder"'
mkdir -p "$K/box/mb/agent/mail/door/spool" "$K/box/.hid" "$K/box/@at" "$K/box/agent" "$K/box/kernel/procs/no"
echo x >"$K/box/note.txt"
node "$K/box/in" '"folder"'; mkdir -p "$K/box/in/deep/agent/mail"
node "$K/box/in/a" '"agent"'
node "$W/away/w" '"agent", "kernel"'; node "$W/away/w/kernel/procs/c" '"agent"'
ln -s "$W/away/w" "$K/box/link"
ln -s .. "$K/box/in/back"                    # to box: on the way here
ln -s "$R" "$K/box/top"                      # to the root: on the way here

cat >"$W/show.py" <<'P'
# show.py: prints the nodes p9ft shows under a root for one rule, one path a line (names starting with @ or . left out).
import sys
sys.path.insert(0, sys.argv[1])
import tree
view = sys.argv[3]
t = tree.Tree(sys.argv[2], [('v', None if view == 'normal' or '=' in view else view)], flat='v')


def walk(path, depth):
    for n, e in sorted(t.entries(path).items()):
        if e[0] == 'dir' and n[0] not in '@.' and depth < 8:
            print('/'.join(path[1 if '=' in view else 0:] + (n,)))
            walk(path + (n,), depth + 1)


walk(('@-' + view,) if '=' in view else (), 0)
P
show() { python3 -I -B "$W/show.py" "$P" "$R" "$1"; }
t normal 0 'a
bare
box
box/agent
box/in
box/in/a
box/in/deep
box/kernel
box/link
box/link/c
box/mb
k
k/a
raw' '' show normal
t view-folder 0 'box
box/in' '' show folder
t view-agent 0 'a
a@in
a@k
bare
link
link/c' '' show agent
t view-kernel 0 'k
link' '' show kernel
t nohave-folder 0 'a
a@in
agent
bare
deep
k
k/a
kernel
link
link/c
mb
raw' '' show nohave=folder
t real-path 0 "$K/box/mb" '' python3 -I -B -c '
import sys
sys.path.insert(0, sys.argv[1])
import tree
print(tree.Tree(sys.argv[2], [("v", None)], flat="v").entries(("box", "mb"))["@real"][1])' "$P" "$R"
t no-warning 0 '[]' '' python3 -I -B -c '
import sys
sys.path.insert(0, sys.argv[1])
import tree
print(tree.Tree(sys.argv[2], [("v", None)], flat="v").missing(["folder", "agent", "kernel"]))' "$P" "$R"

# one place under a kernel and linked into a folder: under the kernel it goes by its folders, whichever is looked at first
O=$W/r2/kernel/procs
node "$O/z" '"folder"'; node "$O/k" '"kernel"'; mkdir -p "$O/k/kernel/procs/u/odd"
ln -s "$O/k/kernel/procs/u" "$O/z/u"
t missing-both-ways 0 "['none']" '' python3 -I -B -c '
import sys
sys.path.insert(0, sys.argv[1])
import tree
print(tree.Tree(sys.argv[2], [("v", None)], flat="v").missing(["odd", "none"]))' "$P" "$W/r2"

# without the registration, the same folders show as before
mv "$K/box/meta.json" "$W/kept.json"
t unregistered 0 'a
bare
box
box/no
k
k/a
raw' '' show normal
t unregistered-agent 0 'a
a@k
bare
box' '' show agent
mv "$W/kept.json" "$K/box/meta.json"

# a real kernel leaves it alone, over a stop and start too
mkdir "$W/k"
if ! "$H/bin/aos-boot" "$W/k" >"$W/boot.log" 2>&1; then fail=$((fail+1)); echo "FAIL boot"; sed 's/^/  /' "$W/boot.log"; finish; exit; fi
mkdir -p "$W/k/kernel/procs/box/mb/agent/mail"
echo '{"ext": ["folder"]}' >"$W/k/kernel/procs/box/meta.json"
t kernel-ls 0 '' '' "$H/bin/aos" req "$W/k" kernel ls
"$H/bin/aos" req "$W/k" kernel exec --name box /bin/true >"$W/exec.out" 2>&1; rc=$?
t exec-refused 0 '' '' test "$rc" -ne 0
t exec-says-there 0 '' '' grep -q 'is there already' "$W/exec.out"
"$H/bin/aos-shutdown" "$W/k" >"$W/down.log" 2>&1
t boot-again 0 '' '' eval '"$H/bin/aos-boot" "$W/k" >"$W/boot2.log" 2>&1'
t kept 0 '' '' test -d "$W/k/kernel/procs/box/mb/agent/mail" -a -f "$W/k/kernel/procs/box/meta.json"
find "$W/k" -maxdepth 2 -type f \( -name 'log*' -o -name '*.log' \) -exec cat {} + >"$W/all.log"
cat "$W/boot2.log" >>"$W/all.log"
t log-read 0 '' '' test -s "$W/all.log"
t log-silent 1 '' '' grep -w box "$W/all.log"

if ! command -v fusermount3 >/dev/null || [ ! -r /dev/fuse ] || [ ! -w /dev/fuse ]; then
  echo "SKIP mount: needs fusermount3 and /dev/fuse"
  finish; exit
fi
t mount 0 "$M" '' "$P/aos-mount" "$W/k" "$M"
t mount-ls 0 '@real
mb' '' env LC_ALL=C ls "$M/box"
t mount-real 0 "$W/k/kernel/procs/box/mb" '' readlink "$M/box/mb/@real"
t unmount 0 '' '' eval '"$P/aos-unmount" "$M" >"$W/unmount.log" 2>&1'
t view-folder-mount 0 "$M" '' "$P/aos-mount" --view folder "$W/k" "$M"
t view-folder-ls 0 '@real
@state
box' '' env LC_ALL=C ls "$M"
t unmount-2 0 '' '' eval '"$P/aos-unmount" "$M" >"$W/unmount.log" 2>&1'
finish
