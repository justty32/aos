This file contains main of the peer spec: the port, addresses, and stubs; the attached program and its six actions; the port as an agent.

# peer: main

← [peer](readme.md)

exec, metatable, "aos exec": see aos-spec/base. Request: see aos-spec/base/req. Endpoint, say, `AOS_AGENT_SELF`: see aos-spec/agent. timer, `AOS_TIMER`: see aos-spec/agent/timer. Letter, `mail send`, delivery program, `put`: see aos-spec/agent/mail. The hub, bundle, list: see [wire.md](wire.md). Below, N is a port, M is the machine it stands for, "this machine" is the one N is on, and the window is the agent a port reports to.

## Port and stubs

### Port

A port N is the endpoint of an agent, or a link to it. It stands for one other machine M; a machine has one port for each machine it exchanges letters with. Each machine has a name, used on every machine: letters, digits, `_`, `.`, `-`.

- `N/peer/` holds the attached program and everything it keeps.
- `N/root/` stands for the root of M. Below it are the stubs.

### Addresses

Every machine has one root. An agent's address counts from its machine's root, one name for each kernel on the way and one for the agent. The agent `main` under the kernel `repo-aos` of M:

| Where it is written | Form |
|---|---|
| On another machine | `N/root/repo-aos/main` |
| In the hub | `M/root/repo-aos/main` |
| On M itself | the agent's endpoint |

The root itself is `N/root` and `M/root`. Letters keep absolute paths: on a machine, `"to"`, `"from"`, and `"reply_to"` of another machine's agent are written in the first form.

### Stubs

A stub is the folder `N/root/<path>` for one agent of M. It holds that agent's delivery program and the storage a letter waits in, and nothing else.

- A stub is not an agent and takes no requests. `mail send --to <stub>` and running its delivery program with `put` both succeed; the letter waits in the stub.
- The port makes a stub for every agent on M's list and removes the stub of an agent no longer on it. A stub with letters waiting stays until they have sailed.
- A path with no stub has nothing there: sending to it fails at once, as for any folder that is no agent.

### Letters through a port

A letter put in a stub is carried to M by the next `sync` that sends. There the port for this machine puts it into the mailbox of the agent the stub stands for, with its addresses rewritten for M.

- `"id"`, `"re"`, `"topic"`, the text, and every other key cross unchanged. A reply therefore names the letter it answers.
- `"from"` and `"reply_to"` must be agents of this machine or stubs of one of its ports. A letter with any other is not carried; the port answers it here with a failure letter (its title says what was not delivered or carried, and why).
- A letter that cannot be delivered on M is answered from there with a failure letter. See details.

### Agents shown

A port's settings list the agents of this machine it shows, each by its endpoint. The program never searches the tree. An empty list shows nobody. An entry means that one agent and nothing below it.

An agent the port does not show:

- is not on this machine's list, unless another port puts it there (below);
- takes no letter from the other machine: a failure letter answers it, with the same reason whether or not an agent is there;
- sends none: a letter with it as `"from"` or `"reply_to"` is answered here with a failure letter.

An entry with no agent or no mailbox there is not published. `sync` names it and goes on.

The hub holds one list for each machine: what all ports of the machine on that hub show, together. Each port still carries letters only for the agents it shows itself.

The agents of these ports are always shown: a failure letter needs a sender that can be answered.

## The attached program

### Attached, not a domain

The program is `N/peer/.exec` and is called `aos exec N/peer <action>`. It runs in the caller's process, so the caller must be able to write N and reach the hub.

Its actions are `sync`, `ls`, `status`, `hold`, `go`, `expose`, and `help`. For any other word, return exit code 2 and explain in English on stdout. All output is on stdout.

### sync

`sync`: one trip, in this order.

- Fetch the hub.
- Unload: put each letter of each bundle for this machine from M into its receiver's mailbox.
- Make and remove stubs to match M's list.
- Publish this machine's list when it has changed.
- Load the letters waiting in the stubs into one bundle and push it. A letter leaves its stub only after the push succeeded.

Print one result line. Exit code 0 means the trip was made, also when sending was held. If the hub cannot be reached or the push fails, return exit code 1; every letter stays where it is and the next `sync` tries again.

Only one `sync` of a port runs at a time. A second one prints that one is running and returns exit code 0. The lock is freed when its process dies.

### sync run by a timer

When a timer runs `sync` (`AOS_TIMER` is set) and letters wait to be sent, the program first says one message to the port's agent and waits a set time before loading. Run by anyone else, `sync` loads at once and says nothing.

- The message lists envelopes only: sender, receiver, id, size. It never holds a title or a text. It also gives the `hold` and `go` lines.
- The ship does not wait for an answer. When the time is over it loads, unless sending is held by then.
- With no letter to send, nothing is said.

### ls and status

- `ls`: one line a stub: its address on this machine, TAB, the number of letters waiting in it.
- `status`: lines of `key: value`: the last `sync` and its result line, failures in a row, letters waiting, the hold, how many agents the port shows, and the entries not published.

Neither changes anything.

### hold

`hold [<time>] [<reason>...]`: hold sending. With `<time>` (`30m`), sending starts again by itself after it. Without, it stays held until `go`.

- Only sending is held: nothing is loaded or pushed. Fetching and unloading go on.
- A held `sync` says who holds and until when. One run by a timer says nothing to the port's agent.
- A hold ends at a limit at the latest. The limit counts from the first hold and starts over only when a ship has sailed with sending free; a `hold` after the limit is refused.
- `hold` may be given at any time. Given while a ship is loading or pushing, that ship sails and the hold stops the next; the output says so.
- The caller is the agent named by `AOS_AGENT_SELF`, or a shell when there is none. Its name is kept with the hold.
- The port's own agent cannot replace or shorten a hold another caller placed.

On success the program, as the port, mails the window: who, until when, and the reason.

### go

`go`: release the hold. `go` sails nothing: the next ship sails on schedule, and `sync` sails at once.

The port's own agent releases only a hold it placed itself. Any other caller releases any hold. A refused `hold` or `go` returns exit code 1 and changes nothing.

### expose

- `expose ls`: print that list.
- `expose add <endpoint>`, `expose rm <endpoint>`: change the port's list, and nothing else. The next `sync` publishes it.

The port's own agent does not run it.

## The port as an agent

### What the program does as the port

Letters the program writes (failure letters, reports to the window) are sent by a request to N, so their sender is the port whoever ran the program. A line for the port's agent is a say to N.

While N is stopped or asleep, loading and unloading go on. What could not be said or sent is kept and done at the start of a later `sync`.

### What the port's agent may do

The model of the port's agent reads envelopes, reports to the window, and may `hold` and `go`.

- It does not change, send, or answer a letter passing through. It sends only its own reports.
- Titles and texts of passing letters are never given to it.
- It cannot stop one letter. It can only hold the whole ship, up to the limit.

### Authority

A port vouches for nothing. A letter that crossed counts as its sender's and no more: the receiving machine treats it as it treats a local letter from that sender. A letter the port itself sent is an agent's letter, not the user's word.
