# peerview.py: what `ls` and `status` print about a port; both only read.
""""ls" and "status" in aos-spec/other/peer. Each returns the lines to print."""
import peeraddr
import peerconf
import peerexpose
import peerhold
import peerstub


def ls(conf):
    """One line a stub: its address on this machine, TAB, the letters waiting in it."""
    return [f'{peeraddr.stub_path(conf.peers, conf.peer, rel)}\t{len(peerstub.waiting(conf.stubs, rel))}'
            for rel in peerstub.stubs_there(conf.stubs)]


def _exposed(conf):
    """-> how many agents this port's "expose" publishes now, and its entries that are not published, with why."""
    skipped = peerexpose.Exposed(conf).skipped
    return f'{len(conf.expose) - len(skipped)}' + (f'; not published: {", ".join(skipped)}' if skipped else '')


def status(conf):
    """"key: value" lines: the last sync, failures in a row, letters waiting, the hold, what is kept for later, how
    many agents this port shows."""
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
            f'exposed: {_exposed(conf)}']
