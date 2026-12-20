#!/usr/bin/env bash
# tree-webchat.sh: the webchat fixture builder (line decl-llm-1220): `webchat` (default conf) and `webchat-feat` (rm, model, effort, hook on), both started with no page and no browser.
wc_mk() { # NAME FEATURES-JSON: a source folder under $W, started as a proc, registered as object NAME
  local d="$W/wc-src-$1" id
  mkdir -p "$d/webchat"
  ln -s "$H/bin/aos-webchat" "$d/.exec"
  printf '{"port": 0, "features": %s}\n' "$2" > "$d/webchat/conf.json"
  id=$(aos req "$R" kernel exec --log "wc-$1.log" "$d") && obj "$1" "$R/kernel/procs/$id"
  waitfor 10 aos req "$R/kernel/procs/$id" webchat status
}
wc_mk webchat '[]'
wc_mk webchat-feat '["rm", "model", "effort", "hook"]'
need webchat sh -c 'aos req "$1" webchat status | head -n 1 | grep -qx offline' x "${OBJ[webchat]}"
for wc_f in rm model effort hook; do
  need webchat-feat sh -c 'aos req "$1" webchat features | cut -f1 | grep -qx "$2"' x "${OBJ[webchat-feat]}" "$wc_f"
done
