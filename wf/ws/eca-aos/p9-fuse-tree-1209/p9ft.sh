#!/usr/bin/env bash
# p9ft.sh: starts and stops the p9ft mount in the background (pid and log in the scratch folder) -- up [p9ft options], down, status; view / unview change its top folders while it is mounted.
# usage: p9ft.sh up [--root K] [--have A,B] [--nohave Q,K] [--view P1,P2=X]   (p9ft options, passed on; mounts on $P9FT_MNT, default ~/.aos/scratch/p9ft/mnt)
#        p9ft.sh down | status | view [NAME[=IFACE],..] | unview NAME,..   (view / unview change top folders while mounted)
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
S=$HOME/.aos/scratch/p9ft
MNT=${P9FT_MNT:-$S/mnt}
PIDF=$S/p9ft.pid LOGF=$S/p9ft.log
mounted() { grep -q " $MNT fuse.p9ft " /proc/self/mounts; }
alive() { [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2> /dev/null; }
case ${1:-} in
up)
  shift
  if alive; then echo "already up: pid $(cat "$PIDF"), mounted on $MNT"; exit 0; fi
  mounted && { echo "error: $MNT is still mounted by something else; run: fusermount3 -u $MNT"; exit 1; }
  mkdir -p "$MNT"
  for v in $(compgen -e | grep '^AOS_'); do unset "$v"; done
  nohup "$HERE/p9ft" "$@" "$MNT" >> "$LOGF" 2>&1 < /dev/null &
  echo $! > "$PIDF"
  for _ in $(seq 50); do mounted && break; kill -0 "$(cat "$PIDF")" 2> /dev/null || break; sleep 0.1; done
  if mounted; then echo "mounted on $MNT (pid $(cat "$PIDF"); log $LOGF)"; echo "  top folders: $(ls "$MNT" | tr "\n" " ")(cd $MNT/<one>)"
  else echo "error: did not mount; the last lines of $LOGF:"; tail -n 5 "$LOGF"; rm -f "$PIDF"; exit 1; fi ;;
down)
  if alive; then
    kill -TERM "$(cat "$PIDF")"
    for _ in $(seq 60); do alive || break; sleep 0.1; done
  fi
  if alive; then echo "error: pid $(cat "$PIDF") did not end; it was left running"; exit 1; fi
  rm -f "$PIDF"
  if mounted; then fusermount3 -u "$MNT" 2> /dev/null || fusermount3 -u -z "$MNT"; fi
  if mounted; then echo "error: $MNT is still mounted; run: fusermount3 -u -z $MNT"; exit 1; fi
  echo "unmounted $MNT" ;;
view|unview)
  exec "$HERE/p9ft" --ctl "$MNT" "$@" ;;
status)
  if alive; then echo "up: pid $(cat "$PIDF"), $(mounted && echo mounted || echo NOT mounted) on $MNT"
  else echo "down$(mounted && echo "; but $MNT is still mounted: fusermount3 -u $MNT")"; fi ;;
*)
  sed -n '3,4p' "$0" | sed 's/^# //'; exit 2 ;;
esac
