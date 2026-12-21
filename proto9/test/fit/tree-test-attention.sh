# Builds a private attention node and a fake-only correspondent whose mailbox stands in for delivery.
AT2_SRC=$W/at2-src
AT2_U=$R/kernel/procs/at2-attention
AT2_PEER=$R/kernel/procs/at2-peer
AT2_HOME=$(realpath "$H") || return 1
AT2_MODEL='$AOS_HOME/lib/llm/fake-llm --model fake'
need at2-attention mkdir -p "$AT2_SRC/agent" || return 1
need at2-attention cp -a "$H/src/fsm-text/.exec" "$H/src/fsm-text/meta.json" "$AT2_SRC/" || return 1
need at2-attention cp -a "$H/src/fsm-text/agent/meta.json" "$AT2_SRC/agent/" || return 1
# Do not copy the source's mail_notify hook or its tools.
printf '%s\n' "$AT2_MODEL" > "$AT2_SRC/agent/llm" || return 1
need at2-attention test -x "$AT2_HOME/lib/llm/fake-llm" || return 1
for AT2_NAME in at2-attention at2-peer; do
  AT2_PATH=$R/kernel/procs/$AT2_NAME
  need "$AT2_NAME" aos req "$R" kernel exec --name "$AT2_NAME" --log log "$AT2_SRC" || return 1
  obj "$AT2_NAME" "$AT2_PATH" || return 1
  need "$AT2_NAME" waitfor 10 aos req "$AT2_PATH" agent status || return 1
  need "$AT2_NAME" bash -c '[ "$(aos req "$1" agent llm)" = "$2" ]' x "$AT2_PATH" "$AT2_MODEL" || return 1
  need "$AT2_NAME" aos req "$AT2_PATH" agent mail ls || return 1
done
need at2-attention aos req "$AT2_U" ext add attention || return 1
printf '%s\n' '{"butler":null}' > "$AT2_U/attention/conf.json" || return 1
need at2-attention waitfor 10 aos req "$AT2_U" attention status || return 1
need at2-attention bash -c 'x=$(aos req "$1" attention ls --state all -j) && [[ -z $x ]]' x "$AT2_U" || return 1
export AT2_U AT2_PEER AT2_HOME
