#!/bin/bash
# old-targets.sh (read only): before replacing ~/aos9 (U5), list each proc's llm, tool, hook and timer targets; a proc root (a folder with .sock) or a .sock file is marked "re-register as aos req".
for d in ~/aos9/run/main/kernel/procs/*/agent; do python3 - "$d" <<'PY'
import json, os, stat, sys
d = sys.argv[1]
def load(p):
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return {}
s, t = load(d + '/save.json'), load(d + '/timer/list.json')
ts = [('llm', (s.get('llm') or [''])[0])]
ts += [('tool ' + k, v) for k, v in (s.get('tools') or {}).items()]
ts += [('hook %s %s' % (e, n), h.get('target', '')) for e, hs in (s.get('hooks') or {}).items() for n, h in hs.items()]
ts += [('timer ' + str(x.get('name', x.get('id', ''))), x.get('target', '')) for x in (t.get('timers') or [])]
for what, p in ts:
    sock = os.path.isdir(p) and os.path.exists(p + '/.sock') or os.path.exists(p) and stat.S_ISSOCK(os.stat(p).st_mode)
    print('%s  %s: %s%s' % (d, what, p, '   <- re-register as aos req' if sock else ''))
PY
done
