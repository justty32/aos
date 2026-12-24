# peerload.py: gather the letters waiting in the port's stubs, with their addresses rewritten for the hub repo, ready to go into one bundle.
""""Loading" in aos-spec/other/peer. gather() reads and does not delete: a letter leaves its stub only after the bundle
holding it was pushed (peersync). Two kinds do leave at once, because no later sync could carry them either: a file
that is not a letter (deleted, one line in the log), and a letter whose "from" or "reply_to" cannot be written for
another machine or is an agent this port does not show (answered here with a failure letter, then deleted)."""
import os

import peeraddr
import peernode
import peerstub
import peerwire


def _unsendable(trip, rel, which, name, letter, size, why):
    env = peernode.envelope(letter, size)
    sender = letter.get('from')
    if isinstance(sender, str) and sender.startswith('/') and letter.get('peer_note') is None:
        trip.mail(sender, f'not carried to {trip.conf.peer}: {why}',
                  f'The port did not load this letter:\n{env}\nwhy: {why}\n', re=letter.get('id'), note='bounce')
    elif letter.get('peer_note') is not None:      # a port's own letter is not answered: said here instead
        trip.tell(f'not loaded {rel} {name}', f'a letter a port wrote itself (a report or a failure letter) is not carried and is dropped ({why}): {env}')
    trip.log(f'not loaded ({why}): {env}')
    trip.count('refused')
    peerstub.take_away(trip.conf.stubs, rel, which, name)


def _not_shown(trip, letter):
    """-> '' or why the letter is not carried: its "from" or "reply_to" is an agent of this machine this port does not
    show. The settings file is named to a sender on this machine only."""
    here = peeraddr.rel_of(trip.conf.root, letter['from']) is not None
    for key in ('from', 'reply_to'):
        rel = peeraddr.rel_of(trip.conf.root, letter.get(key))
        if rel is not None and not trip.exposed.carries(rel):
            return f'"{key}" is an agent this port does not show' + (f' (not in "expose" of {trip.conf.path("conf.json")})' if here else '')
    return ''


def gather(trip):
    """-> [(rel, which, name, letter as the hub repo writes it, bytes)]: the letters to load now, oldest first in each
    stub, up to the size of one bundle; the rest wait for the next sync."""
    conf, out, size, left = trip.conf, [], 0, 0
    for rel in peerstub.stubs_there(conf.stubs):
        for which, name, _ in peerstub.waiting(conf.stubs, rel):
            raw, why = peerstub.read(conf.stubs, rel, which, name)
            letter, why = trip.spool.check_letter(raw, new=False) if raw is not None else (None, why)
            if letter is None:
                trip.log(f'deleted from the stub of {rel or "the root"} a file that is not a letter ({why})')
                trip.count('unreadable')
                peerstub.take_away(conf.stubs, rel, which, name)
                continue
            sender = peeraddr.local_to_wire(conf, letter['from'])
            if sender is None:
                _unsendable(trip, rel, which, name, letter, len(raw), '"from" is neither under this machine\'s root nor a stub of '
                                                            'a port, so the other machine could not answer it')
                continue
            wire = dict(letter, to=peeraddr.wire(conf.peer, rel))
            wire['from'] = sender
            if 'reply_to' in letter:
                wire['reply_to'] = peeraddr.local_to_wire(conf, letter['reply_to'])
                if wire['reply_to'] is None:
                    _unsendable(trip, rel, which, name, letter, len(raw), '"reply_to" is neither under this machine\'s root nor a '
                                                                'stub of a port')
                    continue
            why = _not_shown(trip, letter)
            if why:
                _unsendable(trip, rel, which, name, letter, len(raw), why)
                continue
            if len(out) >= peerwire.BUNDLE_LETTERS or (out and size + len(raw) > peerwire.BUNDLE_BYTES):
                left += 1
                continue
            out.append((rel, which, name, wire, len(raw)))
            size += len(raw)
    trip.counts.pop('left', None)      # what this gather leaves for the next sync: a sync that gathers twice says it once
    if left:
        trip.count('left', left)
    return out


def notice(trip, cargo):
    """The line said to the port's agent before a ship a timer started sails: envelopes only, and the three commands."""
    conf = trip.conf
    # the path of aos is written out, with no word holding "$": a shell that runs only these lines takes them as given
    peer = f'{os.path.join(os.environ.get("AOS_HOME", ""), "bin", "aos")} exec {conf.addr}/peer'
    lines = [f'[peer {conf.peer}] A ship to {conf.peer} sails in {conf.wait} s with {len(cargo)} letter(s). Envelopes only; '
             'the ship does not wait for an answer and you need not give one:']
    lines += ['  ' + peernode.envelope(c[3], c[4]) for c in cargo[:20]]
    if len(cargo) > 20:
        lines.append(f'  ... and {len(cargo) - 20} more ({peer} ls)')
    lines += ['To act on the whole ship (never on one letter):',
              f'  {peer} hold 30m [why]    delay sending 30 minutes; it starts again by itself',
              f'  {peer} hold [why]        pause sending until go, or until the limit of {conf.hold_max} s',
              f'  {peer} go                release a hold you placed. go sails nothing: the next ship sails as scheduled']
    return '\n'.join(lines)
