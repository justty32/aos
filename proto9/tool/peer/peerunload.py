# peerunload.py: unload the bundles the other machine pushed for this one: each letter's addresses rewritten for this machine, then put into its receiver's mail door.
""""Unloading" in aos-spec/other/peer. state['unloaded'] maps a bundle's name to the items already settled, written
after every item, so a sync that dies part way starts again after the last one written (the one item in between may
arrive twice; its "id" and "from" tell). A bundle is deleted from the working copy only when every item is settled;
its entry stays until the remote no longer has the file (peersync prunes it).

An item is settled when the letter went in, was answered with a failure letter (nobody at that address, not an agent, a
bad letter), cannot even be answered, or may have gone in (unsure: never put again). It is not settled while the
receiver is busy or full: it stays for the next sync."""
import json
import os

import peeraddr
import peerconf
import peernode
import peerstub
import peerwire

SETTLED, LATER = 'settled', 'later'


def _sender(trip, letter):
    """-> the letter's "from" as this machine writes it, or None; the stub of a sender on the port's machine is made
    when missing, so an answer has somewhere to go."""
    conf = trip.conf
    got = peeraddr.wire_split(letter.get('from'))
    if not got or got[0] == conf.me:
        return None
    if got[0] == conf.peer:
        try:
            peerstub.make(conf.stubs, got[1], trip.mail_exec)
        except OSError as e:
            trip.log(f'cannot make the stub of {letter.get("from")} ({e.strerror})')
    return peeraddr.stub_path(conf.peers, *got)


def _bounce(trip, letter, sender, why):
    """Answer a letter that cannot be delivered with a failure letter sent as the port. A letter this program wrote
    itself is not answered (two ports would answer each other for ever)."""
    env = peernode.envelope(letter, len(json.dumps(letter, ensure_ascii=False).encode('utf-8', 'replace')))
    if sender is None or letter.get('peer_note') is not None:
        trip.log(f'dropped a letter that cannot be delivered or answered ({why}): {env}')
        trip.count('dropped')
        return
    trip.mail(sender, f'not delivered to {peernode.plain(letter.get("to"))}: {why}',
              f'The port could not deliver this letter:\n{env}\nwhy: {why}\n', re=letter.get('id'), note='bounce')
    trip.log(f'answered with a failure letter ({why}): {env}')
    trip.count('bounced')


def _one(trip, key, letter):
    """Deliver one letter of a bundle. -> SETTLED or LATER."""
    conf, sender = trip.conf, _sender(trip, letter)
    got = peeraddr.wire_split(letter.get('to'))
    if sender is None:
        _bounce(trip, letter, None, '"from" is not an address on another machine')
        return SETTLED
    if not got or got[0] != conf.me:
        _bounce(trip, letter, sender, f'the address is not on {conf.me}')
        return SETTLED
    why = trip.served.left_out(got[1])      # before the folder is looked at: the answer does not tell whether one is there
    if why:
        trip.log(f'{why} leaves out {peernode.plain(letter.get("to"))}')
        if letter.get('peer_note') is not None:      # a port's own letter is not answered (_bounce): said here instead
            trip.tell(f'left out {key}', 'a letter the other port wrote itself (a report or a failure letter) came for an agent '
                                         f'left out here and is dropped: {why}, to {peernode.plain(letter.get("to"))}')
        _bounce(trip, letter, sender, 'this port takes no letters for that address')
        return SETTLED
    real = peeraddr.real_of(conf.root, got[1])
    out = dict(letter, to=real)
    out['from'] = sender
    if 'reply_to' in letter:
        out['reply_to'] = peeraddr.wire_to_local(conf, letter['reply_to'])
        if out['reply_to'] is None:
            _bounce(trip, letter, sender, '"reply_to" is not an address')
            return SETTLED
    raw, why = trip.spool.letter_bytes(out)
    if not why:
        why = trip.spool.check_letter(raw)[1]
    if why:
        _bounce(trip, letter, sender, f'the letter is not well formed ({peernode.plain(why)})')
        return SETTLED
    if not os.path.isdir(real):
        _bounce(trip, letter, sender, 'nobody is at that address')
        return SETTLED
    if not os.path.isdir(os.path.join(real, 'agent', 'mail', 'door', 'spool')):
        _bounce(trip, letter, sender, 'what is at that address has no mailbox (not an agent)')
        return SETTLED
    r = trip.put.put_to(real, raw)
    env = peernode.envelope(out, len(raw))
    if r.kind == 'ok':
        trip.count('received')
        trip.state.get('waiting', {}).pop(key, None)
        return SETTLED
    if r.kind == 'unsure':
        trip.count('unsure')
        trip.state.setdefault('unsure', []).append({'at': peerconf.stamp(), 'envelope': env})
        del trip.state['unsure'][:-100]
        trip.tell(f'unsure {key}', f'not sure whether this letter went in (it is not put again); ask its receiver to '
                                   f'look in its mailbox: {env}')
        return SETTLED
    since = trip.state.setdefault('waiting', {}).setdefault(key, peerconf.stamp())
    trip.count('waiting')
    trip.log(f'not in yet, tried again next sync ({peernode.plain(r.text)}): {env}')
    first = peerconf.parse_stamp(since)
    if first and (peerconf.now() - first).total_seconds() >= conf.stuck_after:
        trip.tell(f'stuck {key}', f'this letter could not be put in since {since}; its receiver is busy or its mailbox '
                                  f'is full: {env}')
    return LATER


def unload(trip):
    """Unload every bundle waiting in the working copy for this machine from the port's machine."""
    conf = trip.conf
    rel = peerwire.mail_dir(conf.me, conf.peer)
    folder = os.path.join(conf.clone, rel)
    here = conf.clone
    for part in rel.split(os.sep):      # the hub is not vouched for: a link on the way leads out of the working copy
        here = os.path.join(here, part)
        if os.path.islink(here):
            trip.log(f'{here} is a link; the bundles for this machine are not read')
            return
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return
    done_all = trip.state.setdefault('unloaded', {})
    for name in names:
        path = os.path.join(folder, name)
        raw, why = (None, 'its name is not <UTC time>-<number>.json') if not peerwire.BUNDLE_RE.fullmatch(name) \
            else peerwire.read_bundle(path)
        letters, why = peerwire.parse_bundle(raw, conf.peer, conf.me) if raw is not None else (None, why)
        if letters is None:
            trip.count('unreadable')
            trip.tell(f'bundle {name}', f'a bundle from {conf.peer} cannot be read and is left in the repo: '
                                        f'{peernode.plain(name)} ({why})')
            continue
        done = set(done_all.get(name, []))
        for i, letter in enumerate(letters):
            if i in done:
                continue
            if _one(trip, f'{name}#{i}', letter) == SETTLED:
                done.add(i)
                done_all[name] = sorted(done)
                trip.save()
        if len(done) >= len(letters):
            done_all[name] = sorted(done)
            trip.save()
            try:
                os.unlink(path)
            except OSError as e:
                trip.log(f'cannot delete the unloaded bundle {name} ({e.strerror})')
