This file is the "clear on an eca" branch of the eca spec: what `X agent clear` does to the CLI's conversation, and when it refuses.

# eca: clear on an eca

← [eca](readme.md)

`X agent clear` and its refusals: see "clear" in aos-spec/agent. The CLI adapter, "Same conversation", and "Blocked while the screen is open": see main. Below, X is the eca's endpoint.

## clear on an eca

`X agent clear` starts a new conversation on an eca too. It empties history as on any agent, and it also makes the adapter forget the CLI's conversation, so the next round starts a new CLI conversation, without a recap of the old one. This is the one way to empty an eca's conversation: `history rm`, `set`, and `summarize` are refused here (see main), and typing `/clear` in the screen does not empty the agent's history.

- The CLI's own stored transcript of the old conversation is not deleted. Only aos stops continuing it.
- If the screen is open, or is being opened, `clear` fails with exit code 1 and an English line on stdout telling to close the screen and run `clear` again. Nothing changes.
- If a CLI stays for its background work (see [background.md](background.md)), `clear` fails the same way and names `X eca close`.
- The adapter forgets the CLI's conversation first, and only then empties the record, so a failure between the two never leaves an empty record over a CLI that still remembers.
- An eca that has not run a round yet has no CLI conversation to forget: `clear` exits 0.
- The other refusals of `clear` apply unchanged.
