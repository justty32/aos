# peerserve.py: which agents of this machine the port's hub is to have: "include" and "exclude" of conf.json, of this port and of the others on its hub.
""""Agents left out" in aos-spec/other/peer. An entry of either list is a path from this machine's root and means that
agent and everything below it ("" is the root: all). A port leaves an agent out when it is under an "exclude" entry, or
there is an "include" list and it is under none of it. The hub holds one list a machine, so what any port of this machine
on this hub leaves out, all of them leave out. The agents of those ports are never left out: a failure letter or a report
sent as a port needs somewhere to be answered. load() raises peerconf.ConfError when that cannot be worked out."""
import json
import os

import peeraddr
import peerconf

CLOSED = ': this port may share its hub, so nothing is sent or published until it is right'


def _under(rel, entry):
    return entry == '' or rel == entry or rel.startswith(entry + '/')


class Served:
    """rules: [(a conf.json, its include list or None, its exclude list)], this port's first. ports: the paths from the
    root of the agents of the ports those are of."""

    def __init__(self, rules, ports):
        self.rules, self.ports = rules, ports

    def left_out(self, rel):
        """-> '' when the agent at rel is not left out, else the English naming the key and the file that leave it out."""
        if rel in self.ports:
            return ''
        for path, _, exclude in self.rules:
            if any(_under(rel, e) for e in exclude):
                return f'"exclude" in {path}'
        for path, include, _ in self.rules:
            if include is not None and not any(_under(rel, e) for e in include):
                return f'"include" in {path}'
        return ''

    def shown(self, agents):
        return [a for a in agents if not self.left_out(a)]


def _sibling(conf, folder):
    """-> the rule of the port whose program folder is `folder`, or None when it is none or does not count: another
    hub, another "self" or "root". Raises ConfError when that cannot be told, or it counts and its lists are wrong."""
    p = os.path.join(folder, 'conf.json')
    try:
        with open(p, encoding='utf-8') as f:
            d = json.load(f)
    except (FileNotFoundError, NotADirectoryError):
        return None
    except OSError as e:
        raise peerconf.ConfError(f'{p} cannot be read ({e.strerror}){CLOSED}')
    except (ValueError, RecursionError) as e:
        raise peerconf.ConfError(f'{p} is not JSON ({type(e).__name__}){CLOSED}')
    if not isinstance(d, dict):
        raise peerconf.ConfError(f'{p} is not a JSON object{CLOSED}')
    theirs = (d.get('self'), d.get('root'), d.get('repo'), d.get('branch', peerconf.BRANCH))
    if theirs != (conf.me, conf.root, conf.repo, conf.branch):
        return None
    why = peerconf.why_bad(d)
    if why:
        raise peerconf.ConfError(f'{p}: {why}{CLOSED}')
    return p, d.get('include'), d.get('exclude', [])


def load(conf):
    """-> Served of the port conf: its own lists and those of every port in conf.peers on the same hub. Raises
    peerconf.ConfError (fail closed)."""
    rules = [(conf.path('conf.json'), conf.include, conf.exclude)]
    nodes = [conf.node]
    try:
        names = sorted(os.listdir(conf.peers))
    except (FileNotFoundError, NotADirectoryError):
        names = []
    except OSError as e:
        raise peerconf.ConfError(f'{conf.peers} cannot be listed ({e.strerror}){CLOSED}')
    mine = os.path.realpath(conf.dir)
    for n in names:
        folder = os.path.join(conf.peers, n, 'peer')
        if not peeraddr.name_ok(n) or os.path.realpath(folder) == mine:
            continue
        rule = _sibling(conf, folder)
        if rule:
            rules.append(rule)
            nodes.append(os.path.dirname(folder))
    ports = {peeraddr.rel_of(conf.root, os.path.realpath(n)) for n in nodes}
    return Served(rules, ports - {None})
