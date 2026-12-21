#!/usr/bin/env bash
# handin.sh <commit C> <work folder> <job name> <path>...
# Stage 2 hand-in: copy the files of commit C at <path>... (files or folders, repo-relative) into the NEW folder <work>/<job>.
# Only plain `git archive | tar -x`; git runs in ~/repo/aos only, never in the work folder. Writes nothing else.
# Run it while the wca is idle or killed. Never `cd` into the work folder, never open it in an editor/git-aware prompt.
[ -n "${BASH_VERSION:-}" ] || { echo "handin: bash only" >&2; exit 2; }
set -euo pipefail
REPO=$HOME/repo/aos
die() { echo "handin: $*" >&2; exit 1; }
[ $# -ge 4 ] || { echo "usage: handin.sh <commit> <work folder> <job name> <path>..." >&2; exit 2; }
c=$1 work=$2 job=$3; shift 3
case $c in -*|'') die "bad commit '$c'";; esac
C=$(git -C "$REPO" rev-parse --verify --quiet "$c^{commit}") || die "no such commit: $c"
[[ $job =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || die "job name must match [A-Za-z0-9][A-Za-z0-9._-]*: '$job'"
[ -d "$work" ] && [ ! -L "$work" ] || die "work folder must exist and not be a link: $work"
dest=$work/$job
{ [ -e "$dest" ] || [ -L "$dest" ]; } && die "refusing: $dest exists"
for p in "$@"; do
  [[ $p =~ ^[A-Za-z0-9._/-]+$ ]] && [[ $p != /* && $p != -* && $p != *//* && $p != */ && $p != . && $p != ./* && $p != */./* && $p != */. && $p != ..* && $p != */../* && $p != */.. ]] \
    || die "path not plain repo-relative (letters digits . _ - /): '$p'"
  # a path at C must be a regular file or a folder of regular files (no link, no submodule)
  found=$(git -C "$REPO" ls-tree -r "$C" -- "$p" | awk -v p="$p" '$4==p || index($4,p"/")==1') || true
  [ -n "$found" ] || die "not in $C: $p"
  bad=$(printf '%s\n' "$found" | awk '$1!="100644" && $1!="100755"') || true
  [ -z "$bad" ] || die "non-regular entry at $C (link or submodule), refusing: $(printf '%s' "$bad" | head -3)"
done
mkdir "$dest"                       # no -p: parent exists, name is new
git -C "$REPO" archive "$C" -- "$@" | tar -x --no-same-owner --no-same-permissions -C "$dest"
echo "handed in from $C into $dest:"
git -C "$REPO" ls-tree -r --name-only "$C" -- "$@"
echo "base for take-back: $C   prefixes: $*"
