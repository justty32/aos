The mail harnesses of proto9/test: what each checks; run them with proto9/test/run (see [../README.md](../README.md)).

# proto9/test/mail

| Name | Files | What |
|---|---|---|
| mail | mail.sh | Letters need only id/from/to/title; other keys are kept; `send --status` exits 2; `re letter` in `show` names the answered letter or is absent; `show` prints one line a key, a forged line in a letter is not one; `at local` is the time in local time; `send`'s flags in the help one level up. Boots `<work>/mail/r` |
| mail-pointer | pointer.sh, pointer-fake.py | `.sock` a pointer file: `mailput.put_to` and `mail-exec` hand the letter over TCP; a dead port, no "ok", a plain file: spooled. `mail-exec` at a unix `.sock`: queue full: 126, nothing spooled; left behind: spooled. No kernel |
