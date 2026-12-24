# peerexpose.py: the agents of this machine a port shows: "expose" in its conf.json, a list of agent roots, and the words `expose ls | add | rm` that edit it.
""""Agents shown" in aos-spec/other/peer. An entry is one agent's root on this machine, an absolute path; nothing below it
is meant with it, and the tree is never searched. A port carries letters of the agents in its own list only. The hub
holds one list a machine, so what a sync publishes is what this port and the others on the same hub show together.
The agents of those ports are always shown: a failure letter or a report sent as a port needs somewhere to be answered."""
import json
import os

import peeraddr
import peerconf
import peerfile


def _plain(path):
    return ''.join(c if c.isprintable() else ' ' for c in path)


def why_not(root, path):
    """-> '' when an agent with a mailbox is at the agent root path now, else the English why it is not published."""
    if peeraddr.rel_of(root, path) is None:
        return f'not an agent root under {root}'
    if not os.path.isdir(path):
        return 'nobody is at that address'
    return '' if os.path.isdir(os.path.join(path, 'agent', 'mail', 'door', 'spool')) else 'no mailbox there (not an agent)'


def _other(conf, folder):
    """-> (the "expose" of the port whose program folder is `folder`, ''), (None, '') when it is no port or not on this
    hub, or (None, the English why) when that cannot be told."""
    p = os.path.join(folder, 'conf.json')
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
    except (FileNotFoundError, NotADirectoryError):
        return None, ''
    except OSError as e:
        return None, f'{p} cannot be read ({e.strerror})'
    except (ValueError, RecursionError) as e:
        return None, f'{p} is not JSON ({type(e).__name__})'
    if not isinstance(d, dict):
        return None, f'{p} is not a JSON object'
    theirs = (d.get('self'), d.get('root'), d.get('repo'), d.get('branch', peerconf.BRANCH))
    if theirs != (conf.me, conf.root, conf.repo, conf.branch):
        return None, ''
    why = peerconf.why_bad(d)
    return (None, f'{p}: {why}') if why else (d.get('expose', []), '')


class Exposed:
    """What the port conf shows, looked at once. skipped: its entries that are not published now, each "<path> (<why>)".
    listed: the sorted paths from the root this machine's list is to have, or None when `wrong` is not '': the English
    why the settings of another port cannot be used."""

    def __init__(self, conf):
        self.wrong = ''
        self._own = {peeraddr.rel_of(conf.root, p) for p in conf.expose} - {None}
        self.skipped = [f'{_plain(p)} ({why})' for p, why in ((p, why_not(conf.root, p)) for p in conf.expose) if why]
        shown, nodes = list(conf.expose), [conf.node]
        try:
            names = sorted(os.listdir(conf.peers))
        except (FileNotFoundError, NotADirectoryError):
            names = []
        except OSError as e:
            names, self.wrong = [], f'{conf.peers} cannot be listed ({e.strerror})'
        for n in names:
            folder = os.path.join(conf.peers, n, 'peer')
            if not peeraddr.name_ok(n) or os.path.realpath(folder) == os.path.realpath(conf.dir):
                continue
            theirs, why = _other(conf, folder)
            self.wrong = self.wrong or why
            if theirs is not None:
                shown += theirs
                nodes.append(os.path.dirname(folder))
        root = os.path.realpath(conf.root)
        self._ports = {peeraddr.rel_of(root, os.path.realpath(n)) for n in nodes} - {None}
        shown += [peeraddr.real_of(conf.root, rel) for rel in self._ports]
        self.listed = None if self.wrong else sorted({peeraddr.rel_of(conf.root, p) for p in shown
                                                      if not why_not(conf.root, p)})

    def carries(self, rel):
        """Whether this port carries letters to and from the agent at rel (a path from the root)."""
        return rel in self._own or rel in self._ports


def words(conf, argv):
    """`expose ls`, `expose add <root>`, `expose rm <root>` (argv: the words after "expose"). -> (exit code, lines). add and
    rm change "expose" in conf.json and nothing else; the next sync publishes it."""
    if argv == ['ls']:
        return 0, [f'{_plain(p)}\t{why_not(conf.root, p) or "shown"}' for p in conf.expose]
    if len(argv) != 2 or argv[0] not in ('add', 'rm') or argv[1][:1] in ('', '-'):
        return 2, ['error: usage: expose ls | expose add <agent root> | expose rm <agent root>']
    p = conf.path('conf.json')
    who = argv[1] if argv[1] in conf.expose else os.path.abspath(argv[1])
    if argv[0] == 'add':
        if peeraddr.rel_of(conf.root, who) is None:
            return 2, [f'error: {who} is not an agent root under {conf.root} (<root>/kernel/procs/<name>, and so on); nothing changed']
        if who in conf.expose:
            return 0, [f'{who} is in "expose" of {p} already']
        new, why = conf.expose + [who], why_not(conf.root, who)
        said = f'added {who} to "expose" of {p}; the next sync publishes it' + (f' if it can (now: {why})' if why else '')
    else:
        if who not in conf.expose:
            return 1, [f'error: {who} is not in "expose" of {p}; nothing changed']
        new = [x for x in conf.expose if x != who]
        said = f'took {who} out of "expose" of {p}; the next sync takes it off the list, unless another port on this hub shows it'
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
        peerfile.write_json(p, dict(d, expose=new))
    except (OSError, ValueError) as e:
        return 1, [f'error: cannot change {p} ({e}); nothing changed']
    return 0, [said]
