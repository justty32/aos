# peersync.py: one sync of a port, start to end: fetch, unload, match the stubs to the other machine's list, publish this machine's list, load, push.
""""sync" in aos-spec/other/peer. run(conf, env) -> (exit code, the one result line). Only one sync of a port runs at a
time (the lock is held from start to end, the wait before loading included); a second one says so and ends.

Receiving is never held. Sending is everything this sync would push: when sending is held, nothing is pushed, and
what was unloaded is remembered in the state so the next free sync deletes those bundles from the repo."""
import os
import time

import peerconf
import peerfile
import peergit
import peerhold
import peerload
import peernode
import peerstub
import peertrip
import peerunload
import peerwire

OK, FAILED = 0, 1
LOCK_AGAIN = 0.3      # seconds before the lock is tried a second time


def _settle_loaded(trip):
    """A sync that pushed its bundle and died before emptying the stubs: finish that. One that died before the push:
    forget it (the letters are still in the stubs and are loaded again)."""
    conf, was = trip.conf, trip.state.pop('loaded', None)
    if isinstance(was, dict) and peergit.in_history(conf, str(was.get('bundle'))):
        for rel, which, name in was.get('files', []):
            peerstub.take_away(conf.stubs, rel, which, name)
        trip.log(f'finished a sync that had pushed {was.get("bundle")}: its letters are taken out of the stubs')
    trip.save()


def _prune_unloaded(trip):
    """Forget the bundles the remote no longer has: their deletion was pushed."""
    conf = trip.conf
    folder = os.path.join(conf.clone, peerwire.mail_dir(conf.me, conf.peer))
    done = trip.state.get('unloaded', {})
    for name in [n for n in done if not os.path.lexists(os.path.join(folder, n))]:
        del done[name]


def _match_stubs(trip):
    """Make a stub for every agent on the other machine's list and take away the stubs of those no longer on it (one
    with letters waiting stays until they sailed). Without a list nothing is taken away."""
    conf = trip.conf
    raw, why = peerwire.read_list(os.path.join(conf.clone, peerwire.list_path(conf.peer)))
    if raw is None:
        return
    agents, why = peerwire.parse_list(raw, conf.peer)
    if agents is None:
        trip.tell(f'list {why}', f'the list of {conf.peer} in the repo cannot be read ({why}); the stubs stay as they are')
        return
    have = set(peerstub.stubs_there(conf.stubs))
    for rel in agents:      # one there already too: make only looks at its delivery program again (an install that has moved)
        try:
            peerstub.make(conf.stubs, rel, trip.mail_exec)
            if rel not in have:
                trip.count('stubs made')
        except OSError as e:
            trip.log(f'cannot make the stub of {rel} ({e.strerror})')
    for rel in sorted(have - set(agents)):
        if peerstub.drop(conf.stubs, rel):
            trip.count('stubs gone')


def _own_list(trip):
    """Write this machine's list into the working copy when its agents (those not left out) are not the ones the repo
    has."""
    conf = trip.conf
    path = os.path.join(conf.clone, peerwire.list_path(conf.me))
    agents = trip.served.shown(peerstub.agents_of(conf.root))
    raw, _ = peerwire.read_list(path)
    if raw is not None and peerwire.parse_list(raw, conf.me)[0] == agents:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    peerfile.replace(path, peerwire.list_bytes(conf.me, peerconf.stamp(), agents))


def _held(trip, by_timer):
    """-> '' when sending is free, else the words for the result line. A hold that ran out is taken away here; one
    that reached the limit is reported to the window."""
    conf = trip.conf
    what, hold, end = peerhold.look(conf, peerconf.now())
    if what == 'held':
        trip.log(f'sending is {peerhold.describe(hold, end)}: this ship only receives')
        return f'sending {peerhold.describe(hold, end)}' + ('' if by_timer else '; to send, run go first')
    if what == 'limit':
        trip.log(f'the hold {hold["by"]} placed reached the limit of {conf.hold_max} s and is released')
        peernode.report(conf, trip.state, f'the hold on sending to {conf.peer} reached its limit and is released',
                        f'placed by: {hold["by"]}\nlimit: {conf.hold_max} s since the first hold\n', trip.log)
    elif what == 'over':
        trip.log(f'the hold {hold["by"]} placed ran out; sending goes on')
    return ''


def _load(trip, cargo):
    """Write the bundle of cargo into the working copy and note it in the state. -> its path in the repo."""
    conf, state = trip.conf, trip.state
    state['seq'] = int(state.get('seq', 0)) + 1
    name = peerwire.bundle_name(peerconf.now(), state['seq'])
    rel_path = os.path.join(peerwire.mail_dir(conf.peer, conf.me), name)
    os.makedirs(os.path.join(conf.clone, os.path.dirname(rel_path)), exist_ok=True)
    peerfile.replace(os.path.join(conf.clone, rel_path),
                     peerwire.bundle_bytes(conf.me, conf.peer, peerconf.stamp(), [c[3] for c in cargo]))
    state['loaded'] = {'bundle': rel_path, 'files': [list(c[:3]) for c in cargo]}
    trip.save()
    return rel_path


def _send(trip, by_timer):
    """The sending half. -> words for the result line. Raises peergit.GitError when the push fails."""
    conf = trip.conf
    held = _held(trip, by_timer)
    if held:
        return held
    cargo = peerload.gather(trip)
    if cargo and by_timer:
        peernode.say(conf, trip.state, peerload.notice(trip, cargo), trip.log)
        trip.save()
        time.sleep(conf.wait)
        held = _held(trip, by_timer)
        if held:
            return held
        cargo = peerload.gather(trip)
    peerconf.set_phase(conf, 'loading')
    if cargo:
        _load(trip, cargo)
    pushed = peergit.publish(conf, f'{conf.me} -> {conf.peer}: {len(cargo)} letter(s)')
    for rel, which, name, _, _ in cargo:
        peerstub.take_away(conf.stubs, rel, which, name)
    trip.state.pop('loaded', None)
    peerhold.sailed(conf)
    return f'sent {len(cargo)}' + ('' if pushed or not cargo else ' (nothing pushed)')


def _sail(trip, by_timer):
    conf, state = trip.conf, trip.state
    peernode.flush(conf, state, trip.log)
    try:
        peergit.ready(conf)
        _settle_loaded(trip)
        _prune_unloaded(trip)
        peerunload.unload(trip)
        _match_stubs(trip)
        _own_list(trip)
        sent = _send(trip, by_timer)
    except (peergit.GitError, OSError) as e:
        state['fails'] = int(state.get('fails', 0)) + 1
        why = e.args[0] if isinstance(e, peergit.GitError) else f'{e.strerror}: {e.filename}'
        if state['fails'] == conf.tell_after:
            trip.tells.append(f'the hub repo could not be used {state["fails"]} syncs in a row; letters stay where they '
                              f'are and are tried again. Last reason: {peernode.plain(why)}')
        return FAILED, f'failed ({state["fails"]} in a row): {why}; letters stay where they are'
    state['fails'] = 0
    got = ', '.join(f'{k} {v}' for k, v in sorted(trip.counts.items()) if k != 'received')
    return OK, f'received {trip.counts.get("received", 0)}, {sent}' + (f' ({got})' if got else '')


def _trip(conf):
    """The Trip of this sync. When a settings file does not let it start (peerserve), the port's agent is told, once for
    the same reason: a timer's sync has nobody else to see it. Raises peerconf.ConfError then."""
    try:
        trip = peertrip.Trip(conf)
    except peerconf.ConfError as e:
        state, why = peerconf.load_state(conf), str(e)
        if state.get('conf_told') != why:
            state['conf_told'] = why
            peernode.say(conf, state, f'[peer {conf.peer}] sync does nothing until a settings file is right: {why}',
                         lambda s: peerconf.log(conf, s))
            peerconf.log(conf, f'sync did nothing: {why}')
        state['last'] = {'at': peerconf.stamp(), 'line': 'did nothing: a settings file is wrong'}
        peerconf.save_state(conf, state)
        raise
    trip.state.pop('conf_told', None)
    return trip


def run(conf, env):
    """One sync of the port conf. env: the caller's environment (AOS_TIMER there means a timer runs it: only then is
    the port's agent told before loading, and waited conf.wait seconds for)."""
    lock = peerconf.take_lock(conf)
    if lock is None:      # status and hold look at the lock for an instant: look once more before giving up
        time.sleep(LOCK_AGAIN)
        lock = peerconf.take_lock(conf)
    if lock is None:
        return OK, f'sync {conf.peer}: a sync of this port is already running; nothing done'
    try:
        peerconf.set_phase(conf, 'waiting')
        trip = _trip(conf)
        code, line = FAILED, 'ended part way'
        try:
            code, line = _sail(trip, bool(env.get('AOS_TIMER')))
            trip.say_tells()
        finally:
            trip.state['last'] = {'at': peerconf.stamp(), 'line': line}
            trip.save()
        if code != OK or trip.counts or not line.endswith('sent 0'):      # a trip that moved nothing is not written down
            trip.log(line)
        return code, f'sync {conf.peer}: {line}'
    finally:
        peerconf.set_phase(conf, '')
        os.close(lock)
