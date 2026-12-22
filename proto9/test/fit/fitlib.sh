#!/usr/bin/env bash
# fitlib.sh: the part shared by the harnesses fit and fit-test: boot one root, run the tree-*.sh builders, read the kinds-*.tsv tables, list the specs and the cells.
# Source it after lib.sh, then call `fit_setup NAME HOME WORK [--real]` (fit-test then `fit_tree_test`).
# Builders get R W H SPEC and use `obj NAME PATH`, `need NAME CMD...`, `waitfor SECS CMD...`, `rec_pid PID`.
FITDIR=$(dirname "$(realpath "${BASH_SOURCE[0]}")")
SPEC=$(realpath "$FITDIR/../../spec")
declare -A OBJ WANT SPECS
OBJS=(); PIDS=()
now() { date +%s.%N; }
secs() { awk -v a="$1" -v b="$2" 'BEGIN { printf "%.1f", b - a }'; }
ok()  { pass=$((pass+1)); echo "PASS $1"; }
bad() { fail=$((fail+1)); echo "FAIL $1"; }
rec_pid() { PIDS+=("$@"); }
obj() {   # obj NAME PATH: register a live object (names are unique)
  if [ -n "${OBJ[$1]+x}" ]; then bad "tree $1: registered twice"; return 1; fi
  OBJ[$1]=$2; OBJS+=("$1")
}
waitfor() {   # waitfor SECS CMD...: poll CMD every 0.1 s until it exits 0 (at most SECS s)
  local n=$(( $1 * 10 )) i; shift
  for i in $(seq "$n"); do "$@" >/dev/null 2>&1 && return 0; sleep 0.1; done
  return 1
}
need() {   # need NAME CMD...: CMD must exit 0; PASS/FAIL tree NAME: <words>
  local n=$1 w; shift; w=$(printf '%s ' "$@" | sed "s|$W|<work>|g; s| \$||")
  if out=$("$@" 2>&1 </dev/null); then ok "tree $n: $w"; else bad "tree $n: $w"; printf '%s\n' "$out" | tail -3 | sed 's/^/  | /'; return 1; fi
}
fit_stop() {
  local p; for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null; done
  aos-shutdown "$R" >/dev/null 2>&1
}
fit_setup() {   # fit_setup NAME HOME WORK [--real]: boot, build; sets R T0 TB; exits when the boot fails
  init "$@"; REAL=${4:-}
  rm -rf "$W"; mkdir -p "$W"; R=$W/r; T0=$(now)
  trap fit_stop EXIT
  if ! out=$(aos-boot "$R" 2>&1); then echo "FAIL boot"; echo "$out" | sed 's/^/  | /'; echo "$NAME: 0 pass, 1 fail"; exit 1; fi
  R=$(realpath "$R")
  local f; for f in "$FITDIR/tree-core.sh" $(ls "$FITDIR"/tree-*.sh | grep -v '/tree-core.sh$'); do
    case $f in */tree-test-*) continue;; */tree-real-*) [ "$REAL" = --real ] || continue;; esac
    . "$f"
  done
  TB=$(now)
}
fit_tree_test() {   # fit_tree_test: only fit-test: source tree-test-*.sh (sorted, after every other builder; none is fine); resets TB
  local f; for f in "$FITDIR"/tree-test-*.sh; do [ -e "$f" ] && . "$f"; done
  TB=$(now)
}
fit_specs() {   # print the sorted, unique spec paths relative to SPEC, one per line
  python3 -I -c '
import os
import stat
import sys

PLACES = ("decl", ".decl")


def check_file(path, is_json):
    try:
        mode = os.stat(path).st_mode
    except OSError:
        return False
    return stat.S_ISREG(mode) and (is_json or mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH))


def has_check(place):
    if check_file(place, False):
        return True
    # os.walk follows the place itself, but skips linked subfolders.
    for folder, dirs, files in os.walk(place):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        if any(check_file(os.path.join(folder, f), f.endswith(".json")) for f in files if not f.startswith(".")):
            return True
    return False


root = sys.argv[1]
specs = set()
for folder, dirs, _ in os.walk(root):
    dirs[:] = [d for d in dirs if d not in PLACES]
    if any(check_file(os.path.join(folder, p + ".json"), True) or has_check(os.path.join(folder, p)) for p in PLACES):
        specs.add(os.path.relpath(folder, root))
for spec in sorted(specs, key=os.fsencode):
    print(spec)
' "$SPEC"
}
fit_tables() {   # read every kinds-*.tsv into WANT[spec|obj], list the specs into SPECS; the table's own faults are FAILs
  local d f n l s o
  while IFS= read -r d; do SPECS[$d]=1; done < <(fit_specs)
  for f in "$FITDIR"/kinds-*.tsv; do
    n=0
    while IFS=$'\t' read -r s o; do
      n=$((n+1)); case $s in ''|'#'*) continue;; esac
      if [ -z "${SPECS[$s]+x}" ]; then bad "table $(basename "$f"):$n: spec $s has no decl files"
      elif [ -z "${OBJ[$o]+x}" ]; then bad "table $(basename "$f"):$n: unknown object $o"
      else WANT["$s|$o"]=1; fi
    done < "$f"
  done
  for s in $(printf '%s\n' "${!SPECS[@]}" | sort); do
    l=0; for o in "${OBJS[@]}"; do [ -n "${WANT[$s|$o]+x}" ] && l=1; done
    [ "$l" = 1 ] || bad "fit $s: no object listed to fit"
  done
}
cell() {   # cell WORK TEST IDX SPEC PATH: one check; the exit code, then the report, go to <work>/cells/IDX
  local w=$1 t=$2 i=$3 s=$4 p=$5 r
  r=$("$DECL_CHECK" "$p" --spec "$SPEC/$s" $t 2>&1 </dev/null); echo "$?" > "$w/cells/$i"; printf '%s\n' "$r" >> "$w/cells/$i"
}
fc_timed() {   # fc_timed WANT FILE: retry a nonzero result with timeout evidence (WANT: 0 fits, 1 does not fit)
  awk -F '\t' -v want="$1" '
    NR == 1 { failed = ($0 != "" && $0 != "0"); if (!failed) exit; next }
    $3 ~ /^timeout / && ($1 == "fail" || (want == 0 && $1 == "optional")) { timed = 1 }
    $1 == "fail" && $3 !~ /^timeout / { other = 1 }
    END { exit !(failed && timed && (want == 0 || !other)) }
  ' "$2" 2>/dev/null
}
fit_cells() {   # fit_cells TEST PAR LISTED-ONLY: run the cells PAR at a time; print PASS/FAIL per cell; sets NCELLS
  local test=$1 par=$2 only=$3 s o i=0 rc want fc_load= fc_slow=0 fc_report
  local -a fc_retried=()
  mkdir -p "$W/cells"; : > "$W/cells.lst"; : > "$W/cells.map"
  for s in $(printf '%s\n' "${!SPECS[@]}" | sort); do
    [ -n "$test" ] && ! ls "$SPEC/$s"/test/*.json >/dev/null 2>&1 && continue
    for o in "${OBJS[@]}"; do
      [ -n "$only" ] && [ -z "${WANT[$s|$o]+x}" ] && continue
      i=$((i+1)); printf '%s %s %s\n' "$i" "$s" "${OBJ[$o]}" >> "$W/cells.lst"; printf '%s %s %s\n' "$i" "$s" "$o" >> "$W/cells.map"
    done
  done
  NCELLS=$i; export -f cell; export SPEC
  xargs -P "$par" -L1 bash -c 'cell "$0" "$1" "$2" "$3" "$4"' "$W" "$test" < "$W/cells.lst" 2>/dev/null
  if [ "$par" -gt 1 ]; then
    while read -r i s o; do
      want=1; [ -n "${WANT[$s|$o]+x}" ] && want=0
      fc_timed "$want" "$W/cells/$i" || continue
      if [ -z "$fc_load" ]; then
        fc_load=$(cut -d' ' -f1 /proc/loadavg)
        fc_load=${fc_load:-unknown}
      fi
      cell "$W" "$test" "$i.alone" "$s" "${OBJ[$o]}"
      fc_retried[i]=1
    done < "$W/cells.map"
  fi
  while read -r i s o; do
    want=1; [ -n "${WANT[$s|$o]+x}" ] && want=0
    fc_report=$W/cells/$i
    if [ -n "${fc_retried[i]:-}" ]; then fc_report+=.alone; fi
    rc=$(head -1 "$fc_report" 2>/dev/null)
    if { [ "$want" = 0 ] && [ "$rc" = 0 ]; } || { [ "$want" = 1 ] && [ -n "$rc" ] && [ "$rc" != 0 ]; }; then
      ok "fit $s $o"
      if [ -n "${fc_retried[i]:-}" ]; then
        echo "  slow: timeout at -P $par, judged alone"
        if [ "$want" = 0 ]; then      # what the first run found besides timeouts may be a race: a pass alone does not clear it
          tail -n +2 "$W/cells/$i" | awk -F '\t' -v c="$s $o" '$1 == "fail" && $3 !~ /^timeout / { print "SLOW fit " c ": the first run also failed, not by timeout: " $0 }'
        fi
        fc_slow=$((fc_slow+1))
      fi
    else
      bad "fit $s $o"
      echo "  want $([ "$want" = 0 ] && echo fits || echo 'does not fit')"
      if [ -n "${fc_retried[i]:-}" ]; then
        echo "  first at -P $par:"
        tail -n +2 "$W/cells/$i" | sed 's/^/  | /'
        echo "  alone (load $fc_load):"
      fi
      tail -n +2 "$fc_report" | sed 's/^/  | /'
    fi
  done < "$W/cells.map"
  if [ "$fc_slow" -gt 0 ]; then
    echo "SLOW fit: $fc_slow of $NCELLS cells timed out at -P $par and were judged by a run alone (load $fc_load)"
  fi
}
fit_time() {   # fit_time NAME PAR: the TIME line
  local t1; t1=$(now)
  echo "TIME $1: $NCELLS cells, ${#SPECS[@]} specs x ${#OBJS[@]} objects, $(secs "$TB" "$t1") s wall at -P $2, boot+build $(secs "$T0" "$TB") s"
}
