"""Per-file facts for codemap: language, first sentence and top-level functions."""
import ast
import os
import re

SKIP_DIRS = {'__pycache__', '.git', 'node_modules'}
MAX_SIZE = 1 << 20
EXT = {'.py': 'py', '.sh': 'sh', '.bash': 'sh', '.lua': 'lua'}
DOC_EXT = {'.md', '.txt', '.rst'}
SHEBANG = {'python': 'py', 'sh': 'sh', 'bash': 'sh', 'zsh': 'sh', 'lua': 'lua'}
MARK = re.compile(r'^\s*(?:#+|//+|--+|/\*+|\*+|"""|\'\'\'|<!--|;+)\s*')
SH_FN = re.compile(r'^(?:function\s+([\w.:-]+)|([A-Za-z_][\w.:-]*)\s*\(\))')
LUA_FN = re.compile(r'^(?:local\s+)?function\s+([\w.:]+)')


def lang_of(path, head):
    lang = EXT.get(os.path.splitext(path)[1])
    if lang or not head.startswith('#!'):
        return lang
    words = re.split(r'[\s/]+', head.split('\n', 1)[0])
    for w in words:
        for key, val in SHEBANG.items():
            if w.startswith(key):
                return val
    return None


def clip(s, n=90):
    s = re.sub(r'\s+', ' ', s).strip(' -*>/')
    m = re.search(r'(?<=[.。!?])(?:\s|$)', s)
    if m and m.start() > 8:
        s = s[:m.start()]
    if len(s) > n or len(s.encode()) > 2 * n:
        s = s[:n]
        while len(s.encode()) > 2 * n:
            s = s[:-1]
        s = s.rsplit(' ', 1)[0] + '…' if ' ' in s[-20:] else s + '…'
    return s


def sentence(lines, doc):
    """First meaningful sentence: docs use the first text line, code needs a leading comment."""
    opened = False
    for line in lines[:25]:
        raw = line.strip()
        if not raw or raw.startswith('#!'):
            continue
        m = MARK.match(line)
        if not doc and not m and not opened:
            return ''
        text = MARK.sub('', line, count=1) if m else raw
        text = text.replace('-->', '').replace('*/', '').replace('"""', '')
        opened = raw in ('"""', "'''")
        if not re.search(r'\w', text) or re.search(r'-\*-|shellcheck|^vim:', text):
            continue
        return clip(text)
    return ''


def functions(text, lang):
    out = []
    if lang == 'py':
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            return out
        for n in tree.body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                out.append((n.name, n.lineno))
        return out
    rx = SH_FN if lang == 'sh' else LUA_FN
    for i, line in enumerate(text.split('\n'), 1):
        m = rx.match(line)
        if m:
            out.append(([g for g in m.groups() if g][0], i))
    return out


def info(path):
    """Return (size, sentence, funcs) for a text file, or None to skip it."""
    try:
        size = os.path.getsize(path)
        if size > MAX_SIZE or not os.path.isfile(path):
            return None
        with open(path, 'rb') as f:
            data = f.read()
    except OSError:
        return None
    if b'\0' in data[:2048]:
        return None
    text = data.decode('utf-8', 'replace')
    lang = lang_of(path, text[:200])
    doc = os.path.splitext(path)[1] in DOC_EXT
    sent = sentence(text.split('\n', 30)[:30], doc)
    return size, sent, (functions(text, lang) if lang else [])
