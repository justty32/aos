The eca harnesses of proto9/test: what each checks; run them with proto9/test/run (see [../README.md](../README.md)).

# proto9/test/eca

| Name | Files | What |
|---|---|---|
| eca-peek-llm | peek-llm.sh | `eca peek status` a2a line while the llm line points at a missing eca-llm: `a2a: off (…cannot be called…)`, a say ends in `waiting: … llm failed`, the stub `claude` (first on PATH, never a real CLI) is not run; with the line fixed: `a2a: on, wait 30 s`. Boots `<work>/eca-peek-llm/r` |
| eca-kernel-line | kernel-line.sh | An eca-llm line with `--eca-kernel K` is counted by eca kernel K: with a stub `pi` (first on PATH, never a real CLI) and a limit of one `pi`, the call holds the slot (`eca-kernel queue`), a `aos-eca-run --eca-kernel K --nowait` then exits 75 with one `eca-run: ` line, the call answers and leaves one ledger line; a line without `--eca-kernel` runs at once and is not counted; a relative `--eca-kernel` exits 2. Boots `<work>/eca-kernel-line/r` |
