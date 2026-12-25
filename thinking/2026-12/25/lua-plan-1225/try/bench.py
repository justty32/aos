# bench.py K py|aos|tiny OUT.json: ms per request, one process per call, 10 round-robin batches. K: a running scratch kernel; build the C client first (tiny.c)
import os, sys, time, json, statistics
D = os.path.dirname(os.path.abspath(__file__))
K = os.path.abspath(sys.argv[1]); S = K + '/.sock'
W = ['kernel', 'ls']
G = {
 'py': [('/bin/true', ['/bin/true'], 100),
        ('python3 -c pass', ['python3', '-c', 'pass'], 100),
        ('python3 -I -S -c pass', ['python3', '-I', '-S', '-c', 'pass'], 100)],
 'aos': [('aos req K kernel ls', ['aos', 'req', K] + W, 100),
         ('aos req K help', ['aos', 'req', K, 'help'], 100)],
 'tiny': [('/bin/true', ['/bin/true'], 100),
          ('C', [D + '/tiny', S] + W, 100),
          ('luajit ffi', ['luajit', D + '/tinyjit.lua', S] + W, 100),
          ('C help', [D + '/tiny', S, 'help'], 100),
          ('luajit -e ""', ['luajit', '-e', ''], 100)],
}
group, out = sys.argv[2], sys.argv[3]
env = dict(os.environ)
kpid = int(open(K + '/kernel/pid').read())
HZ = os.sysconf('SC_CLK_TCK')
def kcpu():
    f = open('/proc/%d/stat' % kpid).read().rsplit(') ', 1)[1].split()
    return (int(f[11]) + int(f[12])) / HZ
fa = [(os.POSIX_SPAWN_OPEN, 0, '/dev/null', os.O_RDONLY, 0), (os.POSIX_SPAWN_OPEN, 1, '/dev/null', os.O_WRONLY, 0)]
def batch(argv, n):
    u = s = 0.0; bad = 0
    k0 = kcpu(); t0 = time.perf_counter()
    for _ in range(n):
        p = os.posix_spawnp(argv[0], argv, env, file_actions=fa)
        _, st, r = os.wait4(p, 0)
        u += r.ru_utime; s += r.ru_stime; bad += st != 0
    w = (time.perf_counter() - t0) * 1000 / n
    return dict(wall=w, cpu=(u + s) * 1000 / n, kcpu=(kcpu() - k0) * 1000 / n, bad=bad, n=n)
for _, argv, _n in G[group]:
    batch(argv, 3)   # warm up
res = {name: [] for name, _, _ in G[group]}
start = time.time()
for i in range(10):
    for name, argv, n in G[group]:
        res[name].append(batch(argv, n))
    json.dump({'load': os.getloadavg(), 'rounds': i + 1, 'res': res}, open(out, 'w'))
    if time.time() - start > 500:
        break
print(group, 'rounds', i + 1, 'load', os.getloadavg(), time.strftime('%H:%M:%S'))
print('%-36s %5s %8s %8s %8s %8s %8s %4s' % ('case', 'n', 'wallMin', 'wallMed', 'cpuMin', 'cpuMed', 'kernCPU', 'bad'))
for name, _, _n in G[group]:
    b = res[name]
    print('%-36s %5d %8.3f %8.3f %8.3f %8.3f %8.3f %4d' % (name, sum(x['n'] for x in b), min(x['wall'] for x in b), statistics.median(x['wall'] for x in b),
          min(x['cpu'] for x in b), statistics.median(x['cpu'] for x in b), statistics.mean(x['kcpu'] for x in b), sum(x['bad'] for x in b)))
