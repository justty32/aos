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
# regular file = stop. The description: at most 4096 bytes, control bytes shown as ?.
#
# One place where sh cannot do what the Python version does; it says so and stops (exit 2, "the sh version stops
# here"): this script reached through a symlink without AOS_EXEC_BIN (Python finds aos-exec next to the target;
# POSIX sh has no realpath). What sh cannot promise (README): it has no non-blocking open, so a FIFO put in place of
# a declaration between the test and the open blocks the shell itself (no helper is left behind when it is killed).
# External programs: od reads each declaration file that is there (POSIX sh has no read with a byte limit, and read
# drops NUL bytes); pwd for a relative K; this script's own folder; uid without /proc; off the usual path ls -L
# (why a path does not resolve) and dd (why the shell could not open a file), both under LC_ALL=C.

PROG=aos-run
USAGE='usage: aos-run [--kernel K] CMD [ARGS...]  |  aos-run CMD --kernel K [ARGS...]'
LINE_MAX=4096

# byte-wise lengths and the shell's own messages; helpers get LC_ALL=C on their own command line (this one is not
# exported); the caller's LC_ALL is put back before exec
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

# stat says $1 is not there or cannot be reached: ask ls -L why (it only stats, so it cannot hang on a FIFO).
# found=0 if the reason is ENOENT; stops with the reason otherwise.
stat_reason() {
  if _e=$(LC_ALL=C ls -dL -- "$1" 2>&1 >/dev/null); then die "cannot read $1: it changed while it was read"; fi
  _e=${_e##*: }
  [ "$_e" = "No such file or directory" ] && { found=0; return 0; }
  die "cannot read $1: $_e"
}

# the shell could not open the regular file $1: ask open(2) why (through dd). found=0 if the reason is ENOENT
# (removed meanwhile); stops with the reason otherwise. dd can hang only if $1 was replaced by a FIFO in between.
open_reason() {
  if _e=$(LC_ALL=C dd if="$1" of=/dev/null count=0 2>&1 </dev/null); then
    die "cannot read $1: it changed while it was read"
  fi
  _e=${_e##*: }
  [ "$_e" = "No such file or directory" ] && { found=0; return 0; }
  die "cannot read $1: $_e"
}

# at most $2 bytes of file $1 as decimal numbers -> _o, and _r = ok | open (the shell cannot open it) | notreg (the
# opened file is not a regular file) | read (od failed; _o = the reason). The shell opens the file itself, so no
# helper is left waiting on a FIFO; the opened file is checked again on its fd (/dev/fd/4) before od reads it.
read_bytes() {
  _r=open _o=
  {
    if [ -f /dev/fd/4 ]; then
      if _o=$(LC_ALL=C od -An -v -tu1 -N "$2" <&4 2>&1); then _r=ok; else _r=read _o=${_o##*: }; fi
    else
      _r=notreg
    fi
  } 2>/dev/null 4<"$1"
}

# byte $1 (32-126) -> c
chr() {
  case $1 in
    32) c=' ' ;; 33) c='!' ;; 34) c='"' ;; 35) c='#' ;; 36) c='$' ;; 37) c='%' ;; 38) c='&' ;; 39) c=''\''' ;;
    40) c='(' ;; 41) c=')' ;; 42) c='*' ;; 43) c='+' ;; 44) c=',' ;; 45) c='-' ;; 46) c='.' ;; 47) c='/' ;;
    48) c='0' ;; 49) c='1' ;; 50) c='2' ;; 51) c='3' ;; 52) c='4' ;; 53) c='5' ;; 54) c='6' ;; 55) c='7' ;;
    56) c='8' ;; 57) c='9' ;; 58) c=':' ;; 59) c=';' ;; 60) c='<' ;; 61) c='=' ;; 62) c='>' ;; 63) c='?' ;;
    64) c='@' ;; 65) c='A' ;; 66) c='B' ;; 67) c='C' ;; 68) c='D' ;; 69) c='E' ;; 70) c='F' ;; 71) c='G' ;;
    72) c='H' ;; 73) c='I' ;; 74) c='J' ;; 75) c='K' ;; 76) c='L' ;; 77) c='M' ;; 78) c='N' ;; 79) c='O' ;;
    80) c='P' ;; 81) c='Q' ;; 82) c='R' ;; 83) c='S' ;; 84) c='T' ;; 85) c='U' ;; 86) c='V' ;; 87) c='W' ;;
    88) c='X' ;; 89) c='Y' ;; 90) c='Z' ;; 91) c='[' ;; 92) c='\' ;; 93) c=']' ;; 94) c='^' ;; 95) c='_' ;;
    96) c='`' ;; 97) c='a' ;; 98) c='b' ;; 99) c='c' ;; 100) c='d' ;; 101) c='e' ;; 102) c='f' ;; 103) c='g' ;;
    104) c='h' ;; 105) c='i' ;; 106) c='j' ;; 107) c='k' ;; 108) c='l' ;; 109) c='m' ;; 110) c='n' ;; 111) c='o' ;;
    112) c='p' ;; 113) c='q' ;; 114) c='r' ;; 115) c='s' ;; 116) c='t' ;; 117) c='u' ;; 118) c='v' ;; 119) c='w' ;;
    120) c='x' ;; 121) c='y' ;; 122) c='z' ;; 123) c='{' ;; 124) c='|' ;; 125) c='}' ;; 126) c='~' ;;
  esac
}

# the first line of $_p (stat says a regular file) by the rule -> line, or found=0 if it is gone (ENOENT)
read_decl() {
  read_bytes "$_p" $((LINE_MAX + 1))
  case $_r in
    open) open_reason "$_p"; return 0 ;;
    notreg) die "cannot read $_p: not a regular file" ;;
    read) die "cannot read $_p: $_o" ;;
  esac
  set -f; set -- $_o; set +f
  line= _i=0 _bad=
  for _b; do
    [ "$_b" = 10 ] && break
    [ "$_i" = "$LINE_MAX" ] && die "$_p: the first line is longer than $LINE_MAX bytes"
    if [ -z "$_bad" ]; then
      if [ "$_b" -ge 32 ] && [ "$_b" -le 126 ]; then chr "$_b"; line=$line$c; else _bad=$_b _boff=$_i; fi
    fi
    _i=$((_i + 1))
  done
  [ -z "$_bad" ] && return 0
  _m="$_p: byte $(printf '0x%02x' "$_bad") at offset $_boff of the first line; a declaration's first line is printable ASCII (0x20-0x7e) up to the first \\n"
  [ "$_bad" = 13 ] && _m="$_m; 0x0d is \\r: write the file with \\n line ends, not \\r\\n"
  die "$_m"
}

# the value of declaration file $1 (in $decl): found=1 and line=..., or found=0 (not there: ENOENT)
first_line() {
  pjoin "$decl" "$1"; _p=$r
  found=1
  if [ -f "$_p" ]; then read_decl; return 0; fi
  [ -e "$_p" ] && die "cannot read $_p: not a regular file"   # a folder, FIFO, device, socket
  # not there for sure: the folder is searchable and holds nothing by that name, not even a symlink
  if [ -d "$decl" ] && [ -x "$decl" ] && [ ! -L "$_p" ]; then found=0; return 0; fi
  # the same, a folder higher up (K/.aos/interfaces missing and the like)
  _cur=$kernel
  for _c in .aos interfaces aos exec; do
    pjoin "$_cur" "$_c"; _nxt=$r
    if [ -x "$_cur" ] && [ ! -e "$_nxt" ] && [ ! -L "$_nxt" ]; then found=0; return 0; fi
    [ -d "$_nxt" ] || break
    _cur=$_nxt
  done
  # test cannot tell (a symlink that does not resolve, a folder that is not searchable, a file on the way)
  stat_reason "$_p"
}

# the description file $1 as the rule shows it -> _fmt, a printf format ('' = none): the first 4096 bytes up to the
# first \n; bytes below 0x20 and 0x7f as ?, so is 0xc2 0x80-0x9f (a C1 control in UTF-8); other bytes as they are
desc_format() {
  _fmt=
  [ -f "$1" ] || return 0
  read_bytes "$1" "$LINE_MAX"
  [ "$_r" = ok ] || return 0
  set -f; set -- $_o; set +f
  _c2=
  for _b; do
    [ "$_b" = 10 ] && break
    if [ -n "$_c2" ]; then
      _c2=
      if [ "$_b" -ge 128 ] && [ "$_b" -le 159 ]; then _fmt="$_fmt?"; continue; fi
      _fmt="$_fmt\\302"
    fi
    if [ "$_b" = 194 ]; then _c2=1
    elif [ "$_b" -lt 32 ] || [ "$_b" = 127 ]; then _fmt="$_fmt?"
    else _fmt="$_fmt\\$((_b / 64))$((_b / 8 % 8))$((_b % 8))"
    fi
  done
  [ -n "$_c2" ] && _fmt="$_fmt\\302"
  return 0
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
  if [ -n "${AOS_EXEC_BIN-}" ]; then
    # like execve in the other versions: no slash = a file in the cwd, not a PATH lookup; never an option to exec
    b=$AOS_EXEC_BIN
    case $b in */*) ;; *) b=./$b ;; esac
    case $b in -*) b=./$b ;; esac
    return
  fi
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
  pjoin "$kernel" .aos/interfaces/aos/description
  desc_format "$r"
  printf '%s: error: the entry %s of kernel %s has format "%s"; aos-run only runs format "aos-exec" and does not guess how to use other ones\n' \
    "$PROG" "$rel" "$kernel" "$line" >&2
  if [ -n "$_fmt" ]; then
    # _fmt holds only octal escapes and ?, so it is safe as a printf format
    { printf '%s: the kernel says: ' "$PROG"; printf "$_fmt"; printf '\n'; } >&2
  else
    printf '%s: the kernel says: (no description)\n' "$PROG" >&2
  fi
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
