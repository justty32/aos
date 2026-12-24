The C, D and HELD lists of hardrules-1224: what stays and its promise, what the user rules, what waits for cost and limits, and where the judges disagreed.

← [findings](findings.md)

## C. Keep: each carries a promise

| id | rule | the promise |
|--|--|--|
| C1 [B2,N8] | From outside, only the install's two programs run for a folder inside a box. | Nothing a boxed agent writes ever runs with your rights because you typed `aos exec` or `aos call`. (The table itself: B24.) |
| C2 [N17,B16] | Into a box, only a socket of that same instance is connected to. | A boxed agent cannot aim your words at another service. |
| C3 [N12,N13] | A list file, or a link on a listed path, may not lie where the proc can write. | A proc cannot widen its own box. |
| C4 [N19] | `agent/mail/.exec` inside a box is the kernel's. | Sending a letter to a boxed agent never runs its code. |
| C5 [N11] | `--ns` cannot loosen the kernel's shared list. | A ceiling set for all holds for all (paths and env names do add up). |
| C6 [N7,N16] | `net` is only "off"; no `/proc`, `/sys` of the machine. | What the list says is really held; an allow list of hosts is a new feature, not a refusal. |
| C7 [B4] | Control characters from a boxed agent become `?` on a terminal (raw through a pipe). | Its answer cannot drive your terminal. |
| C8 [B7] | A socket pointer leads only to this machine. | The token is never sent in clear over a network. |
| C9 [K3] | Whoever reaches a kernel's socket may do everything there; no finer rights. | Reaching the socket is the right; the list decides that. Finer rights: when someone needs them. |
| C10 [K10] | A proc's folder may not be a link. | The kernel never writes or deletes through a link the proc made. |
| C12 [A14,E13] | On an eca, history lines cannot be removed or changed. | What `history` shows is what the CLI remembers. |
| C13 [A15,A8,E8,E9,E10,E15] | An eca is not cleared inside its own round; it forks only with a recap; only Claude gives way to a screen, takes words in it, takes pictures. | A round stays whole; the CLIs cannot do it, or nobody has shown they can. |
| C14 [E14,E7] | Teammates and CLI cron stay in the agent's own process; four CLIs are known. | Stopping an agent stops all of it. |
| C15 [M17,M20] | The butler never approves for the user; a reply to an answer does not become a new question. | "Approved" always means the user's own words; no endless loop. |
| C16 [M10] | A letter is not written into another account's folder. | No file of another user is made by us. |
| C17 [M7,L7,L9] | A picture is never dropped silently: the call is refused. | A model never answers blind. |
| C18 [T8,T9,T10,T11] | Only letters cross machines; the port agent cannot undo a person's hold nor read the letters. | A person's stop stands; no open line between machines. |
| C19 [T12,T13] | Install only into an empty folder; file tools do not write in the agent's own folder. | No running tree is overwritten; an agent's state is changed only by requests. |
| C20 [B10,B11] | `aos call` does nothing when both ways answer; `aos mv` does not pass by a folder's own rules. | aos never guesses. |
| C21 [L16,L20,L22] | The webchat page listens on this machine only; key files must be private; the weak-model helper cannot delete. | Your logged-in account and keys stay with you; a weak model cannot wreck files. |

## D. The user's to rule

| id | rule | why A to C do not settle it |
|--|--|--|
| D1 [K4] T | A service role is one of three names (`eca-kernel`, `api-proxy`, `api-local`), in code. | The code says: names he approved, adding one needs his approval. All three judges: any name, the three as shipped. |
| D2 [K5] T | One role has one holder in the whole tree; a sub-tree cannot have its own `api-proxy`. | The spec promises a service keeps its address; a sub-tree with its own would break "same name, same service everywhere". A shut-in tree cannot set or see any role today (tried). fable, argon: his; astra: keep, add local names when needed. |

## What the judges disagree on, and the host's choice

- Does a proc once shut in stay marked after it is started without a box (argon, astra: explicit word needed; fable, host: whoever unboxes it gives the agent every right anyway)? Chosen: `kernel set --no-ns` is that word, and the record stands until the start succeeded.
- Files for the shell's box: from the list (fable, argon, host) or granted once more (astra). Chosen: from the list; net and socks once more.
- A door that can only start children, without the right to kill siblings (astra): not now; a shut-in agent with its own kernel starts its own.

## HELD (cost, limits, ledger, attention limit): listed, no plan

L24 fallback only on refusal; L25, E19, M15 closed readings, windows and actions in three limit tables; L26 one bad row blocks all it covers; L27 prices without cache price; L28 one character cap; E16 no token record for codex and pi; E17 a CLI is counted only if its own llm line names the eca kernel, a grown child without the flag runs uncounted; E18 an idle open screen keeps its slot; E20 the account quota is read only through an open Claude screen; K16 aos-watch does not restart an agent inside a paid round; M14 one agent cannot get more than the `each` row.

Not rules but things not built, or outside: rows of the area tables not named above (`tables/`). What nobody read is at the end of each table; the Windows version of the namespace is not in this repo. `eca open --yield` is a word any requester can send although the spec says a request never cuts another's round (E6): a mismatch to mend with the eca lines.
