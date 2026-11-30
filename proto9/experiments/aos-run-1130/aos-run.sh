#!/bin/sh
# aos-run (POSIX sh): the same command line and behaviour as kernel-exec-1129/aos-run (Python), experiment 11-30.
# usage: aos-run [--kernel K] CMD [ARGS...]      or      aos-run CMD --kernel K [ARGS...]
# K defaults to $AOS_KERNEL. The entry is K/<path>, path = first line of K/.aos/interfaces/aos/exec/path,
# default .aos/exec. If K/.aos/interfaces/aos/exec/format exists and is not "aos-exec", aos-run does not run it:
# it prints the kernel's description and the format name and exits 2. Otherwise it execs
#   aos-exec -- K/<path> CMD [ARGS...]
# with AOS_RUN_KERNEL=<K, absolute> in the environment (aos-exec: $AOS_EXEC_BIN, else the proto9 build, else PATH).
# K under /proc/ gets a one-line reminder on stderr; AOS_RUN_QUIET=1 hides it.
#
# Where sh cannot do what the Python version does, this script says so and stops (exit 2, "the sh version stops
# here") instead of guessing. Those places: a declaration line (path, format) with bytes outside printable ASCII;
# a symlink in the declaration path that does not resolve (dangling = no declaration, loop = error: sh cannot tell);
# a description that is not valid UTF-8 or holds NUL bytes; this script reached through a symlink (Python finds
# aos-exec next to the target). Not checked at all (Python would stop with "cannot read"): NUL bytes in a
# declaration line, invalid UTF-8 after the first line of a declaration file. Only builtins on the usual path;
# external programs only for: a relative K (pwd), this script's own folder, uid without /proc, the error branches.

PROG=aos-run
USAGE='usage: aos-run [--kernel K] CMD [ARGS...]  |  aos-run CMD --kernel K [ARGS...]'
CR='' # one carriage return byte between the quotes
NONPRINT='*[! -~]*'   # with LC_ALL=C: any byte that is not printable ASCII

# byte-wise patterns; the caller's LC_ALL is put back before exec
had_lc=${LC_ALL+1} old_lc=${LC_ALL-}
LC_ALL=C

die() { printf '%s: error: %s\n' "$PROG" "$1" >&2; exit 2; }
stop_here() { printf '%s: error: %s (the sh version stops here; use the C or Python version)\n' "$PROG" "$1" >&2; exit 2; }

# os.path.join(a, b) -> r
pjoin() {
  case $2 in
    /*) r=$2 ;;
    *) case $1 in ''|*/) r=$1$2 ;; *) r=$1/$2 ;; esac ;;
  esac
}

# replace every $2 in $1 by $3 -> r
repl() {
  r= _s=$1
  while :; do
    case $_s in
      *"$2"*) r=$r${_s%%"$2"*}$3; _s=${_s#*"$2"} ;;
      *) r=$r$_s; break ;;
    esac
  done
}

# Python repr() of a printable-ASCII string -> q
pyrepr() {
  case $1 in
    *"'"*) case $1 in *'"'*) _dq=1 ;; *) _dq=0 ;; esac ;;
    *) _dq=1 ;;
  esac
  repl "$1" '\' '\\'
  if [ "$_dq" = 0 ]; then q="\"$r\""; else repl "$r" "'" "\\'"; q="'$r'"; fi
}

# first line of declaration file $1 (in $decl): found=1 and line=..., or found=0 (FileNotFoundError)
first_line() {
  pjoin "$decl" "$1"; _p=$r
  _cur=$kernel
  found=0
  for _c in .aos interfaces aos exec "$1"; do
    pjoin "$_cur" "$_c"; _nxt=$r
    [ -x "$_cur" ] || die "cannot read $_p: Permission denied"
    if [ -d "$_nxt" ]; then
      [ "$_c" = "$1" ] && [ "$_nxt" = "$_p" ] && die "cannot read $_p: Is a directory"
      _cur=$_nxt
      continue
    fi
    if [ -e "$_nxt" ]; then
      [ "$_nxt" = "$_p" ] || die "cannot read $_p: Not a directory"
      [ -r "$_p" ] || die "cannot read $_p: Permission denied"
      line=
      IFS= read -r line < "$_p" || [ -n "$line" ] || :
      line=${line%%"$CR"*}          # universal newlines: \r ends the line too
      case $line in $NONPRINT) stop_here "$_p: the first line has bytes other than printable ASCII" ;; esac
      found=1
      return 0
    fi
    [ -L "$_nxt" ] && stop_here "$_nxt is a symlink that does not resolve (Python: no file if dangling, an error if it loops; sh cannot tell which)"
    return 0
  done
}

# Python's str.strip() whitespace, as bytes (UTF-8), one per argument
py_ws() {
  set -- ' ' "$(printf '\t')" "
" "$(printf '\013')" "$(printf '\014')" "$(printf '\034')" "$(printf '\035')" "$(printf '\036')" "$(printf '\037')" \
    "$(printf '\302\205')" "$(printf '\302\240')" "$(printf '\341\232\200')" "$(printf '\343\200\200')" \
    "$(printf '\342\200\250')" "$(printf '\342\200\251')" "$(printf '\342\200\257')" "$(printf '\342\201\237')"
  for _o in 200 201 202 203 204 205 206 207 210 211 212; do set -- "$@" "$(printf "\\342\\200\\$_o")"; done
  _t=$text
  _changed=1
  while [ "$_changed" = 1 ]; do
    _changed=0
    for _w in "$@"; do
      case $_t in "$_w"*) _t=${_t#"$_w"}; _changed=1 ;; esac
      case $_t in *"$_w") _t=${_t%"$_w"}; _changed=1 ;; esac
    done
  done
  text=$_t
}

# open(p, encoding="utf-8", errors="replace").read().strip() -> found=1 text=..., or found=0 on any OSError
read_text() {
  found=0
  [ -e "$1" ] && [ ! -d "$1" ] && [ -r "$1" ] || return 0
  if [ "$(wc -c < "$1")" != "$(tr -d '\000' < "$1" | wc -c)" ]; then stop_here "$1 holds NUL bytes"; fi
  text=$(cat -- "$1"; echo .) || return 0   # the dot keeps trailing newlines
  text=${text%.}
  case $text in
    $NONPRINT) iconv -f UTF-8 -t UTF-8 < "$1" > /dev/null 2>&1 ||
                stop_here "$1 is not valid UTF-8 (Python replaces the bad bytes with U+FFFD; sh cannot)" ;;
  esac
  repl "$text" "$CR
" "
"; repl "$r" "$CR" "
"; text=$r
  py_ws
  found=1
}

# posixpath.normpath -> r
normpath() {
  case $1 in
    '') r=.; return ;;
    //*) case $1 in ///*) _init=/ ;; *) _init=// ;; esac ;;
    /*) _init=/ ;;
    *) _init= ;;
  esac
  _out= _n=0
  _oldifs=$IFS; IFS=/; set -f
  set -- $1
  IFS=$_oldifs; set +f
  for _c in "$@"; do
    case $_c in
      ''|.) ;;
      ..)
        if [ -z "$_init" ] && [ "$_n" = 0 ]; then
          _out=$_out/..; _n=$((_n + 1))
        elif [ "$_n" != 0 ] && [ "${_out##*/}" = .. ]; then
          _out=$_out/..; _n=$((_n + 1))
        elif [ "$_n" != 0 ]; then
          case $_out in */*) _out=${_out%/*} ;; *) _out= ;; esac; _n=$((_n - 1))
        fi ;;
      *) _out=$_out/$_c; _n=$((_n + 1)) ;;
    esac
  done
  _out=${_out#/}
  r=$_init$_out
  [ -n "$r" ] || r=.
}

# shutil.which("aos-exec") -> r (empty if none)
which_aos_exec() {
  if [ -n "${PATH+1}" ]; then _path=$PATH; else _path=$(getconf PATH); fi
  r=
  [ -n "$_path" ] || return 0
  _rest=$_path:
  while [ -n "$_rest" ]; do
    _d=${_rest%%:*}; _rest=${_rest#*:}
    pjoin "$_d" aos-exec
    if [ -e "$r" ] && [ -x "$r" ] && [ ! -d "$r" ]; then return 0; fi
  done
  r=
}

aos_exec_bin() {
  if [ -n "${AOS_EXEC_BIN-}" ]; then b=$AOS_EXEC_BIN; return; fi
  [ -L "$0" ] && stop_here "this script was reached through the symlink $0 (Python looks for aos-exec next to the target; POSIX sh has no realpath)"
  case $0 in */*) _here=${0%/*} ;; *) _here=. ;; esac
  _here=$(CDPATH= cd -P -- "${_here:-/}" && pwd -P) || _here=
  if [ -n "$_here" ]; then
    normpath "$_here/../../cpp/aos-exec/build/bin/aos-exec"
    if [ -x "$r" ]; then b=$r; return; fi
  fi
  which_aos_exec
  [ -n "$r" ] || die "no aos-exec: set AOS_EXEC_BIN, build proto9/cpp/aos-exec, or put aos-exec on PATH"
  b=$r
}

# ---- command line ----
kernel= have_k=0
while [ $# -gt 0 ]; do
  case $1 in
    --) shift; break ;;
    --kernel) [ $# -ge 2 ] || die "--kernel needs a value ($USAGE)"; kernel=$2; have_k=1; shift 2; continue ;;
    --kernel=*) kernel=${1#--kernel=}; have_k=1; shift; continue ;;
    -h|--help) printf '%s\n' "$USAGE"; exit 0 ;;
    -) ;;
    -*) die "unknown flag $1 ($USAGE)" ;;
  esac
  break
done
[ $# -gt 0 ] || die "no CMD ($USAGE)"
cmd=$1; shift
if [ $# -ge 2 ] && [ "$1" = --kernel ]; then
  kernel=$2; have_k=1; shift 2
elif [ $# -ge 1 ]; then
  case $1 in --kernel=*) kernel=${1#--kernel=}; have_k=1; shift ;; esac
fi
[ "$have_k" = 1 ] || kernel=${AOS_KERNEL-}
[ -n "$kernel" ] || die "no kernel: give --kernel K or set AOS_KERNEL"

# ---- the declaration ----
[ -d "$kernel" ] || die "kernel $kernel is not a directory"
pjoin "$kernel" .aos/interfaces/aos/exec; decl=$r
first_line path
if [ "$found" = 1 ] && [ -n "$line" ]; then rel=$line; else rel=.aos/exec; fi
case $rel in /*) pyrepr "$rel"; die "$decl/path: $q must be relative to the kernel" ;; esac
pjoin "$kernel" "$rel"; entry=$r
first_line format
if [ "$found" = 1 ] && [ "$line" != aos-exec ]; then
  fmt=$line
  pjoin "$decl" description; read_text "$r"
  if [ "$found" = 0 ] || [ -z "$text" ]; then pjoin "$kernel" .aos/description; read_text "$r"; fi
  [ "$found" = 1 ] && [ -n "$text" ] || text='(no description)'
  pyrepr "$fmt"
  printf '%s: error: the entry %s of kernel %s has format %s; aos-run only runs format "aos-exec" and does not guess how to use other ones\n' \
    "$PROG" "$rel" "$kernel" "$q" >&2
  printf '%s: the kernel says: %s\n' "$PROG" "$text" >&2
  exit 2
fi
[ -e "$entry" ] || [ -L "$entry" ] ||
  die "kernel $kernel has no entry at $rel (the default is .aos/exec; another place can be declared in .aos/interfaces/aos/exec/path)"

# ---- run ----
case $kernel in /*) normpath "$kernel" ;; *) normpath "$(pwd -P)/$kernel" ;; esac
absk=$r
case $absk in
  /proc/*)
    if [ -z "${AOS_RUN_QUIET-}" ]; then
      uid=
      while read -r _k _v _rest; do
        case $_k in Uid:) uid=$_v; break ;; esac
      done < /proc/self/status 2>/dev/null
      [ -n "$uid" ] || uid=$(id -ru)
      printf "%s: note: running %s's entry as you (uid %s); whoever can write that directory decides what runs\n" \
        "$PROG" "$kernel" "$uid" >&2
    fi ;;
esac
aos_exec_bin
if [ -n "$had_lc" ]; then LC_ALL=$old_lc; else unset LC_ALL; fi
AOS_RUN_KERNEL=$absk
export AOS_RUN_KERNEL
exec "$b" -- "$entry" "$cmd" "$@"
