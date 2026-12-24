This file covers the branch "the hub" of the peer spec: the store two ports share, its layout, a bundle, a machine's list, the version, and who writes and deletes what.

# peer: the hub

← [peer](readme.md)

Letter and its keys: see aos-spec/agent/mail. Port, stub, addresses, `sync`: see [main.md](main.md). Below, "this machine" runs the port and M is the machine the port stands for.

## The hub

The hub is a store of files that every port can fetch from and push to. No machine connects to another: each port talks only to the hub. What the store is belongs to the implementation; every port of one hub uses the same.

Whoever can write the hub can put a letter with any sender into it. A port does not check who wrote a bundle.

## Layout of the hub

```
mail/<to machine>/<from machine>/<UTC time>-<number>.json    one bundle
tree/<machine>.json                                          that machine's list
```

- `<UTC time>` is written `20261217T083000Z`. `<number>` is six digits and grows with every bundle a port loads, so names sort in the order they were loaded and are never used twice.
- A port for M on this machine writes only `mail/<M>/<this machine>/` and `tree/<this machine>.json`, and deletes only in `mail/<this machine>/<M>/`. Two ports never change the same bundle.

## Bundle

A bundle is one JSON object: the letters one `sync` loaded.

```
{"aos_peer": 1, "from": "comp-wsl", "to": "manjaro", "packed_at": "2026-12-17T08:30:00Z",
 "items": [{"kind": "mail", "letter": {"id": 7, "from": "comp-wsl/root/repo-aos/alt",
            "to": "manjaro/root/repo-aos/main", "at": "2026-12-17T08:12:41Z", "title": "..."}}]}
```

- `"from"` and `"to"` are machine names and match the folder the bundle is in.
- Each item has a `"kind"`; the only kind is `"mail"`, whose `"letter"` is one letter.
- In a letter, `"to"`, `"from"`, and `"reply_to"` are written in the hub form (see "Addresses"). Every other key is as the sender wrote it.

## List

`tree/<machine>.json` names the agents one machine shows on this hub:

```
{"aos_peer": 1, "machine": "manjaro", "listed_at": "2026-12-17T08:30:00Z", "agents": ["repo-aos/main", "user"]}
```

- Each entry is a path from that machine's root; the root itself is `""`.
- Only an agent named in the settings of a port of that machine is listed, and only while it has a mailbox. The agents of those ports are listed too. See "Agents shown" in [main.md](main.md).
- There is one list a machine, so it holds what all ports of that machine on this hub show, together.
- Each machine writes its own list, and rewrites it only when the agents changed.

## Version

`"aos_peer"` is the version of both formats; it is `1`. A port leaves alone a file whose version it does not know.

## Delete only after unloading

A port deletes a bundle from the hub only after every letter in it is settled: put into its mailbox, answered with a failure letter, or recorded as unsure. Until then the bundle stays, and the port remembers on its own machine which letters of it are settled.

## Details

### Layout of the hub

A file under `mail/` whose name is not `<UTC time>-<number>.json`, or that is not a plain file, is treated as a bundle that cannot be read.

### Bundle

A bundle cannot be read when it is not a JSON object, its version is unknown, its `"from"` or `"to"` does not match its folder, `"items"` is not a list, or an item is not `{"kind": "mail", "letter": {...}}`. The port leaves the whole bundle in the hub, unloads none of it, and tells the port's agent once.

### List

- An entry that is not a path of names (letters, digits, `_`, `.`, `-`, joined by `/`), or that has a part named `agent`, is left out: a stub keeps its own files in a folder of that name.
- While M has no list, or its list cannot be read, the port removes no stub.
- A letter from an agent of M that has no stub yet makes the port create that stub, so the answer has somewhere to go.
