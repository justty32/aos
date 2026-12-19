# butlersrc.py: what butler-src does: the butler's system text, its tools, the source folder made in a scratch name and renamed into place.
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
SYSTEM = ('butler-system.md', 'butler-system-hands.md')      # the system text, in this order, joined as they are
EXTRA_TOOLS = ('line_connect', 'shell')
HOOKS = (('llm', 'compact_auto', 'lib/agent/compact/compact_auto'),
         ('new_mail', 'mail_notify', 'lib/agent/mail/mail_notify'))


class Fail(Exception):
    pass


def repo_of():
    """The repo holding this program (the folder with proto9/tool/base), or None when it runs from an install."""
    d = HERE
    while d != '/':
        if os.path.isdir(os.path.join(d, 'proto9', 'tool', 'base')):
            return d
        d = os.path.dirname(d)
    return None


def dest_free(dest):
    """'' when dest can be made (not there, or an empty folder), else why not."""
    if not os.path.lexists(dest):
        return '' if os.path.isdir(os.path.dirname(dest)) else f'{os.path.dirname(dest)} is not a folder'
    if os.path.islink(dest) or not os.path.isdir(dest):
        return f'{dest} is there and is not a folder'
    if os.listdir(dest):
        return f'{dest} is not empty; give a new folder (or empty it yourself)'
    return ''


def tool_sources(home, repo):
    """[(name, absolute target, from_home)] for the base tools of home plus EXTRA_TOOLS."""
    base = os.path.join(home, 'tool', 'base')
    names = sorted(n for n in os.listdir(base) if os.path.isdir(os.path.join(base, n)))
    for n in EXTRA_TOOLS:
        if n not in names:
            names.append(n)
    out = []
    for n in names:
        h = os.path.join(base, n)
        if os.path.isfile(os.path.join(h, 'tooldef.json')):
            out.append((n, h, True))
            continue
        r = os.path.join(repo, 'proto9', 'tool', 'base', n) if repo else None
        if r and os.path.isfile(os.path.join(r, 'tooldef.json')):
            out.append((n, r, False))
            continue
        raise Fail(f'tool {n}: neither {h} nor ' + (r or '<repo>/proto9/tool/base/' + n) + ' has a tooldef.json')
    return out


def system_text(user):
    """SYSTEM joined, {user} filled: the one way both butler-src and tg-up check make it."""
    text = ''
    for name in SYSTEM:
        with open(os.path.join(HERE, name), encoding='utf-8') as f:
            text += f.read()
    return text.replace('{user}', user)


def write(path, text):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def make(a, tmp, tools):
    """Fill tmp (a new folder whose name is the dest's name) with the butler source."""
    tpl = a.template
    if os.path.basename(os.path.realpath(os.path.join(tpl, '.exec'))) != 'agent-src':
        raise Fail(f'--from {tpl}: its .exec does not lead to agent-src (not an agent source folder)')
    os.symlink(os.path.join(a.home, 'lib', 'agent', 'agent-src'), os.path.join(tmp, '.exec'))
    os.mkdir(os.path.join(tmp, 'agent'))
    for rel in ('meta.json', 'agent/meta.json'):
        shutil.copyfile(os.path.join(tpl, rel), os.path.join(tmp, rel))
    me = os.path.join(a.user, 'kernel', 'procs', a.name)
    llm = a.llm or (f'$AOS_HOME/bin/aos req {a.llm_proxy} llm call --model {a.model} --effort {a.effort} --from {me}')
    write(os.path.join(tmp, 'agent', 'llm'), llm + '\n')
    write(os.path.join(tmp, 'agent', 'system.md'), system_text(a.user))
    write(os.path.join(tmp, 'agent', 'compact_at'), a.compact_at + '\n')
    for event, name, rel in HOOKS:
        target = os.path.join(a.home, rel)
        if not os.path.isfile(target):
            raise Fail(f'hook program {target} is not there')
        d = os.path.join(tmp, 'agent', 'hooks', event, 'notify')
        os.makedirs(d)
        os.symlink(target, os.path.join(d, name))
    os.mkdir(os.path.join(tmp, 'agent', 'tools'))
    for n, target, _ in tools:
        os.symlink(target, os.path.join(tmp, 'agent', 'tools', n))


def decl(repo, home, folder):
    ds = os.path.join(repo, 'proto9', 'install', 'decl-src') if repo else None
    if not ds or not os.path.isfile(ds):
        raise Fail('decl-src not found (run butler-src from the repo: <repo>/proto9/install/decl-src writes .decl)')
    r = subprocess.run([sys.executable, '-B', ds, home, folder], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True)
    if r.returncode != 0:
        raise Fail('decl-src failed: ' + r.stdout.strip())
