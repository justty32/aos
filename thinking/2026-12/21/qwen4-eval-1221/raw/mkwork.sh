#!/bin/sh
# mkwork.sh <dir>: fresh task folder for the agent tests (notes with TODO lines, a big file with one marker function).
d=$1; rm -rf "$d"; mkdir -p "$d/notes"
printf 'Meeting 12-01\nTODO: buy cables\nsome text\nTODO: call the vendor\n' > "$d/notes/a.txt"
printf 'nothing to do here\njust text\n' > "$d/notes/b.txt"
printf 'TODO: fix the printer\nother\n  TODO: not this one (indented)\nTODO: archive old mail\n' > "$d/notes/c.txt"
printf 'TODO: this is markdown, not txt\n' > "$d/notes/d.md"
python3 - "$d/big.py" <<'PY'
import sys
L = ['# big.py: generated test file', '']
for i in range(1, 800):
    L += [f'def helper_{i}(x):', f'    return x + {i}', '']
    if i == 666:
        L += ['def find_me_please(y):', '    return y * 42', '']
open(sys.argv[1], 'w').write('\n'.join(L) + '\n')
PY
printf '{"name": "svc", "port": 8080, "debug": false}\n' > "$d/config.json"
printf 'Service runs on port 8080.\nHealth check: http://localhost:8080/health\nDo not confuse it with 18080, the admin port.\n' > "$d/README.txt"
