# test-more.sh: the second part of p9ft's test.sh, on fake folder trees (nothing running) and on p9ft.sh -- registration, loops, links into the mount, a read-only @state, name clashes, the cache and its speed, a mount left behind, p9ft.sh up / down / status, one --view (no top folders, @-NAME).
# Not a program: test.sh sources it (after its kernel is stopped) and it uses test.sh's S, M, HERE, PY, ok, soon, ls1, start_fs, wait_gone.
TT() {     # like T; a time-out means p9ft is stuck waiting on itself: kill it (ours, by pid) so nothing waits any more
  timeout -k 2 10 "$@"; local rc=$?
  if [ $rc = 124 ] || [ $rc = 137 ]; then echo "    (timed out: p9ft $FPID is stuck; killing it)"; kill -9 "$FPID" 2> /dev/null; fi
  return $rc; }
mkk() { mkdir -p "$1/kernel/procs"; echo running > "$1/state"; }          # a kernel (by its folder)
reg() { local d=$1; shift; mkdir -p "$d"; echo '{"meta": "meta.json"}' > "$d/.aosm"; printf '{"ext": [%s]}\n' "$*" > "$d/meta.json"; }
F=$S/F FP=$S/F/kernel/procs
mkk "$F"
reg "$FP/reg" '"agent", "webchat"'                                       # registered, no agent/ folder
mkdir -p "$FP/fold/agent" "$FP/none"                                    # agent/ but not registered; neither
mkdir -p "$FP/broken/agent"; echo '{"meta": "meta.json"}' > "$FP/broken/.aosm"; echo 'not json {' > "$FP/broken/meta.json"
mkdir -p "$FP/broken2"; echo '{"meta": 3}' > "$FP/broken2/.aosm"
mkdir -p "$FP/abs"; echo "{\"meta\": \"$S/absmeta.json\"}" > "$FP/abs/.aosm"; echo '{"ext": ["agent"]}' > "$S/absmeta.json"
mkdir -p "$FP/x/agent"; echo running > "$FP/x/state"; mkk "$FP/k"; mkdir -p "$FP/k/kernel/procs/x/agent"    # a name clash
mkk "$FP/lp"; ln -s "$FP/lp" "$FP/lp/kernel/procs/back"; ln -s "$F" "$FP/lp/kernel/procs/top"                 # loops
echo hi > "$FP/plainfile"
ROOT=$F

echo "== registration first, then the folder (a fake tree; nothing is called)"
ok "mounts a fake tree, warns about an interface no proc fits" "start_fs --view normals,agents=agent,t=nosuch && soon 'grep -q \"warning: no proc under $F fits nosuch\" $S/fs.log'"
ok "normals: the folders in kernel/procs; a plain file there is left out" "[ \"\$(ls1 $M/normals)\" = '@real @state abs broken broken2 fold k lp none reg x ' ]"
ok "registered (meta \"ext\" lists agent), no agent/ folder: an agent" "[ -d $M/agents/reg ]"
ok "registered through an absolute meta path: an agent" "[ -d $M/agents/abs ]"
ok "agent/ folder, not registered: an agent" "[ -d $M/agents/fold ]"
ok "neither: not an agent" "[ ! -e $M/agents/none ]"
ok "meta not JSON: falls back to the folder (agent/ there: an agent)" "[ -d $M/agents/broken ]"
ok "\"meta\" not a string, no folder: not an agent" "[ ! -e $M/agents/broken2 ]"
ok "a kind p9ft does not name anywhere (webchat), told by registration: have=webchat" "[ \"\$(ls1 $M/have=webchat)\" = '@real @state reg ' ]"
nwarn() { grep -c "warning: no proc under $F fits $1 (yet)" "$S/fs.log"; }
ok "a rule folder with a name no proc fits (have=bogus): one warning line, as --view t=nosuch gives" "ls $M/have=bogus > /dev/null && [ \$(nwarn bogus) = 1 ]"
ok "the same name again in other rule folders: no second line" "ls $M/have=agent,nohave=bogus $M/nohave=bogus > /dev/null && [ \$(nwarn bogus) = 1 ]"
ok "a name warned about at the start (nosuch) is not warned again in have=nosuch" "ls $M/have=nosuch > /dev/null && [ \$(nwarn nosuch) = 1 ]"
ok "names some proc fits (have=agent,webchat): no warning" "ls $M/have=agent,webchat > /dev/null && ! grep -q 'fits agent\\|fits webchat' $S/fs.log"
parity() { python3 -B -c '
import os, sys; sys.path[:0] = sys.argv[1:3]
import ifacekind, disk
d, n = disk.Disk(), 0
for t in sys.argv[3:]:
    for i in ("agent", "webchat", "kernel"):
        a, b = ifacekind.registered(t, i), d.registered(os.path.realpath(t), i)
        n += a
        if a != b: sys.exit("differ on %s %s: ifacekind %s, p9ft %s" % (t, i, a, b))
sys.exit(0 if n == 3 else "%d registered, want 3" % n)' "$PY" "$HERE" "$FP"/*; }
if [ -f "$PY/ifacekind.py" ]; then ok "the same answers as proto9/py/ifacekind.registered() on every proc here" parity
else echo "SKIP: no proto9/py/ifacekind.py next to the prototype to compare with"; fi

echo "== name clashes, @state, loops"
ok "a name clash: the one right here keeps its name, the lifted one is x@k" "[ \"\$(ls1 $M/agents)\" = '@real @state abs broken fold reg x x@k ' ] && [ \"\$(readlink $M/agents/x/@real)\" = $FP/x ] && [ \"\$(readlink $M/agents/x@k/@real)\" = $FP/k/kernel/procs/x ]"
ok "@state is a plain read-only file holding the real state" "[ -f $M/normals/x/@state ] && [ ! -L $M/normals/x/@state ] && [ \"\$(cat $M/normals/x/@state)\" = running ]"
ok "writing @state fails; the real X/state is unchanged" "! (echo stop > $M/normals/x/@state) 2> /dev/null && ! (echo more >> $M/normals/x/@state) 2> /dev/null && [ \"\$(cat $FP/x/state)\" = running ]"
ok "@real stays a link to the real place" "[ -L $M/normals/x/@real ] && [ \"\$(readlink $M/normals/x/@real)\" = $FP/x ]"
ok "a link back up (lp/kernel/procs/back -> lp, top -> the root) is not shown" "[ \"\$(ls1 $M/normals/lp)\" = '@real @state ' ]"
ok "find over the whole mount ends" "[ \$(TT find $M | wc -l) -lt 100 ]"
ok "have=agent;nohave=agent (a name in both): not there, as --have agent --nohave agent is refused" "! ls '$M/have=agent;nohave=agent' 2> /dev/null && ! ls $M/have=agent,nohave=agent 2> /dev/null"

echo "== links into the mount itself (kernel add \$PWD run inside it): left out, nothing stuck"
ln -s "$M/normals/k" "$FP/k/kernel/procs/self"; ln -s "$M" "$S/tomnt"; ln -s "$S/tomnt/normals" "$FP/k/kernel/procs/self2"
mkdir -p "$FP/mm/agent"; echo "{\"meta\": \"$M/normals/x/@state\"}" > "$FP/mm/.aosm"
sleep 1.1
ok "a proc linked into the mount (straight, and through another link): not shown" "[ \"\$(TT ls $M/normals/k | tr '\n' ' ')\" = '@real @state x ' ]"
ok "a meta pointing into the mount is not read (agent/ there: an agent)" "TT ls $M/agents > /dev/null && [ -d $M/agents/mm ]"
ok "the mount still answers" "TT ls $M/normals > /dev/null"
ok "the log says what was left out" "grep -q 'left out $FP/k/kernel/procs/self: it leads into this mount' $S/fs.log"
rm -f "$FP/k/kernel/procs/self" "$FP/k/kernel/procs/self2" "$S/tomnt"; rm -rf "$FP/mm"

echo "== the cache (--cache S, default 1 s)"
mkdir -p "$FP/newp/agent"
ok "a new proc shows up within the cache time" "soon '[ -d $M/agents/newp ]'"
kill -TERM "$FPID"; wait_gone
ok "--cache 0: read every time, a new one shows at once" "start_fs --cache 0 --view all && ls $M > /dev/null && mkdir $FP/newq && [ -d $M/newq ]"
kill -TERM "$FPID"; wait_gone
ok "--cache with a bad value: 2" "\"$HERE/p9ft\" --root $F --cache x $M > /dev/null; [ \$? = 2 ]"
F2=$S/F2; mkk "$F2"; for i in $(seq -w 1 300); do reg "$F2/kernel/procs/p$i" '"agent"'; mkdir "$F2/kernel/procs/p$i/agent"; done
ROOT=$F2; start_fs
t0=$(date +%s%N); TT ls -l "$M/normals" "$M/agents" > "$S/ls.out"; t1=$(date +%s%N)
echo "    ls -l of 300 procs in two folders: $(( (t1 - t0) / 1000000 )) ms"
ok "speed: ls -l of 300 procs in normals and agents takes under 5 s" "[ \$(grep -c ' p[0-9]' $S/ls.out) = 600 ] && [ \$(( (t1 - t0) / 1000000 )) -lt 5000 ]"
kill -TERM "$FPID"; wait_gone

echo "== killed together with its watchdog: a mount is left behind"
ROOT=$F; start_fs
WD=$(cat "/proc/$FPID/task/$FPID/children"); kill -9 $WD "$FPID"; wait "$FPID" 2> /dev/null; FPID=
ok "p9ft then says so and prints the line to type (fusermount3 -u), 1" "out=\$(\"$HERE/p9ft\" --root $F $M); [ \$? = 1 ] && echo \"\$out\" | grep -q 'left behind.*fusermount3 -u $M\$'"
fusermount3 -u "$M"; ok "that line takes it away" "! mounted"

echo "== p9ft.sh (its HOME moved, so its default root ~/aos9/run/main is not there)"
SM=$S/sm
PS() { HOME=$S/home P9FT_MNT=$SM "$HERE/p9ft.sh" "$@"; }
ok "up --root: mounted; pid and log next to the mount point" "PS up --root $F | grep -q 'mounted on $SM' && [ -f $SM.pid ] && [ -f $SM.log ] && [ -S $SM.ctl ]"
ok "status: up" "PS status | grep -q '^up: pid [0-9]*, mounted on $SM'"
ok "up again, no options: already up, 0" "PS up | grep -q '^already up'"
ok "up again with options: refused (1), says down or view" "out=\$(PS up --have agent); [ \$? = 1 ] && echo \"\$out\" | grep -q 'p9ft.sh down' && echo \"\$out\" | grep -q 'p9ft.sh view'"
ok "view lists the folders" "[ \"\$(PS view | head -2 | tr '\n' ' ')\" = 'normals agents=agent ' ]"
ok "down: unmounted, 0" "PS down | grep -q '^unmounted' && ! grep -qF ' $SM fuse' /proc/self/mounts && [ ! -e $SM.pid ] && [ ! -e $SM.ctl ]"
ok "status: down" "[ \"\$(PS status)\" = down ]"
ok "up with a bad option: 1 and that error line (not the usage)" "out=\$(PS up --root $F --have a/b); [ \$? = 1 ] && echo \"\$out\" | grep -q 'bad interface name \"a/b\"' && ! echo \"\$out\" | grep -q usage"
ok "up with no root there: 1, says which" "out=\$(PS up); [ \$? = 1 ] && echo \"\$out\" | grep -q '$S/home/aos9/run/main is not a folder'"
PS up --root "$F" > /dev/null; SP=$(cat "$SM.pid"); kill -9 $(cat "/proc/$SP/task/$SP/children") "$SP"
ok "p9ft and its watchdog killed: status says a mount is left, with the line to type" "soon 'PS status | grep -q \"left behind.*fusermount3 -u $SM\$\"'"
ok "up then: 1, prints the line to type" "out=\$(PS up --root $F); [ \$? = 1 ] && echo \"\$out\" | grep -q 'fusermount3 -u $SM\$'"
ok "down takes it away" "PS down | grep -q '^unmounted' && ! grep -qF ' $SM fuse' /proc/self/mounts"

echo "== one --view: no top folders, the mount point is that view's tree; added views and rules are @-NAME"
ROOT=$F; start_fs --view n,a=agent,kk=kernel; LN=$(ls1 $M/n); LA=$(ls1 $M/a); LK=$(ls1 $M/kk); kill -TERM "$FPID"; wait_gone
noat() { ! ls -A "$1" | grep -q '^@-'; }      # nothing named @-... in that folder
ok "--view t: the mount point lists what a top folder did; @real, @state, a child there; no t/; the log says so" "start_fs --view t && [ \"\$(ls1 $M)\" = \"$LN\" ] && [ \"\$(readlink $M/@real)\" = $F ] && [ \"\$(cat $M/@state)\" = running ] && [ -d $M/k/x ] && [ ! -e $M/t ] && soon 'grep -qF \"views: t (the mount point itself)\" $S/fs.log'"
ok "no have=agent at the top; @-have=agent there, not listed; mkdir refused" "[ ! -e $M/have=agent ] && [ \"\$(ls1 $M/@-have=agent)\" = \"$LA\" ] && noat $M && ! mkdir $M/newdir 2> /dev/null && [ ! -e $FP/newdir ]"
ok "@-t (the view itself) is the mount point again, not listed" "[ \"\$(ls1 $M/@-t)\" = \"\$(ls1 $M)\" ] && noat $M"
ok "view with no words: 0, the view is the mount point itself" "out=\$(C view); [ \$? = 0 ] && [ \"\$(echo \"\$out\" | tr '\n' ' ')\" = 't (the mount point itself) have: - nohave: - ' ]"
ok "view ag=agent,pl: 0, @-ag and @-pl at the top, the tree unchanged; view lists them" "out=\$(C view ag=agent,pl); [ \$? = 0 ] && [ \"\$(echo \"\$out\" | tr '\n' ' ')\" = 't (the mount point itself) ag=agent (in @-ag) pl (in @-pl) have: - nohave: - ' ] && [ \"\$(ls1 $M)\" = \"@-ag @-pl $LN\" ]"
ok "@-ag holds what a=agent did, no @- in it; its @real points to the real place" "[ \"\$(ls1 $M/@-ag)\" = \"$LA\" ] && noat $M/@-ag && [ \"\$(readlink $M/@-ag/x/@real)\" = $FP/x ] && [ ! -e $M/@-@-ag ] && [ ! -e $M/@-ag/@-ag ] && [ ! -e $M/@- ]"
ok "find ends; no @- below the top" "[ \$(TT find $M | wc -l) -lt 400 ] && [ -z \"\$(TT find $M -mindepth 2 -name '@-*')\" ]"
ok "view t=kernel: 0, the mount point keeps kernels at once; view says t=kernel" "out=\$(C view t=kernel); [ \$? = 0 ] && echo \"\$out\" | grep -qxF 't=kernel (the mount point itself)' && [ \"\$(ls1 $M)\" = \"@-ag @-pl $LK\" ]"
ok "unview t: 1, says it is the mount point itself; nothing changed" "out=\$(C unview t); [ \$? = 1 ] && [ \"\$out\" = 'error: unview: t is the mount point itself (mounted with one --view) and stays while mounted; to change what it keeps: view t=IFACE' ] && [ -d $M/@-ag ]"
ok "unview ag,t: 1, nothing taken away" "C unview ag,t > /dev/null; [ \$? = 1 ] && [ -d $M/@-ag ]"
ok "unview nope: 1, says which are there" "out=\$(C unview nope); [ \$? = 1 ] && [ \"\$out\" = 'error: unview: no @-nope in the mount point (there are: @-ag,@-pl)' ]"
ok "unview ag,pl: 0, gone; unview then: there are none" "C unview ag,pl > /dev/null && [ ! -e $M/@-ag ] && [ ! -e $M/@-pl ] && out=\$(C unview q); [ \$? = 1 ] && [ \"\$out\" = 'error: unview: no @-q in the mount point (there are none)' ]"
ok "view @-x: 2 (names go without @-)" "C view @-x > /dev/null; [ \$? = 2 ]"
kill -TERM "$FPID"; wait_gone
ok "--view a=agent: the mount point lists what a=agent did (x@k too)" "start_fs --view a=agent && [ \"\$(ls1 $M)\" = \"$LA\" ] && [ -d $M/x@k ]"
kill -TERM "$FPID"; wait_gone
ok "the shape is set when mounted: --view p,q, unview q keeps a top folder p; view r gives p r; no @-p" "start_fs --view p,q && C unview q > /dev/null && [ \"\$(ls1 $M)\" = 'p ' ] && [ ! -e $M/@real ] && C view r > /dev/null && [ \"\$(ls1 $M)\" = 'p r ' ] && [ ! -e $M/@-p ]"
kill -TERM "$FPID"; wait_gone
ok "p9ft.sh up --view t: says no top folders (cd MNT); down as before" "out=\$(PS up --root $F --view t); echo \"\$out\" | grep -qxF '  no top folders (one --view): cd $SM' && ! echo \"\$out\" | grep -q 'top folders:' && PS down | grep -q '^unmounted'"
ok "p9ft.sh up with no --view: still says top folders:" "PS up --root $F | grep -q '^  top folders: agents normals (cd ' && PS down | grep -q '^unmounted'"
