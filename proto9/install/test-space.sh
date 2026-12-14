#!/bin/bash
# test-space.sh: checks aos9-space on a scratch aos9 root (never ~/aos9) with a scratch /tmp and old scratch -- an empty root, then one with every kind of place (kernels, procs nested under a kernel proc, desks in run and in persist, cabinets, templates and their old copies, tasks, accounts, scratch, aos9- folders in the fake /tmp, homes), its totals against du and find, who owns what, links not followed, hard links once, an unreadable folder, --json, --top, --long, and --append writing one line and nothing else.
# usage: proto9/install/test-space.sh > out.txt 2>&1     scratch: ${INSTALL_TEST_SCRATCH:-~/.aos/scratch/install}/sp-<time>-XXXX/ (left in place)
# Runs aos9-space from the folder it is in; no kernel, no model, no network. Prints PASS/FAIL per item and
# "TOTAL: N PASS, M FAIL"; exit 0 when nothing failed.
case $0 in */*) H0=$0;; *) H0=./$0;; esac      # this script as a path ("bash test-space.sh" gives none)
[ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }
. "${H0%/*}/../experiments/agent-1207/tests/nocli.sh" && nocli_path install/test-space.sh || exit 2   # no real claude, codex or pi on PATH
[ -n "${INSTALL_TEST_CAPPED:-}" ] || INSTALL_TEST_CAPPED=1 exec timeout -k 10 120 "$H0" "$@"
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
for v in $(env | grep -o '^AOS9_[A-Za-z0-9_]*'); do unset "$v"; done
export LC_ALL=C
umask 022
HERE=$(cd "$(dirname "$(realpath "$0")")" && pwd)
SCR=${INSTALL_TEST_SCRATCH:-$HOME/.aos/scratch/install}; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/sp-$(date +%H%M%S)-XXXX") || exit 2
A=$W/a; RUN=$A/run; T=$W/tmp; O=$W/old      # the scratch aos9 root, its run folder, the fake /tmp, the fake old scratch
case "$(realpath -m "$A")" in "$(realpath -m "$HOME/aos9")"|"$(realpath -m "$HOME/aos9")"/*) echo "refused: the scratch root is ~/aos9"; exit 2;; esac
echo "scratch: $W"
SP=$HERE/aos9-space
PASS=0; FAIL=0
ok() { PASS=$((PASS+1)); echo "PASS $1"; }
no() { FAIL=$((FAIL+1)); echo "FAIL $1${2:+ -- $2}"; }
cleanup() { [ -d "$A/scratch/misc/locked" ] && chmod 755 "$A/scratch/misc/locked"; }
trap cleanup EXIT
snap() { find "$W" -mindepth 1 -printf '%P %y %m %s %T@ %l\n' 2>/dev/null | grep -v -e '^page.txt ' -e '^j.json ' -e '^j2.json ' -e '^trend.jsonl ' | sort; }     # what the test writes itself left out
sp() { "$SP" --root "$A" --tmp "$T" --old-scratch "$O" "$@"; }
# sect TITLE: the lines of one section of the page on stdin (its title line not included)
sect() { awk -v t="$1" 'index($0, "== " t) == 1 { on = 1; next } /^== / { on = 0 } on'; }
# jq-like: py EXPR on the JSON in $W/j.json (d = the object); prints the result
py() { python3 -c 'import json, sys
d = json.load(open(sys.argv[1]))
E = lambda s: d["sections"][s]["entries"]
L = lambda s, l: [e for e in E(s) if e["label"] == l]
R = lambda k, w: [r for r in d[k] if (r["kernel"], r["dept"], r["name"]) == w]
print(eval(sys.argv[2]))' "$W/j.json" "$1"; }
# du1 DIR...: disk used in bytes, as du counts it (hard links once, one file system)
du1() { du -scx -B1 "$@" | tail -1 | cut -f1; }
# app DIR...: the apparent size of the files (not the folders), each inode once; files: their number
app() { find "$@" -xdev ! -type d -printf '%D:%i %s\n' | sort -u | awk '{ s += $2 } END { print s + 0 }'; }
files() { find "$@" -xdev ! -type d | wc -l; }
mk() { mkdir -p "$(dirname "$1")" && head -c "$2" /dev/zero > "$1"; }

echo "# 0. the parts"
OUT=$("$SP" -h); [ $? = 0 ] && [ "$(printf '%s\n' "$OUT" | tail -1 | cut -c1-5)" = "exit:" ] && ! printf '%s\n' "$OUT" | grep -q '^import ' \
  && ok "0.1 -h -> 0, the header only (ends with the exit line)" || no "0.1 -h" "$OUT"
mkdir -p "$W/e"
r=; for args in "--bogus" "--root" "--root rel/x" "--root $W/nope" "-x" "--top 0" "--top x" "--root $W/e --append $W/nope/f.jsonl" "--root $W/e --append $W"; do
  OUT=$("$SP" $args 2>&1); r="$r $?"; printf '%s\n' "$OUT" | grep -q '^error: aos9-space: ' || r="$r(no error line)"; done
[ "$r" = " 2 2 2 2 2 2 2 2 2" ] && ok "0.2 bad use -> 2 with one error line: unknown flag, --root with no folder, relative, missing, -x, --top 0, --top x, --append into a missing folder, --append a folder" || no "0.2 bad use" "$r"

echo; echo "# 1. an empty root"
mkdir -p "$T" "$O"
B0=$(snap)
OUT=$("$SP" --root "$W/e" --tmp "$T" --old-scratch none 2>&1); rc=$?
[ $rc = 0 ] && [ "$(printf '%s\n' "$OUT" | grep '^== ' | cut -c4- | cut -d' ' -f1-2 | tr '\n' '|')" = "run (disk):|conf (disk:|persist (disk):|scratch (disk):|/tmp (on|other on|by department|by employee|" ] \
  && ok "1.1 exit 0; the sections in order: run, conf, persist, scratch, /tmp, other on disk, by department, by employee (no unreadable)" || no "1.1 sections" "rc=$rc: $OUT"
[ "$(printf '%s\n' "$OUT" | sect run)" = "  (none: no $W/e/run yet)" ] && [ "$(printf '%s\n' "$OUT" | sect persist)" = "  (none: no $W/e/persist yet)" ] \
  && [ "$(printf '%s\n' "$OUT" | sect conf)" = "  (none: no $W/e/conf yet)" ] \
  && [ "$(printf '%s\n' "$OUT" | sect scratch)" = "  (none: no $W/e/scratch yet)" ] && [ "$(printf '%s\n' "$OUT" | sect /tmp)" = "  (none)" ] \
  && [ "$(printf '%s\n' "$OUT" | sect 'by employee' | tail -1 | awk '{ print $1, $2, $3, $4 }')" = "0 0 0 (other)" ] \
  && ok "1.2 run, conf, persist, scratch: (none: no <path> yet); /tmp (none); by employee: only (other), all 0" || no "1.2 none" "$OUT"
[ "$(snap)" = "$B0" ] && ok "1.3 nothing written (no option: no file)" || no "1.3 nothing written"

echo; echo "# 2. a root with every kind of place"
# run: kernels main (with a kernel proc repo-aos and procs under it), alt, user; desks in run/main/desks
mkdir -p "$RUN/main/kernel/procs/eca-claude/agent" "$RUN/main/kernel/procs/repo-aos/kernel/procs/main/agent" \
  "$RUN/main/kernel/procs/repo-aos/kernel/procs/dev-lead/agent" "$RUN/main/kernel/procs/repo-aos/kernel/procs/x-odd" \
  "$RUN/alt/kernel/procs/eca-claude" "$RUN/user/kernel/procs/main" "$RUN/stray"
mk "$RUN/main/log" 3000; mk "$RUN/main/state" 10; mk "$RUN/main/kernel/registry.json" 200
mk "$RUN/main/kernel/procs/eca-claude/agent/save.json" 5000
mk "$RUN/main/kernel/procs/repo-aos/state" 20; mk "$RUN/main/kernel/procs/repo-aos/kernel/registry.json" 300
mk "$RUN/main/kernel/procs/repo-aos/kernel/procs/main/agent/save.json" 7000
mk "$RUN/main/kernel/procs/repo-aos/kernel/procs/dev-lead/agent/save.json" 9000
mk "$RUN/main/kernel/procs/repo-aos/kernel/procs/x-odd/state" 11000
mk "$RUN/alt/kernel/procs/eca-claude/save.json" 1500; mk "$RUN/user/kernel/procs/main/mail" 700; mk "$RUN/stray/x" 900
mk "$RUN/main/desks/qa/ann/notes.md" 1200; mk "$RUN/main/desks/qa/ann/cabinet/a.txt" 6000; mk "$RUN/main/desks/qa/shared/s.txt" 4000
# the layout before 12-13 (still read, until aos9-switch migrate moves it): <k>.env, <k>.pid, templates and switch files in run
mk "$RUN/main.env" 30; mk "$RUN/main.pid" 6; mk "$RUN/switch-1212.sh" 800; mk "$RUN/switch-1212.log" 400
mk "$RUN/src/dev-lead/.exec" 2000; mk "$RUN/src/dev-lead.from" 100; mk "$RUN/src/dev-lead.hire" 150
mk "$RUN/src/dev-lead.old-20261212-1/.exec" 1900; mk "$RUN/src/repo-aos/.aosm" 50; mk "$RUN/src-alt/main/.exec" 2100
mkdir -p "$RUN/alt/kernel/procs" "$RUN/user/kernel/procs"
# the layout of 12-13 evening: templates and <k>.env in ROOT/conf; a ROOT/var (pid files, switch logs) of a root not moved yet is "other"
mk "$A/conf/main/qa-ann/.exec" 1000; mk "$A/conf/main/qa-ann.from" 20; mk "$A/conf/main/qa-ann.hire" 30; mk "$A/conf/main/qa-ann.old-last/.exec" 900
mk "$A/conf/alt/main/.exec" 800; mk "$A/conf/alt.env" 25; mk "$A/conf/README" 15; mk "$A/var/main.pid" 6; mk "$A/var/log/switch-20261213-080000.log" 300
# links (never followed) and hard links (once)
mk "$W/outside/big" 1048576; mkdir -p "$W/outside/d" && mk "$W/outside/d/big2" 524288
ln -s "$W/outside/big" "$RUN/main/desks/qa/ann/cabinet/link-to-big"; ln -s "$W/outside/d" "$RUN/main/desks/qa/ann/link-to-dir"
# persist: company, accounts, desks in the old place, a cabinet
mk "$A/persist/company/layout.md" 2500; mk "$A/persist/company/handbook/README.md" 3500; mk "$A/persist/company/handbook/hats/qa.md" 1000
mk "$A/persist/company/tasks/001-cut/plan.md" 1800; mk "$A/persist/company/tasks/002-cache/plan.md" 2200
mk "$A/persist/main/repo-aos/ledger.json" 600; mk "$A/persist/main/repo-aos/main/notes.md" 1700
mk "$A/persist/main/dev/lead/notes.md" 1100; mk "$A/persist/main/dev/lead/cabinet/f" 30000; ln "$A/persist/main/dev/lead/cabinet/f" "$A/persist/main/dev/lead/cabinet/f2"
mk "$A/persist/main/dev/shared/x" 500; mk "$A/persist/alt/repo-aos/main/notes.md" 1300; mk "$A/persist/status-seen" 90
echo "{\"root\": \"$RUN/main/kernel/procs/repo-aos/kernel/procs/x-odd\", \"kind\": \"eca\", \"dept\": \"qa\", \"name\": \"ann\", \"kernel\": \"main\", \"state\": \"hired\"}" > "$A/persist/main/slots.jsonl"
# scratch
mk "$A/scratch/001/f" 8000; mk "$A/scratch/main/qa-ann/f" 12000; mk "$A/scratch/main/odd/f" 100; mk "$A/scratch/misc/f" 300; mk "$A/scratch/loose" 50
LONGN=a-very-long-folder-name-that-goes-on-and-on-well-past-the-cut-of-sixty-four-columns-x
mk "$A/scratch/$LONGN/f" 10
mkdir -p "$A/scratch/misc/locked" && mk "$A/scratch/misc/locked/hidden" 4000 && chmod 000 "$A/scratch/misc/locked"
# the fake /tmp: aos9- folders only
mk "$T/aos9-main-qa-ann/f" 20000; mk "$T/aos9-007/f" 7000; mk "$T/aos9-switch/switch-1.log" 1000; mk "$T/aos9-main-dev-lead/f" 3000; mk "$T/notaos9/f" 99999; mk "$T/aos9-file" 5555
# homes, a file at the root, the old scratch
mk "$A/home-20261201/bin/x" 1234; mk "$A/home-20261212/bin/x" 4321; mk "$A/home-backup/bin/x" 111; ln -s home-20261212 "$A/home"; mk "$A/note.txt" 77; mk "$O/thing/f" 6666
B1=$(snap)
OUT=$(sp 2>&1); rc=$?; printf '%s\n' "$OUT" > "$W/page.txt"
sp -j > "$W/j.json" 2>&1; rcj=$?
[ $rc = 0 ] && [ $rcj = 0 ] && ok "2.1 text and --json -> 0 with an unreadable folder in it" || no "2.1 exit" "rc=$rc rcj=$rcj: $OUT"
[ "$(snap)" = "$B1" ] && ok "2.2 nothing written by either (no --append)" || no "2.2 nothing written"
if [ "$(id -u)" != 0 ]; then
  printf '%s\n' "$OUT" | sect unreadable | grep -q "unreadable: .*misc/locked (Permission denied)" && [ "$(py 'd["unreadable"][0]["path"]')" = "$A/scratch/misc/locked" ] \
    && ok "2.3 the folder it cannot read: a line 'unreadable: <path> (Permission denied)', in JSON too; the rest goes on" || no "2.3 unreadable" "$(printf '%s\n' "$OUT" | sect unreadable)"
else ok "2.3 (skipped: root reads everything)"; fi
chmod 755 "$A/scratch/misc/locked"
OUT=$(sp 2>&1); printf '%s\n' "$OUT" > "$W/page.txt"; sp -j > "$W/j.json"
# the totals: each section is the whole of its folder, as du and find count it
r=
for s in run conf persist scratch; do
  dir=$A/$s
  [ "$(py "d['sections']['$s']['total']['disk']")" = "$(du1 "$dir")" ] || r="$r $s:disk"
  [ "$(py "d['sections']['$s']['total']['apparent']")" = "$(app "$dir")" ] || r="$r $s:apparent"
  [ "$(py "d['sections']['$s']['total']['files']")" = "$(files "$dir")" ] || r="$r $s:files"
  [ "$(py "sum(e['disk'] for e in E('$s')) == d['sections']['$s']['total']['disk']")" = True ] || r="$r $s:sum"
done
[ -z "$r" ] && ok "2.4 run, conf, persist, scratch: total disk = du -sx -B1, apparent = the file sizes (inodes once), files = find ! -type d; the lines add up to it" || no "2.4 totals" "$r"
[ "$(py "d['totals']['disk'] == sum(d['sections'][s]['total']['disk'] for s in ('run', 'conf', 'persist', 'scratch')) and d['totals']['mem'] == d['sections']['tmp']['total']['disk']")" = True ] \
  && ok "2.5 totals: disk = run + conf + persist + scratch, mem = /tmp" || no "2.5 totals" "$(py 'd["totals"]')"
# run: who and what
want="kernel main - $RUN/main
kernel alt - $RUN/alt
kernel user - $RUN/user
proc main/eca-claude - $RUN/main/kernel/procs/eca-claude
proc+k main/repo-aos - $RUN/main/kernel/procs/repo-aos
proc main/repo-aos/main main/repo-aos/main $RUN/main/kernel/procs/repo-aos/kernel/procs/main
proc main/repo-aos/dev-lead main/dev/lead $RUN/main/kernel/procs/repo-aos/kernel/procs/dev-lead
proc main/repo-aos/x-odd main/qa/ann $RUN/main/kernel/procs/repo-aos/kernel/procs/x-odd
proc alt/eca-claude - $RUN/alt/kernel/procs/eca-claude
proc user/main - $RUN/user/kernel/procs/main
desk main/qa/ann main/qa/ann $RUN/main/desks/qa/ann
shared main/qa/shared main/qa $RUN/main/desks/qa/shared
template src/dev-lead main/dev/lead $RUN/src/dev-lead
template src/dev-lead.old-20261212-1 main/dev/lead $RUN/src/dev-lead.old-20261212-1
template src/repo-aos - $RUN/src/repo-aos
template src-alt/main - $RUN/src-alt/main
folder stray - $RUN/stray
rest (rest) - $RUN"
ow='"/".join(x for x in (e["owner"]["kernel"], e["owner"]["dept"], e["owner"]["name"]) if x) if e["owner"] else "-"'
got=$(py "'\n'.join(sorted(f'{e[\"kind\"]} {e[\"label\"]} {$ow} {e[\"path\"]}' for e in E('run')))")
[ "$got" = "$(printf '%s\n' "$want" | sort)" ] && ok "2.6 run: each kernel, each proc (nested under the kernel proc), the desk and cabinet in run/main/desks, templates (old copy marked, owned by the desk), a stray folder, (rest); owners from slots (x-odd), <dept>-<name>, the kernel proc's name" \
  || no "2.6 run lines" "$(diff <(printf '%s\n' "$got") <(printf '%s\n' "$want" | sort))"
[ "$(py "[e['old'] for e in E('run') if e['label'].startswith('src/dev-lead')]")" = "[False, True]" ] || [ "$(py "[e['old'] for e in E('run') if e['label'].startswith('src/dev-lead')]")" = "[True, False]" ] \
  && sp --long | sect run | grep -q 'src/dev-lead.old-20261212-1 (old)$' && ok "2.7 the old template copy: old true, '(old)' on its line" || no "2.7 old" "$(printf '%s\n' "$OUT" | sect run)"
r=
[ "$(py "L('run', 'main/repo-aos')[0]['disk']")" = "$(( $(du1 "$RUN/main/kernel/procs/repo-aos") - $(du1 "$RUN/main/kernel/procs/repo-aos/kernel/procs/main" "$RUN/main/kernel/procs/repo-aos/kernel/procs/dev-lead" "$RUN/main/kernel/procs/repo-aos/kernel/procs/x-odd") ))" ] || r="$r proc+k"
[ "$(py "L('run', 'main')[0]['apparent']")" = "$((3000 + 10 + 200 + 30 + 6))" ] || r="$r kernel"
[ "$(py "L('run', 'src/dev-lead')[0]['apparent']")" = 2250 ] || r="$r template"
[ "$(py "L('run', 'main/qa/ann')[0]['apparent']")" = "$((1200 + 6000 + ${#W} + 12 + ${#W} + 10))" ] && [ "$(py "L('run', 'main/qa/ann')[0]['files']")" = 4 ] || r="$r desk-links"
[ "$(py "L('run', '(rest)')[0]['apparent']")" = 1200 ] || r="$r rest"
[ -z "$r" ] && ok "2.8 sizes: a kernel proc leaves out the procs under it, a kernel takes its .env and .pid, a template its .from and .hire, links count as links (not the 1.5 MB they lead to), (rest) the switch files" || no "2.8 sizes" "$r"
# conf (12-13 evening)
want="template main/qa-ann main/qa/ann $A/conf/main/qa-ann
template main/qa-ann.old-last main/qa/ann $A/conf/main/qa-ann.old-last
template alt/main - $A/conf/alt/main
env alt.env - $A/conf/alt.env
rest (rest) - $A/conf"
got=$(py "'\n'.join(sorted(f'{e[\"kind\"]} {e[\"label\"]} {$ow} {e[\"path\"]}' for e in E('conf')))")
[ "$got" = "$(printf '%s\n' "$want" | sort)" ] && [ "$(py "L('conf', 'main/qa-ann')[0]['apparent']")" = 1050 ] && [ "$(py "L('conf', '(rest)')[0]['apparent']")" = 15 ] \
  && [ "$(py "L('conf', 'main/qa-ann.old-last')[0]['old']")" = True ] \
  && ok "2.8b conf: each template ROOT/conf/<k>/<t> (with .from and .hire; its .old-last on a line of its own, old; owned by the desk <dept>-<name>), each <k>.env, (rest) the other files" \
  || no "2.8b conf" "$(diff <(printf '%s\n' "$got") <(printf '%s\n' "$want" | sort))"
# persist
want="handbook company/handbook -
task company/tasks/001-cut -
task company/tasks/002-cache -
company company (files) -
accounts main (accounts) -
accounts alt (accounts) -
desk main/repo-aos/main main/repo-aos/main
desk main/dev/lead main/dev/lead
shared main/dev/shared main/dev
desk alt/repo-aos/main alt/repo-aos/main
rest (rest) -"
got=$(py "'\n'.join(sorted(f'{e[\"kind\"]} {e[\"label\"]} {$ow}' for e in E('persist')))")
[ "$got" = "$(printf '%s\n' "$want" | sort)" ] && ok "2.9 persist: handbook, each task, company (files), each kernel's accounts, the desks in the old place, a cabinet, (rest)" || no "2.9 persist" "$(diff <(printf '%s\n' "$got") <(printf '%s\n' "$want" | sort))"
[ "$(py "L('persist', 'main/dev/lead')[0]['apparent']")" = 31100 ] && [ "$(py "L('persist', 'main/dev/lead')[0]['files']")" = 3 ] \
  && [ "$(py "L('persist', 'main (accounts)')[0]['apparent']")" = "$((600 + $(wc -c < "$A/persist/main/slots.jsonl")))" ] \
  && ok "2.10 a hard-linked file once (apparent 31100, still 3 files); accounts = slots.jsonl + repo-aos/ledger.json" || no "2.10 hard link, accounts" "$(py "L('persist', 'main/dev/lead')"; py "L('persist', 'main (accounts)')")"
# scratch
want="task 001 -
employee main/qa-ann main/qa/ann
folder main/odd -
folder main (files) -
folder misc -
folder $LONGN -
rest (rest) -"
got=$(py "'\n'.join(sorted(f'{e[\"kind\"]} {e[\"label\"]} {$ow}' for e in E('scratch')))")
[ "$got" = "$(printf '%s\n' "$want" | sort)" ] && ok "2.11 scratch: each first-level folder, scratch/<kernel>/<dept>-<name> its employee's (odd: no - in it, no one's)" || no "2.11 scratch" "$(diff <(printf '%s\n' "$got") <(printf '%s\n' "$want" | sort))"
# /tmp
want="employee main-qa-ann main/qa/ann
employee main-dev-lead main/dev/lead
switch switch -
task 007 -"
got=$(py "'\n'.join(sorted(f'{e[\"kind\"]} {e[\"label\"]} {$ow}' for e in E('tmp')))")
[ "$got" = "$(printf '%s\n' "$want" | sort)" ] && [ "$(py "d['sections']['tmp']['total']['apparent']")" = 31000 ] \
  && ok "2.12 /tmp: only aos9-* folders (not notaos9/, not the file aos9-file): aos9-<k>-<dept>-<name> an employee's, aos9-switch no one's, aos9-<task> a task" || no "2.12 tmp" "$got"
fs=$(stat -f -c %T "$T")
if [ "$fs" = tmpfs ]; then w1=False; w2='== /tmp (memory: tmpfs'; else w1=True; w2='== /tmp (on disk, not memory: '; fi
[ "$(py 'd["tmp_on_disk"]')" = "$w1" ] && grep -qF "$w2" "$W/page.txt" && ok "2.13 the fake /tmp is $fs: tmp_on_disk $w1, and the title says so" || no "2.13 tmp fs" "$(grep '^== /tmp' "$W/page.txt")"
# other on disk
want="home home-20261201 False
home home-20261212 True
home home-backup False
folder var False
file note.txt False
old scratch (old scratch) False"
got=$(py "'\n'.join(sorted(f'{e[\"kind\"]} {e[\"label\"]} {e[\"current\"]}' for e in E('other')))")
[ "$got" = "$(printf '%s\n' "$want" | sort)" ] && printf '%s\n' "$OUT" | sect other | grep -q 'home-20261212 (current)$' \
  && ok "2.14 other on disk: each home-* (the one home leads to marked current), var, a file at the root, the old scratch; not run, conf, persist, scratch or the home link" || no "2.14 other" "$got"
# rollups
r=
[ "$(py "R('by_employee', ('main', 'qa', 'ann'))[0]['disk']")" = "$(du1 "$RUN/main/desks/qa/ann" "$RUN/main/kernel/procs/repo-aos/kernel/procs/x-odd" "$A/scratch/main/qa-ann" "$A/conf/main/qa-ann" "$A/conf/main/qa-ann.from" "$A/conf/main/qa-ann.hire" "$A/conf/main/qa-ann.old-last")" ] || r="$r ann-disk"
[ "$(py "R('by_employee', ('main', 'qa', 'ann'))[0]['mem']")" = "$(du1 "$T/aos9-main-qa-ann")" ] || r="$r ann-mem"
[ "$(py "R('by_employee', ('main', 'dev', 'lead'))[0]['disk']")" = "$(du1 "$RUN/main/kernel/procs/repo-aos/kernel/procs/dev-lead" "$RUN/src/dev-lead" "$RUN/src/dev-lead.from" "$RUN/src/dev-lead.hire" "$RUN/src/dev-lead.old-20261212-1" "$A/persist/main/dev/lead")" ] || r="$r lead-disk"
[ "$(py "R('by_department', ('main', 'qa', None))[0]['disk'] - R('by_employee', ('main', 'qa', 'ann'))[0]['disk']")" = "$(du1 "$RUN/main/desks/qa/shared")" ] || r="$r dept-qa"
[ "$(py "d['by_employee'][-1]['kernel'] is None and d['by_department'][-1]['kernel'] is None")" = True ] || r="$r other-last"
[ "$(py "sum(x['disk'] for x in d['by_employee']) == d['totals']['disk'] and sum(x['mem'] for x in d['by_department']) == d['totals']['mem']")" = True ] || r="$r sums"
[ "$(py "sorted('/'.join(x for x in (r['kernel'], r['dept'], r['name']) if x) for r in d['by_employee'][:-1])")" = "['alt/repo-aos/main', 'main/dev/lead', 'main/qa/ann', 'main/repo-aos/main']" ] || r="$r who"
[ -z "$r" ] && ok "2.15 by employee: disk = its desk, procs, templates (in run and in conf) and scratch (as du), mem = its /tmp folder; by department adds the cabinet; (other) last; the rows add up to the totals" || no "2.15 rollups" "$r"
printf '%s\n' "$OUT" | sect 'by employee' | tail -1 | grep -q ' (other)$' && printf '%s\n' "$OUT" | sect 'by department' | grep -q ' main/qa$' \
  && ok "2.16 the page: by department has main/qa, by employee ends with (other)" || no "2.16 page rollups" "$OUT"
# JSON fields
[ "$(py "sorted(d)")" = "['at', 'by_department', 'by_employee', 'old_scratch', 'root', 'run', 'sections', 'tmp', 'tmp_fs', 'tmp_on_disk', 'totals', 'unreadable', 'version']" ] \
  && [ "$(py "sorted(d['totals'])")" = "['conf', 'disk', 'mem', 'other', 'persist', 'run', 'scratch', 'tmp']" ] \
  && [ "$(py "sorted(d['sections'])")" = "['conf', 'other', 'persist', 'run', 'scratch', 'tmp']" ] \
  && [ "$(py "sorted(d['sections']['run'])")" = "['entries', 'missing', 'path', 'total']" ] \
  && [ "$(py "sorted(set(tuple(sorted(e)) for s in d['sections'] for e in E(s)))")" = "[('apparent', 'current', 'disk', 'files', 'kind', 'label', 'old', 'owner', 'path', 'skipped')]" ] \
  && [ "$(py "sorted(d['by_employee'][0])")" = "['dept', 'disk', 'disk_apparent', 'disk_files', 'kernel', 'mem', 'mem_apparent', 'mem_files', 'name']" ] \
  && [ "$(py "d['version']")" = 1 ] && ok "2.17 --json: the fields (top, totals, sections, entries, rollup rows), version 1" || no "2.17 json fields" "$(py 'sorted(d)')"

echo; echo "# 3. --top, --long, env"
OUT=$(sp --top 2)
n=$(printf '%s\n' "$OUT" | sect run | grep -vc -e '^  *used ' -e '^  \.\.\. ')
printf '%s\n' "$OUT" | sect run | grep -q '^  \.\.\. 16 more line(s): aos9-space --long (or --top N)$' && [ "$n" = 2 ] \
  && [ "$(printf '%s\n' "$OUT" | sect 'by employee' | grep -vc -e '^  *disk ' -e '^  \.\.\. ')" = 3 ] \
  && ok "3.1 --top 2: two lines a section and '... N more line(s)'; by employee two and (other)" || no "3.1 --top" "$OUT"
OUT=$(sp); OUTL=$(sp --long)
! printf '%s\n' "$OUTL" | grep -q '^  \.\.\. ' && printf '%s\n' "$OUTL" | grep -qF "$LONGN" && ! printf '%s\n' "$OUT" | grep -qF "$LONGN" \
  && printf '%s\n' "$OUT" | sect run | grep -q '^  \.\.\. 8 more line(s)' && [ "$(printf '%s\n' "$OUTL" | sect run | wc -l)" = 19 ] \
  && ok "3.2 default: 10 lines a section, long paths cut; --long: every line, nothing cut" || no "3.2 --long" "$OUTL"
OUT=$(AOS9_ROOT=$A AOS9_SPACE_TMP=$T AOS9_SPACE_OLD_SCRATCH=$O "$SP" -j | python3 -c 'import json, sys; d = json.load(sys.stdin); print(d["root"], d["tmp"], d["old_scratch"], d["totals"]["mem"] > 0)')
[ "$OUT" = "$A $T $O True" ] && ok "3.3 AOS9_ROOT, AOS9_SPACE_TMP, AOS9_SPACE_OLD_SCRATCH stand for --root, --tmp, --old-scratch" || no "3.3 env" "$OUT"
mv "$RUN" "$W/run2"
OUT=$("$SP" --root "$A" --run "$W/run2" --tmp "$T" --old-scratch none -j | python3 -c 'import json, sys; d = json.load(sys.stdin); print(d["sections"]["run"]["path"], len(d["sections"]["run"]["entries"]) > 10, d["sections"]["other"]["total"]["files"])')
mv "$W/run2" "$RUN"
[ "$OUT" = "$W/run2 True 6" ] && ok "3.4 --run elsewhere: that folder is the run section; --old-scratch none leaves it out" || no "3.4 --run" "$OUT"

echo; echo "# 4. --append"
B2=$(snap)
sp --append "$W/trend.jsonl" > /dev/null; rc1=$?
sp -j --append "$W/trend.jsonl" > "$W/j2.json"; rc2=$?
A2=$(snap)
[ $rc1 = 0 ] && [ $rc2 = 0 ] && [ "$(wc -l < "$W/trend.jsonl")" = 2 ] && [ "$A2" = "$B2" ] \
  && ok "4.1 --append FILE: one line a run (two runs, two lines), nothing else written" || no "4.1 append" "rc=$rc1/$rc2 lines=$(wc -l < "$W/trend.jsonl")"
OUT=$(python3 -c 'import json, sys
ls = [json.loads(l) for l in open(sys.argv[1])]
x = ls[-1]
print(sorted(x), sorted(x["totals"]), x["by_employee"]["main/qa/ann"]["mem"] > 0, "(other)" in x["by_department"], x["root"] == sys.argv[2], x["at"][:2])' "$W/trend.jsonl" "$A")
[ "$OUT" = "['at', 'by_department', 'by_employee', 'root', 'totals'] ['conf', 'disk', 'mem', 'other', 'persist', 'run', 'scratch', 'tmp'] True True True 20" ] \
  && ok "4.2 the line: at, root, totals, by_department and by_employee as {\"<kernel>/<dept>[/<name>]\": {disk, mem}} with (other)" || no "4.2 line" "$OUT"
chmod 555 "$W" 2>/dev/null
OUT=$(sp --append "$W/no.jsonl" 2>&1 >/dev/null); rc=$?
chmod 755 "$W"
if [ "$(id -u)" != 0 ]; then
  [ $rc = 1 ] && printf '%s\n' "$OUT" | grep -q '^aos9-space: warning: --append ' && [ ! -e "$W/no.jsonl" ] && ok "4.3 --append into a folder it cannot write: page printed, a warning, exit 1" || no "4.3 append fails" "rc=$rc: $OUT"
else ok "4.3 (skipped: root writes everywhere)"; fi

echo
echo "TOTAL: $PASS PASS, $FAIL FAIL"
[ "$FAIL" = 0 ]
