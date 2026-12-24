# peerview.py: what `ls` and `status` print about a port; both only read.
""""ls" and "status" in aos-spec/other/peer. Each returns the lines to print."""
import peeraddr
import peerconf
import peerhold
import peerserve
import peerstub


def ls(conf):
    """One line a stub: its address on this machine, TAB, the letters waiting in it."""
    return [f'{peeraddr.stub_path(conf.peers, conf.peer, rel)}\t{len(peerstub.waiting(conf.stubs, rel))}'
            for rel in peerstub.stubs_there(conf.stubs)]


def _shown(conf):
    """-> "<agents on the list> of <agents with a mailbox>", or why that cannot be said."""
    try:
        served = peerserve.load(conf)
    except peerconf.ConfError as e:
        return f'cannot say ({e})'
    agents = peerstub.agents_of(conf.root)
    return f'{len(served.shown(agents))} of {len(agents)}'


def status(conf):
    """"key: value" lines: the last sync, failures in a row, letters waiting, the hold, what is kept for later, how
    many agents are on the list."""
    state = peerconf.load_state(conf)
    last = state.get('last') or {}
    waiting = sum(len(peerstub.waiting(conf.stubs, rel)) for rel in peerstub.stubs_there(conf.stubs))
    what, hold, end = peerhold.look(conf, peerconf.now(), clear=False)
    running = peerconf.phase(conf)
    return [f'port: {conf.addr} ({conf.me} -> {conf.peer})',
            f'last sync: {last.get("at", "never")} {last.get("line", "")}'.rstrip(),
            f'failures in a row: {int(state.get("fails", 0))}',
            f'waiting to send: {waiting}',
            f'not in yet: {len(state.get("waiting", {}))}',
            f'unsure: {len(state.get("unsure", []))}',
            f'kept for the port\'s agent: {len(state.get("pending", []))}',
            'sending: ' + (peerhold.describe(hold, end) if what == 'held' else 'free'),
            'sync running: ' + (running or 'no'),
            f'agents shown: {_shown(conf)}']
