# peerwire.py: the two kinds of file in the hub repo, written and read: a bundle (one sailing's letters) and a machine's list of agents.
""""Layout of the hub repo", "Bundle" and "List" in aos-spec/other/peer:

  mail/<to machine>/<from machine>/<UTC time>-<number>.json    one bundle
  tree/<machine>.json                                          that machine's list

Reading returns (value, '') or (None, why in English): what comes from the repo is input nobody vouches for."""
import json
import os
import re

import peeraddr
import peerfile

VERSION = 1                 # "aos_peer": the version of both formats
KIND_MAIL = 'mail'          # the only kind of item
BUNDLE_RE = re.compile(r'\d{8}T\d{6}Z-\d{6}\.json')
BUNDLE_MAX = 64 << 20       # bytes: a bundle larger than this is not read
BUNDLE_BYTES = 16 << 20     # bytes of letters one bundle is loaded up to (the rest sail next time) ...
BUNDLE_LETTERS = 500        # ... and the most letters in it
LIST_MAX = 4 << 20          # bytes: a list larger than this is not read
LIST_AGENTS = 5000          # the most agents taken from a list


def mail_dir(to_machine, from_machine):
    return os.path.join('mail', to_machine, from_machine)


def list_path(machine):
    return os.path.join('tree', machine + '.json')


def bundle_name(t, number):
    return '%s-%06d.json' % (t.strftime('%Y%m%dT%H%M%SZ'), number % 1000000)


def bundle_bytes(from_machine, to_machine, packed_at, letters):
    d = {'aos_peer': VERSION, 'from': from_machine, 'to': to_machine, 'packed_at': packed_at,
         'items': [{'kind': KIND_MAIL, 'letter': x} for x in letters]}
    return (json.dumps(d, ensure_ascii=False, indent=1) + '\n').encode('utf-8')


def list_bytes(machine, listed_at, agents):
    d = {'aos_peer': VERSION, 'machine': machine, 'listed_at': listed_at, 'agents': sorted(agents)}
    return (json.dumps(d, ensure_ascii=False, indent=1) + '\n').encode('utf-8')


def read_bundle(path):
    """-> (the bytes of a bundle file, '') or (None, why)."""
    return peerfile.read_plain(path, BUNDLE_MAX)


def read_list(path):
    """-> (the bytes of a list file, '') or (None, why)."""
    return peerfile.read_plain(path, LIST_MAX)


def _object(raw):
    try:
        d = json.loads(raw.decode('utf-8'))
    except (UnicodeDecodeError, ValueError, RecursionError) as e:
        return None, f'not JSON ({type(e).__name__})'
    if not isinstance(d, dict):
        return None, 'not a JSON object'
    if d.get('aos_peer') != VERSION or isinstance(d.get('aos_peer'), bool):
        return None, f'"aos_peer" is not {VERSION}: a version this program does not know'
    return d, ''


def parse_bundle(raw, from_machine, to_machine):
    """-> (the letters of a bundle, each a JSON object, '') or (None, why). The bundle must say it goes from
    from_machine to to_machine (the folder it was found in) and hold only items of the kind "mail"."""
    d, why = _object(raw)
    if why:
        return None, why
    if d.get('from') != from_machine or d.get('to') != to_machine:
        return None, f'it is not from {from_machine} to {to_machine}, as the folder it is in says'
    items = d.get('items')
    if not isinstance(items, list):
        return None, '"items" is not a list'
    for i, it in enumerate(items):
        if not isinstance(it, dict) or it.get('kind') != KIND_MAIL or not isinstance(it.get('letter'), dict):
            return None, f'item {i} is not {{"kind": "{KIND_MAIL}", "letter": {{...}}}}'
    return [it['letter'] for it in items], ''


def parse_list(raw, machine):
    """-> (the paths from the root of a machine's agents, '') or (None, why). A path this program does not accept
    (peeraddr.rel_ok) is left out; at most LIST_AGENTS are taken."""
    d, why = _object(raw)
    if why:
        return None, why
    if d.get('machine') != machine or not isinstance(d.get('agents'), list):
        return None, f'it is not the list of {machine} ("machine", and "agents" as a list)'
    return sorted({a for a in d['agents'] if isinstance(a, str) and peeraddr.rel_ok(a)})[:LIST_AGENTS], ''
