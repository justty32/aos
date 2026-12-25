#!/usr/bin/env python3
# Rule checks for end-check: each returns a list of (path, line-or-None, reason) problems; the CLI lives in end-check.
import os
import subprocess
import sys

CODE_EXT = {'.py', '.sh', '.lua', '.c', '.cc', '.cpp', '.h', '.hpp'}
SKIP_FIRST = {'.json', '.decl', '.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg', '.ico', '.pdf'}
# 他 12-20：「檔案大小上限這塊不能退讓，要給人類看的東西必須嚴格遵守這樣，如果是人類不看的，那可以放寬到三倍。」
# Code and English docs are read by agents (3x); what people read stays firm.
CODE_LINES, CODE_BYTES = 900, 24576
MAX_LINE = 200
PEOPLE = (4096, 8192)        # (README, other .md) for documents people read
AGENTS = (12288, 24576)      # same, English docs for agents
SPEC = 'proto9/spec/'
PEOPLE_PATHS = ('thinking/', SPEC, 'proto9/install/handbook/')
AGENTS_CHECK = 'AGENTS/tools/agent/agents-check/.exec'      # the one that measures AGENTS/ and AGENTS.md
WS = 'AGENTS/ws'
WS_FILES = ('README.md', 'now.md', 'map.md')


def in_agents(p):
    return p.startswith('AGENTS/') or p == 'AGENTS.md'


def check_agents(root, files):
    """The lines of agents-check as problems, when one of files is under AGENTS/ or is AGENTS.md."""
    if not any(in_agents(p) for p in files):
        return []
    exe = os.path.join(root, AGENTS_CHECK)
    if not os.path.isfile(exe):
        return [(AGENTS_CHECK, None, 'agents-check not found')]
    r = subprocess.run([exe], cwd=root, capture_output=True)
    if r.returncode == 0:
        return []
    out = []
    for ln in r.stdout.decode('utf-8', 'replace').splitlines():
        p, sep, why = ln.partition(': ')
        if ln.strip() and not ln.startswith('註'):       # a note: a known exception
            out.append((p, None, why) if sep else ('agents-check', None, ln))
    err = r.stderr.decode('utf-8', 'replace').strip().splitlines()
    return out or [(AGENTS_CHECK, None, 'exit %d: %s' % (r.returncode, err[-1] if err else 'no output'))]


def in_spec(p):
    return p.startswith(SPEC)


def read(root, p):
    try:
        with open(os.path.join(root, p), 'rb') as f:
            return f.read()
    except OSError:
        return None


def is_code(root, p, data):
    base = os.path.basename(p)
    ext = os.path.splitext(base)[1]
    if ext in CODE_EXT or base.endswith('.exec'):
        return True
    return ext == '' and data.startswith(b'#!') and os.access(os.path.join(root, p), os.X_OK)


def check_code(root, files):
    out = []
    for p in files:
        data = read(root, p)
        if data is None or in_agents(p) or not is_code(root, p, data):
            continue
        lines = data.decode('utf-8', 'replace').split('\n')
        if lines and lines[-1] == '':
            lines.pop()
        if len(lines) > CODE_LINES or len(data) > CODE_BYTES:
            out.append((p, None, 'code file too big: %d lines (max %d), %d bytes (max %d)'
                        % (len(lines), CODE_LINES, len(data), CODE_BYTES)))
        long_ = [(i + 1, len(s)) for i, s in enumerate(lines) if len(s) > MAX_LINE]
        for n, c in long_[:3]:
            out.append((p, n, 'line is %d chars (max %d)' % (c, MAX_LINE)))
        if len(long_) > 3:
            out.append((p, None, '+%d more long lines' % (len(long_) - 3)))
    return out


def is_chinese(text):
    cjk = sum(1 for c in text if '\u3400' <= c <= '\u9fff' or '\u3000' <= c <= '\u303f' or '\uff00' <= c <= '\uffef')
    letters = sum(1 for c in text if 'A' <= c <= 'Z' or 'a' <= c <= 'z')
    return cjk > 0 and cjk * 5 >= letters


def md_cap(p, data):
    """(cap, who) for a .md at repo-relative path p with bytes data."""
    people = p.startswith(PEOPLE_PATHS) or '/thinking/' in p or is_chinese(data.decode('utf-8', 'replace'))
    # thinking/ READMEs (line, day index, month index) are ordinary pages, 8 KB (user 12-20)
    readme = os.path.basename(p).lower() == 'readme.md' and not (p.startswith('thinking/') or '/thinking/' in p)
    caps, who = (PEOPLE, 'read by people') if people else (AGENTS, 'English, for agents')
    return caps[0 if readme else 1], who


def check_md(root, files):
    out = []
    for p in files:
        if not p.endswith('.md'):
            continue
        if in_agents(p):
            continue            # agents-check owns these
        data = read(root, p) if os.path.isfile(os.path.join(root, p)) else None
        if data is None:
            continue
        cap, who = md_cap(p, data)
        if len(data) > cap:
            out.append((p, None, 'markdown is %d bytes (max %d, %s)' % (len(data), cap, who)))
    return out


def check_first_line(root, added):
    out = []
    for p in added:
        data = read(root, p)
        if data is None or os.path.splitext(p)[1].lower() in SKIP_FIRST or b'\0' in data[:1024]:
            continue
        lines = data.decode('utf-8', 'replace').split('\n')
        if lines[0].startswith('#!'):
            lines = lines[1:]
        if not lines or not lines[0].strip():
            out.append((p, None, 'first line is empty (one sentence saying what the file is)'))
    return out


def check_readmes(root, entries):
    out, seen = [], set()
    for st, p in entries:
        d, name = os.path.dirname(p), os.path.basename(p)
        if st not in 'AD' or in_spec(p) or name.lower() == 'readme.md':
            continue
        folder = os.path.join(root, d)
        rd = next((n for n in ('README.md', 'readme.md') if os.path.isfile(os.path.join(folder, n))), None)
        if rd is None:
            continue
        text = (read(root, os.path.join(d, rd)) or b'').decode('utf-8', 'replace')
        sibs = [n for n in os.listdir(folder)
                if n != name and n.lower() != 'readme.md' and os.path.isfile(os.path.join(folder, n))]
        if sum(1 for n in sibs if n in text) < 2 or (rd, name) in seen:
            continue
        seen.add((rd, name))
        rp = os.path.join(d, rd)
        if st == 'A' and name not in text:
            out.append((rp, None, 'does not list %s' % name))
        elif st == 'D' and name in text:
            out.append((rp, None, 'still lists deleted %s' % name))
    return out


def check_ws(root):
    out, base = [], os.path.join(root, WS)
    if not os.path.isdir(base):
        return out
    for w in sorted(os.listdir(base)):
        d = os.path.join(base, w)
        if not os.path.isdir(d):
            continue
        rel = WS + '/' + w
        names = set(os.listdir(d))
        for n in sorted(names - set(WS_FILES)):
            out.append((rel + '/' + n, None, 'not allowed in a workstation (only README.md, now.md, map.md)'))
        for n in WS_FILES:
            if n not in names:
                out.append((rel + '/' + n, None, 'missing'))
    return out
