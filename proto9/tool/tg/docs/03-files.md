The files of tool/tg: what each one does and what it imports, lowest layer first.

# tg: files

← [tg](../README.md)

Python modules import only the ones above them in this table (an entry imports any). Installed into `$AOS_HOME/lib/tg/`: `tg`, `tg*.py`, `tg-words.json`, `letter-head.txt`. The rest runs from the repo.

| File | Job | Imports |
|---|---|---|
| `tgbot.py` | errors, the words file, the env file, the Bot (the token never shown), one-line text, `cut` | — |
| `tgstate.py` | the state folder: where it is by default (`<user>/kernel/procs/tg/tg`, or the old `<user>/tg`), files 0600, the log | tgbot |
| `tgaos.py` | short names of roots, whether a root runs, `aos req`, `mail ls`, `mail send` | tgbot |
| `tgline.py` | `line.json`, the agents that can be put through, connect, over, `skip.json` | tgaos, tgbot, tgstate |
| `tgctx.py` | `Ctx`: one run (env, state, bot, user, butler, the stop event) and tg's own words to the chat | tgaos, tgbot, tgstate |
| `tgletter.py` | a letter as one message: tag, text, the row in `sent.jsonl`, sending it (three HTTP 400s and it is dropped) | tgaos, tgbot |
| `tghold.py` | letters held while connected, sent after `/over`, each line change announced once | tgbot, tgletter, tgline |
| `tginbox.py` | the mailbox round: who a letter is from decides how it goes | tgaos, tgbot, tghold, tgletter, tgstate |
| `tgcmd.py` | the bridge commands `/connect /over /who /list /help` (table `COMMANDS`) | tgaos, tgbot, tghold, tgline |
| `tgpoll.py` | one long poll: text, replies and commands from the one chat | tgaos, tgbot, tgcmd, tghold, tginbox, tgline |
| `tgserve.py` | the serve loop (inbox round and long poll in turn, ends on `ctx.stop`), the one-per-folder guard | tgbot, tginbox, tgpoll |
| `tgcli.py` | `tg me`, `setup`, `send`, `line` | tgaos, tgbot, tgctx, tgline, tgpoll, tgstate |
| `tgproc.py` | tg as the proc X (aos-spec/proc via `lib/proc/proclib.py`): `X tg line [names]`, stop, taking the old state over once | tgbot, tgctx, tgline, tgserve, tgstate; aos `lib/` |
| `tg` | the entry: the commands, or the proc when run with no words and `AOS_PROC_SELF` | tgbot, tgcli (tgctx, tgserve, tgproc when needed) |
| `tg-up` | puts the line on a tree step by step; its steps in `tgup-lib.sh`, `tgup-node.sh`, `tgup-serve.sh`, `tgup-check.sh` | — |
| `butler-src` | makes the butler's source folder; the work in `butlersrc.py`; its system text is `butler-system.md` then `butler-system-hands.md` | butlersrc |
| `fake/` | tests: `fakeapi.py` (a fake Bot API), `test.sh` (files only) with its parts, `test-tree.sh` (a real tree, tg as a proc) with its parts | — |
