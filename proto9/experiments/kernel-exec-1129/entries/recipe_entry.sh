#!/bin/sh
# recipe_entry.sh: the .aos/exec of a pack recipe (a folder made by "pack build"): run CMD from the pack this .aos sits in, with pack run.
# run.py copies this file into OUT/.aos/exec and replaces @PACK@ with the absolute path of the pack tool.
# $AOS_CD (set by aos-exec) is OUT/.aos, so the recipe is its parent. With $AOS_ROOT set, the proc goes to that
# daemon (pack run --reuse); without it, pack run starts a private daemon for this one command.
PACK=@PACK@
k=$(dirname "$AOS_CD")
if [ -n "$AOS_ROOT" ]; then
    AOS_DAEMON=$AOS_ROOT exec "$PACK" run "$k" --reuse -- "$@"
fi
exec "$PACK" run "$k" -- "$@"
