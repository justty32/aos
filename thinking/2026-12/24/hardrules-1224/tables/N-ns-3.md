Part 3 of 3: Area N (namespace list, kernns/nsbwrap/nsinner, aos_box and its callers), read on the 12-24 working tree: the strongest problems are that any list at all turns on the whole "shut in" treatment, that the shell tool's inner box ignores the list, and that paths listed under /tmp silently vanish.

Checked and not made rows: `rest: ro` covering the session bus (naming the path in the list uncovers it); terminal filtering of shut-in replies (piping through `cat` gives raw bytes; it is part of N1); absent `ro`/`rw` path refuses the start (form check, though it bites the same two-machine case as N18); hidden parent folders pinned against rename (keeps `hide`); inner-box 256 processes / 1 GiB file / oom 1000 (known: b26, D12, still so); `ps` only `"own"` (no real need found beyond N5); the refusal of the starting kernel's paths (being removed, not listed).

## Not read
- The Windows implementation (win-proc, win-kernel): not found under lib/ and not searched further; impl.md's Windows list (net/ps need fs, rest hidden only, no nesting, cwd at or above home refused) is unverified against code [U].
- lib/base/cmd/aos_which.py, aos_helpobj.py and the `ls`/`help` paths through aos_box (spec lines and grep only); lib/base/req/aos_sock.py beyond the call of `sock_fd`; lib/agent/mail spool handling of untrusted input; eca screen relay code beyond eca-attach's `relayed`/`attach`.
- proc/ns decl.json and test/ns beyond grep.
- Nothing of aos was run; N3 and the nodev part of N5 were tried with plain bwrap only, the rest is code reading.
