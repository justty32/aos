#!/usr/bin/env bash
# p9ft.sh: starts and stops the p9ft mount in the background (pid and log next to the mount point) -- up [p9ft options], down, status; view / unview change its top folders while it is mounted.
# usage: p9ft.sh up [--root K] [--have A,B] [--nohave Q,K] [--view P1,P2=X] [--cache S]   (p9ft options, passed on;
#          mounts on $P9FT_MNT, default ~/aos/scratch/p9ft/mnt; pid in MNT.pid, log in MNT.log, control socket MNT.ctl)
#        p9ft.sh down | status | view [NAME[=SPEC],..] | unview NAME,..   (view / unview change top folders while mounted; one --view: no top folders, added ones are @-NAME)
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
MNT=${P9FT_MNT:-$HOME/aos/scratch/p9ft/mnt}
case $MNT in /*) ;; *) MNT=$PWD/$MNT ;; esac
MNT=${MNT%/}
PIDF=$MNT.pid LOGF=$MNT.log
# the mount table writes a backslash, blank, TAB and newline of a path as \134 \040 \011 \012: look for the path written so
TAB=$'\t' NL=$'\n' BS=\\
TABLED=${MNT//"$BS"/"${BS}134"}; TABLED=${TABLED// /"${BS}040"}; TABLED=${TABLED//"$TAB"/"${BS}011"}; TABLED=${TABLED//"$NL"/"${BS}012"}
QMNT=$(printf '%q' "$MNT")      # the mount point as a line to copy needs it (quoted when it has a blank)
mounted() { grep -qF " $TABLED fuse.p9ft " /proc/self/mounts; }
alive() {      # the pid in the file is our p9ft still, not a stranger that got its number: the last word of its command line is $MNT
  local a=()
  [ -f "$PIDF" ] && mapfile -d '' -t a 2> /dev/null < "/proc/$(cat "$PIDF")/cmdline" && [ ${#a[@]} -gt 0 ] && [ "${a[-1]}" = "$MNT" ]
}
# p9ft killed with its watchdog: Transport endpoint is not connected. A time out (124, 137) is a p9ft not answering, not stale.
stale() { mounted || return 1; timeout -k 1 5 stat "$MNT" > /dev/null 2>&1; case $? in 0|124|137) return 1 ;; esac; }
left() { echo "error: $MNT is a mount left behind by a p9ft that was killed; take it away first: fusermount3 -u $QMNT"; }
case ${1:-} in
up)
  shift
  if alive; then
    if [ $# -gt 0 ]; then
      echo "error: already up (pid $(cat "$PIDF"), mounted on $MNT); these options were not used: $*"
      echo "  to mount again with them: p9ft.sh down, then p9ft.sh up ...; to change top folders while mounted: p9ft.sh view"
      exit 1
    fi
    echo "already up: pid $(cat "$PIDF"), mounted on $MNT"; exit 0
  fi
  stale && { left; exit 1; }
  mounted && { echo "error: $MNT is still mounted by something else; run: fusermount3 -u $QMNT"; exit 1; }
  mkdir -p "$MNT"
  for v in $(compgen -e | grep '^AOS_'); do unset "$v"; done
  FROM=$(( $(stat -c %s "$LOGF" 2> /dev/null || echo 0) + 1 ))       # this run's part of the log starts here
  nohup "$HERE/p9ft" "$@" "$MNT" >> "$LOGF" 2>&1 < /dev/null &
  echo $! > "$PIDF"
  for _ in $(seq 50); do mounted && break; kill -0 "$(cat "$PIDF")" 2> /dev/null || break; sleep 0.1; done
  if mounted; then echo "mounted on $MNT (pid $(cat "$PIDF"); log $LOGF)"
    if [ -L "$MNT/@real" ]; then echo "  no top folders (one --view): cd $QMNT"; else echo "  top folders: $(ls "$MNT" | tr "\n" " ")(cd $QMNT/<one>)"; fi
  else
    ERR=$(tail -c +"$FROM" "$LOGF" | grep -E '(^|: )error: ' | tail -n 1)
    if [ -n "$ERR" ]; then echo "error: did not mount: ${ERR#error: }"; else echo "error: did not mount; the end of $LOGF:"; tail -c +"$FROM" "$LOGF" | tail -n 5; fi
    rm -f "$PIDF"; exit 1
  fi ;;
down)
  if alive; then
    kill -TERM "$(cat "$PIDF")"
    for _ in $(seq 60); do alive || break; sleep 0.1; done
  fi
  if alive; then echo "error: pid $(cat "$PIDF") did not end; it was left running"; exit 1; fi
  rm -f "$PIDF"
  if mounted; then fusermount3 -u "$MNT" 2> /dev/null || fusermount3 -u -z "$MNT"; fi
  if mounted; then echo "error: $MNT is still mounted; run: fusermount3 -u -z $QMNT"; exit 1; fi
  echo "unmounted $MNT" ;;
view|unview)
  exec "$HERE/p9ft" --ctl "$MNT" "$@" ;;
status)
  if alive; then echo "up: pid $(cat "$PIDF"), $(mounted && echo mounted || echo NOT mounted) on $MNT"
  elif stale; then echo "down; but $MNT is a mount left behind by a p9ft that was killed: fusermount3 -u $QMNT"
  else echo "down$(mounted && echo "; but $MNT is still mounted: fusermount3 -u $QMNT")"; fi ;;
*)
  sed -n '3,5p' "$0" | sed 's/^# //'; exit 2 ;;
esac
