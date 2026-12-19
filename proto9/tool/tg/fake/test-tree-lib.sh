# test-tree-lib.sh: helpers of the tree test: letters sent and looked for, the copy rows, the tg proc restarted with another env file.
# Sourced by test-tree.sh (its variables and helpers set); not run alone.
# letters: mail FROM TO STATUS TITLE TEXT [--re n] ; box ROOT: rows as JSON ; nth ROOT ID: n of the letter with that id
mail() { local f=$1 t=$2 s=$3 ti=$4 te=$5; shift 5; echo "$te" | aos req "$f" agent mail send ${t:+--to "$t"} --status "$s" "$@" "$ti" | tail -1; }
box() { aos req "$1" agent mail ls -a -j; }
inbox_has() { box "$1" | python3 -c '
import sys, json
want = json.loads(sys.argv[1])
rows = [json.loads(l) for l in sys.stdin]
sys.exit(0 if any(all(r.get(k) == v or (k == "text" and v in (r.get("text") or "")) for k, v in want.items()) for r in rows) else 1)' "$2"; }
copy_n() { box "$B" | python3 -c '
import sys, json
print([json.loads(l)["n"] for l in sys.stdin if json.loads(l).get("title", "").startswith("#%s " % sys.argv[1])][-1])' "$1"; }
user_n() { box "$U" | python3 -c '
import sys, json
print([json.loads(l)["n"] for l in sys.stdin if json.loads(l).get("title") == sys.argv[1]][-1])' "$1"; }
copy_why() { python3 -c '
import sys, json
rows = [json.loads(l) for l in open(sys.argv[1])]
rows = [r for r in rows if r.get("orig") == int(sys.argv[2])]
sys.exit(0 if rows and str(rows[-1].get("why")) == sys.argv[3] else 1)' "$U/agent/mail_copy/copies.jsonl" "$1" "$2"; }

logged() { grep -qF -- "$1" "$ST/log"; }
tg_restart() {   # tg_restart ENVFILE: the proc stopped, the env file replaced, started again (the env file is read at start)
  aos req "$U" kernel kill tg > /dev/null; waitfor 10 test ! -e "$P/state"
  cp "$1" "$HOME/.config/aos/tg.env"; chmod 600 "$HOME/.config/aos/tg.env"
  aos req "$U" kernel start tg > /dev/null && waitfor 10 test -S "$P/.sock"; sleep 1
}
