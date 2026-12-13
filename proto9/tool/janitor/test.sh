#!/bin/sh
# test.sh: tests for patrol.py's redact() and for janitor-loop (mail failure is not "seen", no aos on PATH does not crash it, seen.json survives a restart); a fake patrol.py and a fake `aos` in a temp dir; nothing real is read, mailed or stopped.
HERE=$(cd "$(dirname "$0")" && pwd)
T=$(mktemp -d "${TMPDIR:-/tmp}/janitor-test.XXXXXX") || exit 1
trap 'rm -rf "$T"' EXIT
pass=0; fail=0
ok() { pass=$((pass+1)); echo "ok   $1"; }
no() { fail=$((fail+1)); echo "FAIL $1${2:+: $2}"; }

# ---------- 1. redact() ----------
cat > "$T/redact_test.py" <<'EOF'
import importlib.util, sys
spec = importlib.util.spec_from_file_location("patrol", sys.argv[1])
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)
bad = 0

def gone(name, secret, text=None):
    """the secret must not be in the output"""
    global bad
    out = p.redact(text if text is not None else "run " + secret + " now")
    if secret in out or "<redacted>" not in out:
        bad += 1
        print("FAIL redact %s: %r" % (name, out))
    else:
        print("ok   redact %s" % name)

def same(name, text):
    """a command that holds no secret stays as it is"""
    global bad
    out = p.redact(text)
    if out != text:
        bad += 1
        print("FAIL redact keeps %s: %r" % (name, out))
    else:
        print("ok   redact keeps %s" % name)

def eq(name, text, want):
    global bad
    out = p.redact(text)
    if out != want:
        bad += 1
        print("FAIL redact %s: %r (want %r)" % (name, out, want))
    else:
        print("ok   redact %s" % name)

gone("old shape: letters digits _ -", "sk-abcdefghijklmnopqrstuvwx")
gone("base64 with = padding", "aGVsbG8rd29ybGQvZm9vYmFyMTIzNDU2Nzg5MA==")
gone("base64 with + and /", "AbCd3fGh/IjKl9nOp+QrSt/UvWx0yZ")
gone("base64 with / only, mixed case", "dGVzdA/Zm9vYmFy/YmF6Y2F0")
gone("base64 starting with /", "/AbCd3fGh+IjKl9nOp/QrSt0UvWx0yZ=")
gone("JWT with dots", "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkw.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c")
gone("key with dots, parts under 20", "sk.live.abcdefghijk.lmnopqrstuvwxy")
gone("telegram token", "123456789:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw")
gone("telegram token, short secret part", "12345678:AAE_x-yz0123")
gone("telegram token inside a URL (bot id too)", "123456789:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw",
     "curl https://api.telegram.org/bot123456789:AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw/getMe")
gone("NAME=value", "abcDEF123+/xyzABC987654321", "env TOKEN=abcDEF123+/xyzABC987654321 sh x.sh")
gone("--opt=value", "abcDEF123xyzABC987654321qq", "tool --api-key=abcDEF123xyzABC987654321qq go")
gone("a long all-lowercase word", "abcdefghijklmnopqrstuvwxyz")
eq("NAME= is kept, the value goes", "TOKEN=abcDEF123+/xyzABC987654321", "TOKEN=<redacted>")
eq("a path loses only its long segment", "rm /home/u/aos9/scratch/x/abcdefghijklmnopqrstuvwxyz/run.sh",
   "rm /home/u/aos9/scratch/x/<redacted>/run.sh")
eq("a URL host and path stay readable", "curl https://example.com/a/b/c", "curl https://example.com/a/b/c")
same("an absolute repo path", "bash /home/lorkhan/repo/aos/proto9/tool/janitor/patrol.py --json")
same("a relative path", "sh proto9/tool/janitor/test.sh")
same("a dangerous command (the point of the report)", "find . -name x -delete; git reset --hard")
same("--opt=/path", "aos9-hire new --commit=/home/u/repo/aos --block normal")
same("a version and a time", "python3.12 -m pytest 12:30:45 v1.2.3")
same("an ordinary 19-char word", "abcdefghijklmnopqrs")
sys.exit(1 if bad else 0)
EOF
python3 "$T/redact_test.py" "$HERE/patrol.py" > "$T/redact.out" 2>&1; rc=$?
cat "$T/redact.out"
n_ok=$(grep -c '^ok ' "$T/redact.out"); n_bad=$(grep -c '^FAIL' "$T/redact.out")
pass=$((pass+n_ok)); fail=$((fail+n_bad))
[ $rc = 0 ] || [ $n_bad -gt 0 ] || no "redact test script ran" "rc=$rc"

# ---------- 2. janitor-loop ----------
# a copy of the loop next to a fake patrol.py (the loop runs patrol.py from its own folder); the fake prints $FAKE_FINDINGS
mkdir -p "$T/j" "$T/bin" "$T/empty"
cp "$HERE/janitor-loop" "$T/j/janitor-loop"
cat > "$T/j/patrol.py" <<'EOF'
import os, sys
sys.stdout.write(open(os.environ["FAKE_FINDINGS"]).read())
EOF
# fake aos: records each call, exits with the number in $T/aos.rc
cat > "$T/bin/aos" <<'EOF'
#!/bin/sh
echo "$*" >> "$(dirname "$0")/aos.calls"
cat > /dev/null
exit "$(cat "$(dirname "$0")/aos.rc")"
EOF
chmod +x "$T/bin/aos"
PY=$(command -v python3)
export FAKE_FINDINGS="$T/findings.json"
printf '[{"code":"danger-queued","pid":%s,"age":"9m00s","age_s":540,"cwd":"/home/x","ancestors":["claude"],"cmd":"rm -rf /x","detail":"rm-r"}]\n' "$$" > "$FAKE_FINDINGS"
runloop() {   # runloop <state> <PATH> ...: one round, to two windows
    st=$1; pth=$2
    PATH=$pth "$PY" "$T/j/janitor-loop" --from /f/main --to /w/procs/main --to /w/procs/alt --state "$st" --once
}
calls() { [ -f "$T/bin/aos.calls" ] && wc -l < "$T/bin/aos.calls" | tr -d ' ' || echo 0; }

# 2a. mailing fails: not "seen", tried again next round
echo 1 > "$T/bin/aos.rc"
runloop "$T/s1" "$T/bin:/usr/bin:/bin" > "$T/out1" 2>&1; rc=$?
[ $rc = 0 ] && ok "loop: mail failure, loop still exits 0" || no "loop: mail failure, loop still exits 0" "rc=$rc $(cat "$T/out1")"
[ ! -s "$T/s1/seen.json" ] && ok "loop: failed mail is not written as seen" || no "loop: failed mail is not written as seen" "$(cat "$T/s1/seen.json")"
grep -q "will be tried again" "$T/s1/log" && ok "loop: the log says it will try again" || no "loop: the log says it will try again" "$(cat "$T/s1/log")"
c1=$(calls)
echo 0 > "$T/bin/aos.rc"
runloop "$T/s1" "$T/bin:/usr/bin:/bin" > /dev/null 2>&1
c2=$(calls)
[ $((c2 - c1)) = 2 ] && ok "loop: next round mails it again (once per window)" || no "loop: next round mails it again" "calls $c1 -> $c2"
"$PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); sys.exit(not (len(d)==1 and next(iter(d)).startswith("danger-queued:")))' "$T/s1/seen.json" \
    && ok "loop: after a sent mail seen.json holds the key" || no "loop: seen.json holds the key" "$(cat "$T/s1/seen.json" 2>&1)"

# 2b. restart: what is in seen.json is not mailed again
c3=$(calls)
runloop "$T/s1" "$T/bin:/usr/bin:/bin" > /dev/null 2>&1
[ "$(calls)" = "$c3" ] && ok "loop: a restart does not mail a seen finding again" || no "loop: a restart mails again" "calls $c3 -> $(calls)"
# ... but a --remind of 0 makes it due again (the reminder path still works)
PATH="$T/bin:/usr/bin:/bin" "$PY" "$T/j/janitor-loop" --from /f/main --to /w/procs/main --state "$T/s1" --once --remind 0 > /dev/null 2>&1
[ "$(calls)" = "$((c3 + 1))" ] && ok "loop: --remind 0 mails it again" || no "loop: --remind 0 mails it again" "calls $c3 -> $(calls)"

# 2c. a broken seen.json is ignored, not a crash
mkdir -p "$T/s2"; echo 'not json' > "$T/s2/seen.json"
runloop "$T/s2" "$T/bin:/usr/bin:/bin" > "$T/out2" 2>&1; rc=$?
[ $rc = 0 ] && ok "loop: a broken seen.json does not crash it" || no "loop: a broken seen.json does not crash it" "rc=$rc $(cat "$T/out2")"

# 2d. no aos on PATH: no crash, one line in the log, not seen
runloop "$T/s3" "$T/empty" > "$T/out3" 2>&1; rc=$?
[ $rc = 0 ] && ok "loop: no aos on PATH, exits 0 (no traceback)" || no "loop: no aos on PATH, exits 0" "rc=$rc $(cat "$T/out3")"
grep -q Traceback "$T/out3" && no "loop: no traceback on stderr" "$(cat "$T/out3")" || ok "loop: no traceback on stderr"
grep -q "FAILED FileNotFoundError" "$T/s3/log" && ok "loop: the log names the missing aos" || no "loop: the log names the missing aos" "$(cat "$T/s3/log")"
[ ! -s "$T/s3/seen.json" ] && ok "loop: nothing is seen when aos is missing" || no "loop: nothing is seen when aos is missing"

echo "passed $pass, failed $fail"
[ $fail = 0 ]
