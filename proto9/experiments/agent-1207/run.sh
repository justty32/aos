#!/bin/bash
# run.sh: one-shot check of the agent-1207 prototype -- since round 11 against spec tag spec-1208 (proto9/spec/aos/): base request rules, kernel, proc, hook (agent side), llm, agent-src, tooldef, agent (usage, timer, mail since round 12), mail, timer, extensions goal, tools-call and compact, and since round 13 the llm kernel (./llm-kernel); section 15 is round 11, section 16 round 12, section 17 round 13, sections 18 and 19 round 14 (19: ./aos-mcp, and ./eca-llm with the eca domain where no CLI is started; the real CLIs are ./eca.sh), section 20 round 15 (eca rule 6), section 21 round 16 (eca-a2a with a stand-in Claude Code, holes 179-181), section 22 round 17 (request spec rule 3a: arguments with blanks over .sock and .in/.out; eca-a2a on by default), section 22b ./eca-usage reading the used quota from /usage in an idle eca screen (user 12-12 paragraph 431; a stand-in Claude Code), section 23 the 12-09 catch-up (tooldef names in tools add --name and aos-mcp; the shell mode is tested in proto9/aos/test.sh), section 24 eca open -a attaching from aos exec on a terminal (user 12-09 paragraphs 288-290), section 25 an eca's screen closing when it stops (user 12-09 paragraph 294), section 26 a kernel started again after a cut-off starting what it was running (user 12-09 paragraph 295), section 27 the guard of tests/nocli.sh (no real claude, codex or pi on PATH; a scratch short enough for its sockets), section 28 a kernel under a kernel and section 29 three pits (an ended proc's state, links to nothing in a source, aos exec on a text file with x) (user 12-09 paragraph 297), section 30 which extensions an agent carries: S/.aosm -> its meta's "ext" (user 12-09 paragraphs 299, 300), section 31 the ext domain on its own, X ext ls|add, taken on while running (paragraphs 309, 310), sections 32-34 the register: each level's own meta.json and .aosm, a subdomain registered in one place, taken on first and registered after (paragraphs 321-340), the older sections cite the 12-07 user-advice versions they were written for (changed where spec-1208 says otherwise). Prints PASS/FAIL per item and a total. includes llm/litellm against a fake OpenAI server (no network). Over .sock and .in/.out the exit code comes back in the trailer, so every failure is checked by its exit code. The shared functions are in tests/lib.sh, the setup in tests/fixtures.sh, each section in tests/<NN>-<name>.sh, sourced here in this order (they share their state: one section alone does not run). usage: ./run.sh > out.txt 2>&1   (scratch: $RUN_SH_SCRATCH, default ~/.aos/scratch/agent-1207; keep it short: a .sock path is at most 107 bytes)
H0=$0; [ -L "$H0" ] && { H0=$(realpath "$H0" 2> /dev/null) || { echo "${0##*/}: refused: called through a link, and realpath is not on PATH or the link is broken" >&2; exit 2; }; }   # called through a link: the file it leads to (the only outside command before the guard)
case $H0 in */*) cd "${H0%/*}" || exit 2;; esac     # no dirname: the guard below must speak even when PATH has none (27.6)
. tests/nocli.sh; nocli_path run.sh || exit 2      # no folder with a claude, codex or pi on PATH: no test reaches a real model CLI (section 27)
[ -n "$RUN_SH_CAPPED" ] || RUN_SH_CAPPED=1 exec timeout -k 10 900 "$PWD/${H0##*/}" "$@"   # the whole run is capped at 900 s (a loaded machine; 600 until round 12)
for v in $(env | grep -o '^AOS_[A-Za-z0-9_]*'); do unset "$v"; done
[ -z "$(env | grep '^AOS_')" ] || { echo "run.sh: AOS_ variables left" >&2; exit 2; }
unset AGENT_BODY      # the old name (before AOS_AGENT_SELF); 9.6 checks tools no longer get it
export PYTHONDONTWRITEBYTECODE=1
umask 022
ME=$PWD; S=$ME/defs/alice; T0=$(date +%s)
SCR=${RUN_SH_SCRATCH:-$HOME/.aos/scratch/agent-1207}; mkdir -p "$SCR" || exit 2
W=$(mktemp -d "$SCR/run-$(date +%Y%m%d-%H%M%S)-XXXX") || exit 2     # new and empty; left in place on purpose
nocli_scratch run.sh "$W" || { rmdir "$W"; exit 2; }     # too long for the sockets under it: refused
AOSD=$(cd "$ME/../../aos" && pwd); export PATH=$AOSD:$PATH      # the aos command (proto9/aos); rq = aos req, ex = aos exec, errors merged into stdout
mkdir -p "$W/bin"
printf '#!/bin/sh\nexec "%s" req "$@" 2>&1\n' "$AOSD/aos" > "$W/bin/rq"
printf '#!/bin/sh\nexec "%s" exec "$@" 2>&1\n' "$AOSD/aos" > "$W/bin/ex"
chmod +x "$W/bin/rq" "$W/bin/ex"; C=$W/bin/rq; CX=$W/bin/ex
echo "scratch: $W"
unset TMUX; export TMUX_TMPDIR=$W/tmux; mkdir -p "$TMUX_TMPDIR"     # tmux servers of our own (each eca screen has one, tmux -L <name>: under this folder), not the user's
K=$W/K; BG=()
cleanup() { for p in "${BG[@]}"; do kill "$p" 2>/dev/null; done; for s in "$TMUX_TMPDIR"/tmux-*/*; do [ -S "$s" ] && tmux -S "$s" kill-server 2>/dev/null; done; wait 2>/dev/null; }
trap cleanup EXIT
trap 'echo "run.sh: stopped by a signal (the 900 s cap?)"; exit 124' TERM

PASS=0; FAIL=0

. "$ME/tests/lib.sh"
. "$ME/tests/fixtures.sh"

. "$ME/tests/01-call-format.sh"
. "$ME/tests/02-kernel.sh"
. "$ME/tests/03-proc.sh"
. "$ME/tests/04-agent-source.sh"
. "$ME/tests/05-talk.sh"
. "$ME/tests/06-ctl-status.sh"
. "$ME/tests/07-history-system.sh"
. "$ME/tests/08-llm.sh"
. "$ME/tests/08a-ask-no-wait.sh"
. "$ME/tests/08c-chat-no-wait.sh"
. "$ME/tests/08b-litellm.sh"
. "$ME/tests/09-tools.sh"
. "$ME/tests/10-hooks.sh"
. "$ME/tests/11-emit.sh"
. "$ME/tests/12-goal.sh"
. "$ME/tests/14-round9.sh"
. "$ME/tests/15-round11.sh"
. "$ME/tests/15b-round11-agent.sh"
. "$ME/tests/16-round12.sh"
. "$ME/tests/16b-round12-timer-mail.sh"
. "$ME/tests/17-round13.sh"
. "$ME/tests/18-round14.sh"
. "$ME/tests/19-aos-mcp.sh"
. "$ME/tests/20-round15.sh"
. "$ME/tests/21-round16.sh"
. "$ME/tests/22-round17.sh"
. "$ME/tests/22b-usage.sh"
. "$ME/tests/23-catchup.sh"
. "$ME/tests/24-attach.sh"
. "$ME/tests/25-stopclose.sh"
. "$ME/tests/26-revive.sh"
. "$ME/tests/27-nocli.sh"
. "$ME/tests/28-kernkern.sh"
. "$ME/tests/29-pits.sh"
. "$ME/tests/30-ext.sh"
. "$ME/tests/31-ext-domain.sh"
. "$ME/tests/32-ext-meta.sh"
. "$ME/tests/33-ext-subdomain.sh"
. "$ME/tests/34-ext-register.sh"
. "$ME/tests/34b-media.sh"
. "$ME/tests/34c-ext-rm.sh"
. "$ME/tests/34e-mail-gate.sh"
. "$ME/tests/34g-mail-gate-eca.sh"
. "$ME/tests/34f-cutoff.sh"
. "$ME/tests/34h-ns.sh"
. "$ME/tests/34i-tracks.sh"
. "$ME/tests/34j-steps.sh"
. "$ME/tests/34j-steps-qa2.sh"
. "$ME/tests/34k-mail-edge.sh"
. "$ME/tests/34l-mail-kept-surrogate.sh"
. "$ME/tests/34m-guard.sh"
. "$ME/tests/34n-kname.sh"
. "$ME/tests/34o-kenv.sh"
. "$ME/tests/34p-krename.sh"
. "$ME/tests/34r-eca-sleep.sh"
. "$ME/tests/13-end.sh"

echo
echo "TOTAL: $PASS PASS, $FAIL FAIL ($(( $(date +%s) - T0 )) s; scratch $W)"
[ "$FAIL" = 0 ]
