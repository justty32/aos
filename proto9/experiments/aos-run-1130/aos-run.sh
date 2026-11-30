#!/bin/sh
# aos-run (POSIX sh): the same command line and behaviour as kernel-exec-1129/aos-run (Python), experiment 11-30.
# usage: aos-run [--kernel K] CMD [ARGS...]      or      aos-run CMD --kernel K [ARGS...]
# K defaults to $AOS_KERNEL. The entry is K/<path>, path = first line of K/.aos/interfaces/aos/exec/path,
# default .aos/exec. If K/.aos/interfaces/aos/exec/format is there and is not "aos-exec", aos-run does not run it:
# it prints the first line of K/.aos/interfaces/aos/description and the format name and exits 2. Otherwise it execs
#   aos-exec -- K/<path> CMD [ARGS...]
# with AOS_RUN_KERNEL=<K, absolute> in the environment (aos-exec: $AOS_EXEC_BIN, else the proto9 build, else PATH).
# K under /proc/ gets a one-line reminder on stderr; AOS_RUN_QUIET=1 hides it.
# Declaration files are read by the rule in kernel-exec-1129's README ("宣告檔怎麼讀", 11-30): bytes up to the first
# \n, no stripping, printable ASCII, at most 4096 bytes; not there (ENOENT) = the default; there but not a readable
# regular file = stop.
#
# One place where sh cannot do what the Python version does; it says so and stops (exit 2, "the sh version stops
# here"): this script reached through a symlink without AOS_EXEC_BIN (Python finds aos-exec next to the target;
# POSIX sh has no realpath). Only builtins on the usual path. External programs only for: a relative K (pwd), this
# script's own folder, uid without /proc, and three branches off the usual path: dd when a declaration cannot be
# shown to be missing with test (to get open(2)'s reason), od when a first line holds a bad byte (which byte, where),
# head and wc when /proc/$$/fdinfo cannot be read (the line's real length: read drops NUL bytes).

PROG=aos-run
USAGE='usage: aos-run [--kernel K] CMD [ARGS...]  |  aos-run CMD --kernel K [ARGS...]'
NONPRINT='*[! -~]*'   # with LC_ALL=C: any byte that is not printable ASCII
LINE_MAX=4096

# byte-wise patterns and lengths; the caller's LC_ALL is put back before exec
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

# $1 cannot be shown to be missing with test: ask open(2) (through dd). Returns if it opens; found=0 and returns
# if the reason is ENOENT; stops with the reason otherwise.
open_reason() {
  if _e=$(dd if="$1" of=/dev/null count=0 2>&1); then return 0; fi
  _e=${_e##*: }
  [ "$_e" = "No such file or directory" ] && { found=0; return 0; }
  die "cannot read $1: $_e"
}

# first line $2 bytes long of $1 holds a byte outside 0x20-0x7e: say which and where
bad_byte() {
  _i=0
  for _b in $(od -An -v -tu1 -N "$2" -- "$1"); do
    if [ "$_b" -lt 32 ] || [ "$_b" -gt 126 ]; then
      _m="$1: byte $(printf '0x%02x' "$_b") at offset $_i of the first line; a declaration's first line is printable ASCII (0x20-0x7e) up to the first \\n"
      [ "$_b" = 13 ] && _m="$_m; 0x0d is \\r: write the file with \\n line ends, not \\r\\n"
      die "$_m"
    fi
    _i=$((_i + 1))
  done
  die "cannot read $1: the first line changed while it was read"
}

# read the first line of $_p (a readable regular file) into line, by the rule
read_decl() {
  # read drops NUL bytes, so the line's real length is where read left the file (POSIX: just past the \n), seen in
  # /proc/$$/fdinfo. The file is on fd 4 (the caller's fd 4 is put back after the braces): fdinfo is made when it is
  # read, and "read <&4" only borrows fd 0 for the read itself.
  _pos=
  {
    IFS= read -r line <&4; _nl=$?
    while read -r _k _v; do case $_k in pos:) _pos=$_v; break ;; esac; done 2>/dev/null < "/proc/$$/fdinfo/4"
  } 4< "$_p"
  if [ -n "$_pos" ]; then
    _len=$_pos
  else
    _len=$(head -n 1 -- "$_p" | wc -c)
    _len=$((_len))
  fi
  [ "$_nl" = 0 ] && _len=$((_len - 1))
  [ "$_len" -gt "$LINE_MAX" ] && die "$_p: the first line is longer than $LINE_MAX bytes"
  [ "${#line}" = "$_len" ] || bad_byte "$_p" "$_len"
  case $line in $NONPRINT) bad_byte "$_p" "$_len" ;; esac
}

# the value of declaration file $1 (in $decl): found=1 and line=..., or found=0 (not there: ENOENT)
first_line() {
  pjoin "$decl" "$1"; _p=$r
  found=1
  if [ -f "$_p" ] && [ -r "$_p" ]; then read_decl; return 0; fi
  # not there for sure: the folder is searchable and holds nothing by that name, not even a symlink
  if [ -d "$decl" ] && [ -x "$decl" ] && [ ! -e "$_p" ] && [ ! -L "$_p" ]; then found=0; return 0; fi
  # the same, a folder higher up (K/.aos/interfaces missing and the like)
  _cur=$kernel
  for _c in .aos interfaces aos exec; do
    pjoin "$_cur" "$_c"; _nxt=$r
    if [ -x "$_cur" ] && [ ! -e "$_nxt" ] && [ ! -L "$_nxt" ]; then found=0; return 0; fi
    [ -d "$_nxt" ] || break
    _cur=$_nxt
  done
  [ -e "$_p" ] && [ ! -f "$_p" ] && die "cannot read $_p: not a regular file"   # a folder, FIFO, device, socket
  # test cannot tell (a symlink that does not resolve, a folder that is not searchable, a file on the way):
  # ask open(2)
  open_reason "$_p"
  [ "$found" = 0 ] && return 0
  [ -f "$_p" ] || die "cannot read $_p: not a regular file"
  read_decl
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
case $rel in /*) die "$decl/path: \"$rel\" must be relative to the kernel" ;; esac
pjoin "$kernel" "$rel"; entry=$r
first_line format
if [ "$found" = 1 ] && [ -n "$line" ] && [ "$line" != aos-exec ]; then
  # the description: its first line as raw bytes (read leaves out NUL bytes, as the rule says); none if not readable
  pjoin "$kernel" .aos/interfaces/aos/description
  text=
  if [ -f "$r" ] && [ -r "$r" ]; then IFS= read -r text < "$r" || :; fi
  [ -n "$text" ] || text='(no description)'
  printf '%s: error: the entry %s of kernel %s has format "%s"; aos-run only runs format "aos-exec" and does not guess how to use other ones\n' \
    "$PROG" "$rel" "$kernel" "$line" >&2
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
