# peertrip.py: what one sync carries from step to step: the port's settings and state, the install's mail modules, its counts, and what to tell the port's agent.
"""Trip(conf) is made once a sync. The install's own modules are found through $AOS_HOME/lib/base/aos_path.py (the one
module that knows where each folder of the install is): mailput.put_to puts a letter into a mail door and says whether
it surely went in, mailspool.check_letter checks one, aos_path.prog names the shipped delivery program, and aos_mt.place_stub (used by
peerstub) puts a small program for it in a stub. They are
the install's, not the spec's: a new version of aos may change them."""
import importlib
import os
import sys

import peerconf
import peernode
import peerserve


class NoInstall(Exception):
    """AOS_HOME is not set, or is not an install this program can use: the English reason."""


def mail_modules():
    """-> (mailput, mailspool, the path of the delivery program) of the install at $AOS_HOME. Raises NoInstall."""
    home = os.environ.get('AOS_HOME', '')
    base = os.path.join(home, 'lib', 'base')
    if not home or not os.path.isfile(os.path.join(base, 'aos_path.py')):
        raise NoInstall('AOS_HOME must name an aos install (it has no lib/base/aos_path.py): set it and run again')
    if base not in sys.path:
        sys.path.insert(0, base)
    try:
        aos_path = importlib.import_module('aos_path')
        importlib.import_module('aos_mt')      # peerstub.make uses its place_stub
        return importlib.import_module('mailput'), importlib.import_module('mailspool'), aos_path.prog('mail-exec')
    except (ImportError, KeyError) as e:
        raise NoInstall(f'the install at AOS_HOME does not have what a port needs ({e}): this program follows the '
                        'install\'s mail modules and may need changing with them')


class Trip:
    """One sync. counts: what happened, for the result line. tells: lines for the port's agent, said at the end.
    served: which agents the hub is to have (peerserve), read once here, before anything is written for the hub."""

    def __init__(self, conf):
        self.conf = conf
        self.state = peerconf.load_state(conf)
        self.put, self.spool, self.mail_exec = mail_modules()
        self.served = peerserve.load(conf)
        self.counts = {}
        self.tells = []

    def log(self, sentence):
        peerconf.log(self.conf, sentence)

    def count(self, key, n=1):
        self.counts[key] = self.counts.get(key, 0) + n

    def save(self):
        peerconf.save_state(self.conf, self.state)

    def tell(self, key, line):
        """A line for the port's agent, said once for the same key (state['told'] remembers, the oldest forgotten)."""
        told = self.state.setdefault('told', [])
        if key in told:
            return
        told.append(key)
        del told[:-500]
        self.tells.append(line)
        self.log(f'for the port\'s agent: {line}')

    def mail(self, to, title, text, re=None, note='report'):
        return peernode.mail(self.conf, self.state, to, title, text, self.log, re=re, note=note)

    def say_tells(self):
        """Say the gathered lines to the port's agent as one message."""
        if self.tells:
            head = f'[peer {self.conf.peer}] the program that loads and unloads this port reports (envelopes only):'
            peernode.say(self.conf, self.state, '\n'.join([head] + self.tells), self.log)
            self.tells = []
