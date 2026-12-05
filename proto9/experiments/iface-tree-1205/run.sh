#!/bin/bash
# run.sh: one run of every example (interfaces in iface/ and bad/, objects built in a temp dir), with the wanted exit codes. usage: ./run.sh > out.txt 2>&1
cd "$(dirname "$0")" || exit 2
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
export PYTHONDONTWRITEBYTECODE=1
umask 022
ME=$PWD; F=$ME/aos-fits; SPEC=../iface-spec-1205/ex
W=$(mktemp -d "${TMPDIR:-/tmp}/iface-tree-v5-XXXXXX") || exit 2
trap 'chmod -R u+rwX "$W"; rm -rf "$W"' EXIT
O=$W/obj; I=$W/iface; mkdir -p "$O" "$I"
ok=0; no=0

t() {  # t <wanted exit> [--option=value...] <object> <iface>: run once, print what it says
  local want=$1 out e; shift
  local opts=("${@:1:$#-2}") o=${@: -2:1} i=${@: -1}
  out=$("$F" "${opts[@]}" "$o" "$i" 2>&1); e=$?
  printf '$ aos-fits %s%s %s\n' "${opts[*]}${opts[*]:+ }" "${o#$W/}" "${i#$W/}"
  [ -n "$out" ] && printf '%s\n' "$out" | sed "s|$W/||g; s|$ME/||g; s|${ME%/*}/|../|g; s/^/  /"
  if [ "$e" = "$want" ]; then ok=$((ok+1)); echo "  -> $e"; else no=$((no+1)); echo "  -> $e   NOT AS WANTED (want $want)"; fi
}
says() {  # says <line> <object> <iface>: the output has exactly this line (messages, 12-05 seg. 60)
  local want=$1 out; out=$("$F" "$2" "$3" 2>&1 | sed "s|$W/||g")
  if printf '%s\n' "$out" | grep -qxF -- "  $want" || printf '%s\n' "$out" | grep -qxF -- "$want"; then ok=$((ok+1)); echo "says  ${2#$W/} ${3#$W/}: $want"
  else no=$((no+1)); echo "DOES NOT SAY  ${2#$W/} ${3#$W/}: $want"; printf '%s\n' "$out" | sed 's/^/  got: /'; fi
}
same() {  # same <object> <name>: the folder and the .schema.json of one interface give the same exit and lines
  local a b
  a=$("$F" "$1" "$2" 2>&1; echo "-> $?"); b=$("$F" "$1" "iface/$2.schema.json" 2>&1; echo "-> $?")
  if [ "$a" = "$b" ]; then ok=$((ok+1)); echo "same  ${1#$W/} $2 ($(echo "$a" | tail -1))"
  else no=$((no+1)); echo "DIFF  ${1#$W/} $2"; echo "$a" | sed 's/^/  folder: /'; echo "$b" | sed 's/^/  schema: /'; fi
}

# objects
kern() { mkdir -p "$O/$1" && : > "$O/$1/exec" && chmod 755 "$O/$1/exec"; }
proc() { mkdir -p "$1" && : > "$1/ctl" && chmod 600 "$1/ctl" && : > "$1/state"; }
kern K; proc "$O/K/procs/alice"; proc "$O/K/procs/bob"; mkdir -p "$O/K/procs/.aos"; : > "$O/K/procs_ctl"; chmod 755 "$O/K/procs_ctl"
kern K1
kern Knox; chmod 644 "$O/Knox/exec"
mkdir -p "$O/Kdir/exec"                                                     # exec is a folder
cp -a "$O/K" "$O/Kjunk"; : > "$O/Kjunk/procs/junk"
cp -a "$O/K" "$O/Kfile"; rm -rf "$O/Kfile/procs"; : > "$O/Kfile/procs"
cp -a "$O/K" "$O/Khalf"; rm "$O/Khalf/procs/bob/state"
mkdir -p "$O/A/.aos/.meta" && : > "$O/A/.aos/.meta/call" && chmod 755 "$O/A/.aos/.meta/call"
mkdir -p "$O/Atop/.meta" && : > "$O/Atop/.meta/call" && chmod 755 "$O/Atop/.meta/call"
kern Kbroken; ln -s /nonexistent-$$ "$O/Kbroken/procs_ctl"; mkdir "$O/Kbroken/procs"
chmod 700 "$(kern K700; echo "$O/K700")"

echo "# 1. the examples in iface/: folder and .schema.json, by name"
t 0 "$O/K" kernel-a01
t 0 "$O/K" kernel-a02
t 0 "$O/K" iface/kernel-a02.schema.json
t 0 "$O/K1" kernel-a01
t 1 "$O/K1" kernel-a02
t 1 "$O/Knox" kernel-a01
t 0 "$O/Kdir" kernel-a01
t 1 "$O/Kjunk" kernel-a02
t 1 "$O/Kfile" kernel-a02
t 1 "$O/Khalf" kernel-a02
t 1 "$O/Kbroken" kernel-a02
t 0 "$O/K/procs/alice" proc-a01
t 0 "$O/K/procs" procs-a01
t 0 "$O/A" agent-a01
t 1 "$O/Atop" agent-a01
t 0 "$O/K700" kernel-a01
t 2 "$O/nothing" kernel-a01
t 2 "$O/K" no-such-name

echo; echo "# 2. one interface, two writings: same exit and same lines"
for o in K K1 Knox Kdir Kjunk Kfile Khalf Kbroken A Atop; do for n in kernel-a01 kernel-a02 agent-a01; do same "$O/$o" $n; done; done
same "$O/K/procs/alice" proc-a01; same "$O/K/procs" procs-a01; same "$O/Kjunk/procs" procs-a01

echo; echo "# 3. a leaf's own x is asked for, no other bit (seg. 65); a folder's own mode is not, only .aos/mode (seg. 60); owner, group only when written"
mkdir -p "$I/strict" && : > "$I/strict/secret" && chmod 600 "$I/strict/secret"   # strict/ is drwxr-xr-x, secret is -rw-------
mkdir -p "$O/S" && : > "$O/S/secret"
t 0 "$O/S" "$I/strict"                                                      # interface 600, object 644: only x is asked for (seg. 65; was 1)
chmod 600 "$O/S/secret"; t 0 "$O/S" "$I/strict"
chmod 711 "$O/S"; t 0 "$O/S" "$I/strict"                                   # strict/ is drwxr-xr-x, S is drwx--x--x: a folder's own mode is not asked for
chmod 700 "$I/strict"; t 0 "$O/S" "$I/strict"; chmod 755 "$I/strict"       # nor does it follow the umask of the interface's machine
mkdir -p "$I/strict/.aos" && echo drwxr-xr-x > "$I/strict/.aos/mode"; t 1 "$O/S" "$I/strict"   # only what .aos/mode says
says "obj/S: mode is drwx--x--x, want drwxr-xr-x" "$O/S" "$I/strict"; rm -r "$I/strict/.aos"   # the object itself: its own path, not "." (12-05 "都按照推薦")
mkdir -p "$I/tight/.aos" && echo drwx------ > "$I/tight/.aos/mode" && : > "$I/tight/exec" && chmod 755 "$I/tight/exec"
mkdir -p "$I/ontop/.aos" && echo "$I/tight" > "$I/ontop/.aos/override"; t 1 "$O/K" "$I/ontop"   # stacking: the base's .aos/mode stays (the folder's own mode does not cover it)
chmod 700 "$O/K700"; t 0 "$O/K700" "$I/ontop"
mkdir -p "$I/hasdir/sub" "$O/HF" "$O/HD/sub" && : > "$O/HF/sub"; t 1 "$O/HF" "$I/hasdir"; t 0 "$O/HD" "$I/hasdir"   # an empty folder in an interface still asks for a folder (seg. 64)
chmod 700 "$O/HD/sub"; t 0 "$O/HD" "$I/hasdir"
chmod 755 "$O/S"; rm "$O/S/secret"; mkdir -m 600 "$O/S/secret"; t 0 "$O/S" "$I/strict"
mkdir -p "$I/root/.aos" && : > "$I/root/x" && echo root > "$I/root/.aos/owner"; mkdir -p "$O/R" && : > "$O/R/x"
t 1 "$O/R" "$I/root"
printf '{"owner":"root"}\n' > "$I/root/x"; rm "$I/root/.aos/owner"; t 1 "$O/R" "$I/root"
printf '{"mode":"aaaaaaaaaa"}\n' > "$I/root/x"; t 0 "$O/R" "$I/root"                     # owner, group not written = do not care
mkdir -p "$I/anyone/.aos" && echo daaaaaaaaa > "$I/anyone/.aos/mode"; t 0 / "$I/anyone"      # / belongs to root: still fits
printf '{"owner":"?"}\n' > "$I/root/x"; t 2 "$O/R" "$I/root"                                 # ? is no longer taken (owner, group)
printf '{"mode":"??????????"}\n' > "$I/root/x"; t 2 "$O/R" "$I/root"                          # ? is no longer taken (mode: a)
mkdir -p "$I/isfile/.aos" && printf '{"mode":"-aaaaaaaaa"}\n' > "$I/isfile/x" && echo 'daaaaaaaaa' > "$I/isfile/.aos/mode"
mkdir -p "$O/RD/x"; t 1 "$O/RD" "$I/isfile"; t 0 "$O/R" "$I/isfile"
mkdir -p "$I/leaf" "$O/L" && : > "$I/leaf/x" && chmod 600 "$I/leaf/x" && : > "$O/L/x"   # leaf 600 (a umask 077 clone), object 644
t 0 "$O/L" "$I/leaf"; chmod 755 "$O/L/x"; t 0 "$O/L" "$I/leaf"           # the same on every machine; an object with more bits still fits
chmod 700 "$I/leaf/x"; t 0 "$O/L" "$I/leaf"; t 1 "$O/R" "$I/leaf"          # a leaf with x asks for x (R/x is 644)
printf '{"mode":"arw-------"}\n' > "$I/leaf/x"; chmod 600 "$I/leaf/x"; t 1 "$O/L" "$I/leaf"   # other bits: written in the first line
chmod 600 "$O/L/x"; t 0 "$O/L" "$I/leaf"
mkdir -p "$I/printer" "$O/P" && printf '#!/bin/sh\necho\necho "read it"\n' > "$I/printer/x" && chmod 755 "$I/printer/x" && : > "$O/P/x"   # a leaf that prints, first line empty
t 1 "$O/P" "$I/printer"; chmod 755 "$O/P/x"; t 0 "$O/P" "$I/printer"     # its own x still asks for x: print {"mode":"aaaaaaaaaa"} to not ask (seg. 69)
mkdir -p "$I/textx" "$O/T" && printf '{"mode":"arw-------"}\n' > "$I/textx/x" && chmod 755 "$I/textx/x" && : > "$O/T/x" && chmod 600 "$O/T/x"   # text with x, first line arw-------
t 0 "$O/T" "$I/textx"; t 1 --run=no "$O/T" "$I/textx"                    # object 600: yes 0, no 1 (no reads no first line, asks for x)
chmod 755 "$O/T/x"; t 1 "$O/T" "$I/textx"                                 # object 755: yes 1 -- yes and no can disagree (spec §9, seg. 59)

echo; echo "# 4. leaves: x first (no shell), then r; first line empty or one JSON object"
t 0 "$O/K/procs/alice" proc-a01                                             # state is a #!/bin/sh program; exec is text with x (ENOEXEC -> read)
for b in firstline-text firstline-array firstline-bom exit-1 not-utf8 slow; do t 2 "$O/R" bad/$b; done
mkdir -p "$I/crlf" && printf '{"mode":"aaaaaaaaaa"}\r\nread it\r\n' > "$I/crlf/x"; t 0 "$O/R" "$I/crlf"
mkdir -p "$I/noperm" && : > "$I/noperm/x" && chmod 000 "$I/noperm/x"; t 2 "$O/R" "$I/noperm"
mkdir -p "$I/wonly" && printf '{}\n' > "$I/wonly/x" && chmod 300 "$I/wonly/x"; t 2 "$O/R" "$I/wonly"
t 2 "$O/R" bad/mode-short
mkdir -p "$I/emptyline" "$I/braces" && printf '\nread it\n' > "$I/emptyline/x" && printf '{}\nread it\n' > "$I/braces/x"   # empty first line = {} (12-05 seg. 55)
t 0 "$O/R" "$I/emptyline"; t 0 "$O/RD" "$I/emptyline"                    # RD/x is a folder: a leaf without x asks for nothing (seg. 65; was 1)
same2() {  # same2 <object>: an empty first line and {} give the same exit and lines
  a=$("$F" "$1" "$I/emptyline" 2>&1; echo "-> $?"); b=$("$F" "$1" "$I/braces" 2>&1; echo "-> $?"); if [ "$a" = "$b" ]; then ok=$((ok+1)); echo "same  ${1#$W/} emptyline braces ($(echo "$b" | tail -1))"; else no=$((no+1)); echo "DIFF  ${1#$W/} emptyline braces"; fi; }
same2 "$O/R"; same2 "$O/RD"
mkdir -p "$I/ftrue" "$I/ffalse" && echo true > "$I/ftrue/x" && echo false > "$I/ffalse/x"; t 2 "$O/R" "$I/ftrue"; t 2 "$O/R" "$I/ffalse"   # no true / false first line (seg. 55)

echo; echo "# 5. .aos: escape, required, additionalProperties, override"
mkdir -p "$I/opt/.aos" && : > "$I/opt/a" && : > "$I/opt/b" && echo a > "$I/opt/.aos/required"
mkdir -p "$O/OA" && : > "$O/OA/a"; t 0 "$O/OA" "$I/opt"
mkdir -p "$O/OB" && : > "$O/OB/b"; t 1 "$O/OB" "$I/opt"
mkdir -p "$I/closed/.aos" && : > "$I/closed/a" && echo false > "$I/closed/.aos/additionalProperties"
mkdir -p "$O/OA/.aos"; t 0 "$O/OA" "$I/closed"
: > "$O/OA/extra"; t 1 "$O/OA" "$I/closed"
says "obj/OA/extra: not allowed (not in the interface)" "$O/OA" "$I/closed"        # names the member (seg. 60)
says "obj/Kjunk/procs/junk: is a file, want a folder" "$O/Kjunk" kernel-a02            # one line for one wrong member, not two
t 2 "$O/K" bad/loop-a
printf '{".aos": {"all_required": true}, "properties": {"procs": {"properties": {"alice": {}}}}}\n' > "$I/allreq.schema.json"   # all_required: a level with properties is a folder (seg. 54)
t 0 "$O/K" "$I/allreq.schema.json"; t 1 "$O/Kfile" "$I/allreq.schema.json"

echo; echo "# 6. links: followed; a broken one is not there; a target ending in .schema.json is that interface; \$ref file#/pointer and #/pointer"
mkdir -p "$I/mix/.aos" && echo kernel-a01 > "$I/mix/.aos/override" && echo 'daaaaaaaaa' > "$I/mix/.aos/mode" && ln -s "$ME/iface/procs-a01.schema.json" "$I/mix/procs"
t 0 "$O/K" "$I/mix"; t 1 "$O/Kjunk" "$I/mix"
mkdir -p "$I/dangling" && ln -s /nonexistent-$$ "$I/dangling/x"; t 2 "$O/R" "$I/dangling"   # a broken link in an interface: broken interface (seg. 60)
mkdir -p "$I/dangling2/sub" && ln -s nothing-$$ "$I/dangling2/sub/y"; t 2 "$O/R" "$I/dangling2"
mkdir -p "$I/iloop/a" && ln -s .. "$I/iloop/a/b"; t 2 "$O/R" "$I/iloop"
printf '{"$defs": {"runnable": {".aos": {"mode": "aaaxaaaaaa"}}}}\n' > "$I/lib.schema.json"   # $ref as in N-45: file#/pointer and #/pointer
printf '{"$defs": {"dir": {".aos": {"mode": "daaaaaaaaa"}}}, "required": ["exec", "procs"], "properties": {"exec": {"$ref": "lib.schema.json#/$defs/runnable"}, "procs": {"$ref": "#/$defs/dir"}}}\n' > "$I/ptr.schema.json"
t 0 "$O/K" "$I/ptr.schema.json"; t 1 "$O/Knox" "$I/ptr.schema.json"; t 1 "$O/Kfile" "$I/ptr.schema.json"

echo; echo "# 7. retired and not taken"
t 1 "$O/K" bad/old-aif                                                      # .aif is no longer special: a member named exec.aif
t 2 "$O/K" bad/old-kernel-a01.json                                          # a fourth-version <name>.json is just a file: its first line is not JSON
for b in type-object json-format ref-folder loop-a ref-with-siblings; do t $([ $b = ref-with-siblings ] && echo 0 || echo 2) "$O/K" $SPEC/bad/$b.schema.json; done
t 0 "$O/K" $SPEC/iface/kernel-a02.schema.json                               # iface-spec-1205's own example: its proc-a01 is ctl, state now, as here (seg. 60)

echo; echo "# 8. the checker's own interface (iface/fits-a01) and its options --run, --wait"
t 0 ./aos-fits fits-a01                                                           # aos-fits fits the checker interface
t 0 ../iface-modules-1205/fits fits-a01
t 1 README.md fits-a01                                                # not runnable
t 2 "$O/R" bad/slow; t 2 --wait=1 "$O/R" bad/slow                            # 5 s by default, 1 s when asked
mkdir -p "$O/RX" && : > "$O/RX/x" && chmod 755 "$O/RX/x"
t 0 --run=no "$O/RX" bad/slow; t 0 --run=no "$O/RX" bad/exit-1              # not run: the leaf only asks to be there, with its own x
t 1 --run=no "$O/R" bad/slow                                                # R/x has no x
t 1 --run=no --wait=1 "$O/K/procs/alice" proc-a01                          # state is a program that prints its .aos: not run, its own x is asked for
t 0 "$O/K700" kernel-a01; t 0 --run=no "$O/K700" kernel-a01                # exec: text with x, first line aaax; object 700: yes and no agree (seg. 65)
t 2 --run=maybe "$O/R" bad/slow; t 2 --wait=0 "$O/R" bad/slow; t 2 --wait=x "$O/R" bad/slow

echo; echo "$ok as wanted, $no not"; [ "$no" = 0 ]
