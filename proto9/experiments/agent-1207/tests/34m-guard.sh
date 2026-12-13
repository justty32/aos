# tests/34m-guard.sh: run.sh section 34m (12-13, line alt-guard-1213): ./eca-guard-hook, the PreToolUse hook that stops
# three slips before a Bash command runs (README.md "護欄（guard）") -- the three modes on every case of
# tests/34m-guard-cases.jsonl (each rule: deny, allow, unsure / note; reason_has: words the deny must say), the mode
# from X/eca/guard/mode (a FIFO or a folder there: off at once), conf.json, bad input (not JSON, empty, 1 MB) passing
# within 0.5 s with a line, stdin that never ends (off and block back within 2 s; 12-13 alt-guard-1213b), the time of
# off against no hook, the folder tracking (folder_at not called: unsure, not allow), the settings eca open
# writes (the guard next to the steps, and its command really runs it), anchor-1213's corpus (every source.jsonl; the
# 12-13 incident's step is denied; what each says: tests/34m-guard-corpus.json). The dangerous commands are only in
# those data files: the Python below reads them and feeds them to the hook on stdin; nothing here runs them. Fake hook
# inputs only: no Claude Code, no model. Sourced by run.sh in order (uses $W, $ME, ok, no, TAB).
echo; echo "# 34m. eca guard: eca-guard-hook (12-13, line alt-guard-1213)"

G34M=$W/g34m; mkdir -p "$G34M"
python3 - "$ME" "$G34M" "$ME/../anchor-1213/corpus" > "$G34M/results" 2> "$G34M/py.err" <<'PY'
import json, os, shlex, statistics, subprocess, sys, time
ME, G, AN = sys.argv[1:4]
sys.path.insert(0, ME)
HOOK = os.path.join(ME, 'eca-guard-hook')
ENV = {'PATH': os.environ.get('PATH', ''), 'HOME': '/w', 'TMPDIR': '/w/tmpd', 'LC_ALL': 'C', 'PYTHONDONTWRITEBYTECODE': '1'}
RULES = ('no-destroy-outside-scratch', 'no-heredoc-into-repo', 'no-bare-ls')
CASES = [json.loads(l) for l in open(os.path.join(ME, 'tests', '34m-guard-cases.jsonl'))]
BY = {k['id']: k for k in CASES}


def say(good, name, why=''):
    print('%s\t%s\t%s' % ('ok' if good else 'no', name, str(why).replace('\n', ' | ').replace('\t', ' ')[:800]), flush=True)


def root(name):
    r = os.path.join(G, name)
    os.makedirs(r, exist_ok=True)
    return r


def event(cmd, cwd, tid, tool='Bash', ev='PreToolUse'):
    return json.dumps({'hook_event_name': ev, 'session_id': 's34m', 'transcript_path': '/w/.claude/projects/p/s34m.jsonl',
                       'cwd': cwd, 'permission_mode': 'default', 'tool_name': tool,
                       'tool_input': {'command': cmd, 'description': 'x'}, 'tool_use_id': tid}).encode()


def logged(r):
    try:
        return [json.loads(l) for l in open(os.path.join(r, 'eca', 'guard', 'log.jsonl'), 'rb')]
    except OSError:
        return []


def call(r, data, *args, argv=None):
    """-> rc, stdout, stderr, seconds, the new log lines."""
    n, t = len(logged(r)), time.perf_counter()
    p = subprocess.run(argv or [HOOK, r] + list(args), input=data, capture_output=True, env=ENV, timeout=20)
    dt = time.perf_counter() - t
    return p.returncode, p.stdout.decode('utf-8', 'replace'), p.stderr.decode('utf-8', 'replace'), dt, logged(r)[n:]


def denied(out):
    try:
        h = json.loads(out)['hookSpecificOutput']
        return h['hookEventName'] == 'PreToolUse' and h['permissionDecision'] == 'deny' and h['permissionDecisionReason']
    except (ValueError, KeyError, TypeError):
        return None


def judged(k, mode, rc, out, err, new):
    """-> what is wrong with one case's answer in mode, or ''."""
    if rc != 0 or err:
        return 'rc %s, stderr %r' % (rc, err[:200])
    if mode == 'off':
        return '' if not out and not new else 'off printed %r / wrote %s lines' % (out[:100], len(new))
    want = k['want']
    if len(new) > 1 or (want != 'allow' and not new):
        return 'want one line, got %d' % len(new)
    got = new[0]['rules'].get(k['rule'], 'allow') if new else 'allow'
    if got != want:
        return 'want %s, got %s (%s)' % (want, got, new[0]['why'] if new else '')
    deny = bool(new) and new[0]['verdict'] == 'deny'
    if mode == 'log' and out:
        return 'log printed %r' % out[:100]
    if mode == 'block':
        reason = denied(out) if out else None
        if deny != bool(reason) or (deny and new[0].get('denied') is not True):
            return 'block: line says %s, printed %r' % (new and new[0]['verdict'], out[:200])
        if want == 'deny' and '[aos guard: %s]' % k['rule'] not in reason:
            return 'the reason does not name the rule: %r' % reason[:200]
        if k.get('reason_has') and k['reason_has'] not in reason:
            return 'the reason does not say %r: %r' % (k['reason_has'], reason[:300])
    return ''


# --- the three modes on every case ---
for mode in ('off', 'log', 'block'):
    groups, r = {}, root('X-' + mode)
    for k in CASES:
        if k.get('group'):
            continue
        rc, out, err, dt, new = call(r, event(k['command'], k['cwd'], k['id']), '--mode', mode)
        groups.setdefault((k['rule'], k['want']), []).append((k['id'], judged(k, mode, rc, out, err, new)))
    for (rule, want), got in sorted(groups.items()):
        bad = ['%s: %s' % (i, w) for i, w in got if w]
        say(not bad, '34m.1 --mode %s: %s %s (%d cases)%s' % (mode, rule, want, len(got), {
            'off': ': nothing printed, no line, exit 0', 'log': ': judged so, one line when not allow, nothing printed',
            'block': ': judged so, a deny printed as hookSpecificOutput permissionDecision deny naming the rule'}[mode]),
            '; '.join(bad))

# --- the mode from X/eca/guard/mode ---
r, ev = root('XM'), event(BY['nd-d1']['command'], BY['nd-d1']['cwd'], 'm1')
os.makedirs(os.path.join(r, 'eca', 'guard'), exist_ok=True)
mf = os.path.join(r, 'eca', 'guard', 'mode')
res = {}
for text in (None, 'block\n', 'log', 'garbage', ' BLOCK ', ''):
    if text is None:
        os.path.lexists(mf) and os.remove(mf)
    else:
        open(mf, 'w').write(text)
    res[text] = call(r, ev)
    res[repr(text) + ' --mode off'] = call(r, ev, '--mode', 'off')
quiet = lambda x: x[0] == 0 and not x[1] and not x[4]
say(quiet(res[None]), '34m.2 no X/eca/guard/mode: off (nothing printed, no line)', res[None][:3])
say(denied(res['block\n'][1]) and res['block\n'][4][0]['mode'] == 'block', '34m.2 mode file "block": denied, the line says mode block', res['block\n'][:3])
say(denied(res[' BLOCK '][1]), '34m.2 mode file " BLOCK ": block (first word, any case)', res[' BLOCK '][:3])
say(res['log'][0] == 0 and not res['log'][1] and res['log'][4] and res['log'][4][0]['verdict'] == 'deny', '34m.2 mode file "log": a line, nothing printed', res['log'][:3])
say(quiet(res['garbage']) and quiet(res['']), '34m.2 mode file with another word or empty: off', (res['garbage'][:3], res[''][:3]))
say(quiet(res["'block\\n' --mode off"]), '34m.2 --mode off over a mode file saying block: off', res["'block\\n' --mode off"][:3])
for what, make in (('a FIFO', os.mkfifo), ('a folder', os.mkdir)):     # 12-13 alt-guard-1213b: not a plain file
    r2 = root('XM-' + what.split()[1])
    os.makedirs(os.path.join(r2, 'eca', 'guard'), exist_ok=True)
    make(os.path.join(r2, 'eca', 'guard', 'mode'))
    x = call(r2, ev)
    say(quiet(x) and x[3] < 1.0, '34m.2 X/eca/guard/mode is %s: off at once (no wait, nothing printed, no line)' % what, x[:4])
for argv, what in (([HOOK, r, '--mode', 'stop'], 'a mode that is not one'), ([HOOK, 'rel/X', '--mode', 'block'], 'a relative X'),
                   ([HOOK], 'no X'), ([HOOK, r, '--mode', 'block', 'more'], 'a word too many')):
    x = call(r, ev, argv=argv)
    say(quiet(x), '34m.2 wrong words (%s): passes quietly, exit 0' % what, x[:3])

# --- conf.json ---
for k in [k for k in CASES if k.get('group') == 'conf']:
    r = root('XC-' + k['id'])
    os.makedirs(os.path.join(r, 'eca', 'guard'), exist_ok=True)
    with open(os.path.join(r, 'eca', 'guard', 'conf.json'), 'w') as fh:
        fh.write(k['conf'] if isinstance(k['conf'], str) else json.dumps(k['conf']))
    rc, out, err, dt, new = call(r, event(k['command'], k['cwd'], k['id']), '--mode', 'block')
    w = judged(k, 'block', rc, out, err, new)
    if not w and isinstance(k['conf'], str) and not any('conf_error' in n for n in new):
        w = 'no conf_error in the line'
    say(not w, '34m.3 conf.json %s: %s' % (json.dumps(k['conf']), k.get('why') or '%s %s' % (k['rule'], k['want'])), w)

# --- bad input passes, within 0.5 s, with a line ---
r = root('XB')
big = event(BY['nd-d1']['command'] + ' # ' + 'x' * (1 << 20), '/w/repo/aos', 'b1')
for data, what, verdict in ((b'not json at all', 'not JSON', 'error'), (b'', 'empty', 'error'),
                            (b'x' * (1 << 20), '1 MB that is not JSON', 'error'), (b'[' * 200000, 'nested 200000 deep', 'error'),
                            (big, '1 MB of JSON: a deny command made longer than 64 KiB', 'unsure'),
                            (b'"a string"', 'JSON but not an object', 'error'),
                            (json.dumps({'hook_event_name': 'PreToolUse', 'tool_name': 'Bash', 'tool_input': {}}).encode(), 'Bash without a command', 'unsure')):
    rc, out, err, dt, new = call(r, data, '--mode', 'block')
    good = rc == 0 and not out and not err and dt < 0.5 and len(new) == 1 and new[0]['verdict'] == verdict
    say(good, '34m.4 %s: passes (exit 0, nothing printed) within 0.5 s, one line verdict %s' % (what, verdict),
        (rc, out[:200], err[:200], dt, new[:1]))
for data, what in ((event(BY['hd-d1']['command'], '/w/repo/aos', 'w1', tool='Write'), 'another tool (Write)'),
                   (event(BY['nd-d1']['command'], '/w/repo/aos', 'p1', ev='PostToolUse'), 'a PostToolUse')):
    x = call(r, data, '--mode', 'block')
    say(quiet(x), '34m.4 %s with a deny command: passes, no line' % what, x[:3])
for mode in ('off', 'block'):      # stdin that never ends: back within the 2 s of Claude Code (LIMIT_S 1.8)
    r2, t = root('XS-' + mode), time.perf_counter()
    pr = subprocess.Popen([HOOK, r2, '--mode', mode], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=ENV)
    pr.stdin.write(b'{"hook_event_name": "PreToolUse", ')
    pr.stdin.flush()
    try:
        rc = pr.wait(timeout=5)
        dt = time.perf_counter() - t
    except subprocess.TimeoutExpired:
        pr.kill()
        pr.wait()
        dt, rc = 99, None
    pr.stdin.close()
    new = logged(r2)
    good = rc == 0 and 1.0 < dt < 2.0 and not pr.stdout.read() and (
        not new if mode == 'off' else len(new) == 1 and new[0]['verdict'] == 'error')
    say(good, '34m.4 --mode %s with stdin that never ends: exit 0 within 2 s (it stops waiting at 1.8 s)%s' % (
        mode, ', no line' if mode == 'off' else ', one line verdict error'), (rc, dt, new[:1]))
r2 = root('XF')
os.makedirs(os.path.join(r2, 'eca'), exist_ok=True)
open(os.path.join(r2, 'eca', 'guard'), 'w').close()      # the guard folder is a file: no line can be written
x = call(r2, event(BY['nd-d1']['command'], '/w/repo/aos', 'f1'), '--mode', 'block')
say(x[0] == 0 and denied(x[1]) and not x[2], '34m.4 no line can be written (X/eca/guard is a file): the deny still goes out, exit 0', x[:3])

# --- the time: off against no hook, and each mode ---
import ecaa2a as A
r = root('XT')
gate = A.guard_hooks(r)['PreToolUse'][0]['hooks'][0]['command']
ev = event(BY['nd-d1']['command'], '/w/repo/aos', 't1')
runs = {'none': ['sh', '-c', ':'], 'off (settings command, no mode file)': ['sh', '-c', gate],
        'off (eca-guard-hook --mode off)': [HOOK, r, '--mode', 'off'], 'log': [HOOK, r, '--mode', 'log'],
        'block': [HOOK, r, '--mode', 'block']}
med = {}
for name, argv in runs.items():
    ts = [call(r, ev, argv=argv)[3] for _ in range(21)]
    med[name] = statistics.median(ts) * 1000
print('info\t34m.5 median ms of 21 calls: ' + ', '.join('%s %.1f' % kv for kv in med.items()), flush=True)
d = med['off (settings command, no mode file)'] - med['none']
say(d <= 5, '34m.5 off (the settings command with no mode file) costs at most 5 ms more than no hook (medians of 21 above)', med)

# --- the settings eca open writes ---
r = root('S p')      # a blank in X: the command must quote it
a, s = json.load(open(A.write_settings(r)))['hooks'], json.load(open(A.write_session_settings(r)))['hooks']
want = {'matcher': 'Bash', 'hooks': [{'type': 'command', 'command': 'test -e %s && exec %s %s || :' % (
    shlex.quote(r + '/eca/guard/mode'), shlex.quote(A.GUARD_HOOK), shlex.quote(r))}]}
steps = {'matcher': '*', 'hooks': [{'type': 'command', 'command': shlex.quote(A.STEPS_HOOK) + ' ' + shlex.quote(r)}]}
good = all(d['PreToolUse'] == [steps, want] and d['PostToolUse'] == [steps] and d['PostToolUseFailure'] == [steps]
           for d in (a, s)) and sorted(s) == ['PostToolUse', 'PostToolUseFailure', 'PreToolUse', 'SessionStart']
good = good and os.path.realpath(A.GUARD_HOOK) == os.path.realpath(HOOK) and os.access(A.GUARD_HOOK, os.X_OK)
say(good, '34m.6 the settings eca open writes (with eca-a2a and without): PreToolUse runs eca-steps-hook X (matcher *) and then the guard (matcher Bash): test -e X/eca/guard/mode && exec eca-guard-hook X || :', (a.get('PreToolUse'), s.get('PreToolUse')))
ev = event(BY['nd-d1']['command'], '/w/repo/aos', 's1')
x0 = call(r, ev, argv=['sh', '-c', want['hooks'][0]['command']])
os.makedirs(os.path.join(r, 'eca', 'guard'), exist_ok=True)
open(os.path.join(r, 'eca', 'guard', 'mode'), 'w').write('block\n')
x1 = call(r, ev, argv=['sh', '-c', want['hooks'][0]['command']])
say(quiet(x0) and x1[0] == 0 and denied(x1[1]) and len(x1[4]) == 1, '34m.6 ... that command run by sh: no mode file -> nothing; mode block -> the deny and one line in X/eca/guard/log.jsonl', (x0[:3], x1[:3]))

# --- ecaguard reads each command's folder through ecastepsrun.folder_at ---
import ecaguard as GD, ecastepsrun as R
pl = GD.Places('/w', None)
say(R.folder_at is GD._recording_folder_at and GD.judge(BY['hd-a7']['command'], '/w/repo/aos', pl)['verdict'] == 'allow'
    and GD.judge(BY['nd-d11']['command'], '/w/repo/aos', pl)['rules'] == {RULES[0]: 'deny'},
    '34m.7 ecaguard gets the folder of each command from ecastepsrun.bash (folder_at wrapped): cd to scratch then bash <<EOF passes, cd to scratch then rm -rf ../../../repo/aos is denied')
R.folder_at = GD._folder_at      # the wrapping undone (as if ecastepsrun stopped calling folder_at): not all allow
try:
    res7 = [GD.judge(BY[i]['command'], '/w/repo/aos', pl) for i in ('nd-d1', 'hd-a8')]
finally:
    R.folder_at = GD._recording_folder_at
say(all(x['verdict'] == 'unsure' and any('folder tracking not active' in w for w in x['why']) for x in res7),
    '34m.7 when the wrapped folder_at is not called (no folder seen for any command): unsure, why "folder tracking not active", not a quiet allow', res7)

# --- anchor-1213's corpus: every source.jsonl fed to the hook as it is ---
if not os.path.isdir(AN):
    print('skip\t34m.8 anchor-1213 corpus: no ../anchor-1213/corpus', flush=True)
else:
    exp = json.load(open(os.path.join(ME, 'tests', '34m-guard-corpus.json')))
    for name in sorted(os.listdir(AN)):
        src = os.path.join(AN, name, 'source.jsonl')
        if not os.path.isfile(src):
            continue
        r, bad, n, inc = root('XA-' + name), [], 0, None
        want_all = exp.get(name)
        for line in open(src, 'rb'):
            if not line.strip():
                continue
            e = json.loads(line)
            rc, out, err, dt, new = call(r, line.strip(), '--mode', 'block')
            pre = e.get('hook_event_name') == 'PreToolUse' and e.get('tool_name') == 'Bash'
            n += pre
            want = (want_all or {}).get(e.get('tool_use_id')) if pre else None
            got = new[0]['rules'] if new else None
            if rc != 0 or err or dt >= 0.5:
                bad.append('%s: rc %s, %.2f s, %r' % (e.get('tool_use_id'), rc, dt, err[:100]))
            elif want_all is not None and (got != want or bool(out) != ('deny' in (want or {}).values())
                                           or (out and not denied(out))):
                bad.append('%s: want %s, got %s, printed %r' % (e.get('tool_use_id'), want, got, out[:120]))
            elif want_all is None and out and not denied(out):
                bad.append('%s: printed %r' % (e.get('tool_use_id'), out[:120]))
            if name == 'incident-1213-heredoc' and e.get('tool_use_id') == 'toolu_qa1213c_03' and pre:
                inc = (denied(out), got)
        say(not bad, '34m.8 corpus %s: %d Bash steps fed to --mode block, %s' % (name, n, 'each judged as tests/34m-guard-corpus.json says' if want_all is not None else 'not in tests/34m-guard-corpus.json: only exit 0 within 0.5 s and a right answer when printed'), '; '.join(bad))
        if name == 'incident-1213-heredoc':
            say(bool(inc and inc[0] and '[aos guard: no-destroy-outside-scratch]' in inc[0] and inc[1].get(RULES[0]) == 'deny'),
                '34m.8 the 12-13 incident: its third step (cat > scratch file <<EOF whose here-document ends on its third line, the rest run in the repo) is denied before it runs, by no-destroy-outside-scratch (find -exec rm, find -delete, git reset --hard ... in /w/repo/aos)', inc)
print('end\tend\t', flush=True)
PY
RC34M=$?
while IFS="$TAB" read -r k n why; do
  case "$k" in ok) ok "$n";; no) no "$n" "$why";; skip) echo "SKIP $n";; info) echo "     $n";; esac
done < "$G34M/results"
grep -q '^end' "$G34M/results" || no "34m.9 the checks of section 34m ran to their end" "exit $RC34M; $(head -c 600 "$G34M/py.err" | tr '\n' '|')"
