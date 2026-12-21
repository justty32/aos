# run.py <variant> <task> [goal]: run one agent test in the scratch tree (inside `scratch run`), check the result, append a row to runs/results.jsonl.
import json, os, subprocess, sys, time
S = '/tmp/claude-1000/s/950370115448/scratchpad'; E = '/home/guanyu/aos/scratch/qwen4-eval-1221/env'
TASKS = {
 'todo': "In the folder notes, read every .txt file. Collect each line that starts with 'TODO:' (at the very start of the line). Write them to todo.md as a "
         "markdown bullet list sorted alphabetically, without the 'TODO:' prefix, each followed by the source file name in parentheses, like '- buy milk "
         "(x.txt)'. Then reply with how many you found.",
 'line': "Find the line number where 'def find_me_please' is defined in big.py, and write only that number to line.txt. Then reply with the number.",
 'edit': "Change the service port from 8080 to 9090 in config.json and in README.txt (only the service port: the admin port stays as it is). Also set debug to "
         "true in config.json. Keep everything else in both files the same.",
}
BASE = {'notes', 'big.py', 'config.json', 'README.txt'}
def check(task, w):
    p = lambda f: os.path.join(w, f)
    if task == 'todo':
        want = '- archive old mail (c.txt)\n- buy cables (a.txt)\n- call the vendor (a.txt)\n- fix the printer (c.txt)'
        return os.path.exists(p('todo.md')) and open(p('todo.md')).read().strip() == want, {'todo.md'}
    if task == 'line':
        return os.path.exists(p('line.txt')) and open(p('line.txt')).read().strip() == '2001', {'line.txt'}
    if task == 'edit':
        try:
            ok = json.load(open(p('config.json'))) == {'name': 'svc', 'port': 9090, 'debug': True}
        except Exception:
            ok = False
        r = open(p('README.txt')).read()
        ok = ok and r == 'Service runs on port 9090.\nHealth check: http://localhost:9090/health\nDo not confuse it with 18080, the admin port.\n'
        return ok, set()
def aos(*a, stdin=subprocess.DEVNULL):
    return subprocess.run(['aos', 'req', *a], stdin=stdin, capture_output=True, text=True)
def main():
    v, task = sys.argv[1], sys.argv[2]; goal = 'goal' in sys.argv[3:]; cat = os.environ.get('CAT')
    n = f'{v}-{task}' + ('-g' if goal else '') + (f'-c{cat}' if cat else ''); w = f'{E}/work/{n}'; X = f'{E}/r/kernel/procs/{n}'
    subprocess.run([f'{S}/bin/mkwork.sh', w], check=True)
    aos(f'{E}/r', 'kernel', 'rm', '--kill', n)
    tap = f'{S}/taps/{v}.jsonl'
    off = sum(1 for _ in open(tap)) if os.path.exists(tap) else 0
    r = aos(f'{E}/r', 'kernel', 'exec', '--cwd', w, '--name', n, f'{S}/src/{v}')
    if r.returncode: sys.exit('exec failed: ' + r.stdout + r.stderr)
    if cat:
        open(f'{X}/agent/compact_at', 'w').write(cat + '\n')
    t0 = time.time()
    if goal:
        aos(X, 'agent', 'goal', 'set', TASKS[task])
        a = aos(X, 'agent', 'ask', '-t', '1500', TASKS[task])
        while time.time() - t0 < 1500:      # the goal may run more rounds after the ask returns
            g = aos(X, 'agent', 'goal').stdout; st = aos(X, 'agent', 'status').stdout
            if ('status: active' not in g and 'idle' in st) or not g.strip():
                break
            time.sleep(5)
        gstate = aos(X, 'agent', 'goal').stdout.strip()[:300]
    else:
        a = aos(X, 'agent', 'ask', '-t', '1500', TASKS[task]); gstate = ''
    sec = round(time.time() - t0)
    ok, wanted = check(task, w)
    extra = sorted(set(os.listdir(w)) - BASE - wanted)
    calls = [json.loads(l) for l in list(open(tap))[off:]]
    reads_after_write = 0; wrote = set(); maxb = []
    for c in calls:
        for k in c['rep'].get('calls') or []:
            if k['name'] == 'write_file': wrote.add(k['args'].get('path'))
            if k['name'] == 'read_file':
                maxb.append(k['args'].get('max_bytes'))
                if k['args'].get('path') in wrote: reads_after_write += 1
    ans = a.stdout.strip()
    row = {'run': n, 'ok': ok, 'sec': sec, 'llm_calls': len(calls), 'max_in': max([c['rep'].get('usage', {}).get('in', 0) for c in calls] or [0]),
           'sum_out': sum(c['rep'].get('usage', {}).get('out', 0) for c in calls), 'sys_chars': calls[0]['system_chars'] if calls else None,
           'tool_count': len(calls[0]['tools']) if calls else None, 'in0': calls[0]['rep'].get('usage', {}).get('in') if calls else None,
           'extra_files': extra, 'reread_written': reads_after_write, 'done_line': ans.startswith('DONE:'), 'read_max_bytes': maxb,
           'llm_fail': sum(1 for c in calls if c['rc']), 'goal': gstate, 'answer': ans[:600], 'xlog': open(f'{X}/log').read()[-1500:] if os.path.exists(f'{X}/log') else ''}
    open(f'{S}/runs/results.jsonl', 'a').write(json.dumps(row, ensure_ascii=False) + '\n')
    aos(f'{E}/r', 'kernel', 'kill', n)
    print(json.dumps({k: row[k] for k in row if k != 'answer'}, ensure_ascii=False)); print('ANSWER:', ans[:300])
main()
