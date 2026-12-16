This file is the branch "Keys" of the llm kernel: keys stay on L's side, where they never appear, masking before replies go back, and how keys reach another llm behind a name; details at the end of the file.

# kernel: keys

← [kernel](readme.md)

Model list, model names: see main. Run (exec): see aos-spec/base. Below, L is the endpoint of the llm kernel.

## Keys stay on L's side

L reads keys from its own env, or from a file named when the model is recorded.

- That file is readable only by its owner (on unix: mode 0600).
- A key read from env is removed from L's own env after reading. Hooks L calls cannot get keys.

## Where keys never appear

Keys never appear in: argv, stdin, stdout, state, log, any file under `L/llm/`.

L has no subcommand that takes or prints keys.

## Masking keys

Before errors and output from behind are passed to the caller, any string equal to a key is replaced with `***`.

## Keys for another llm

When a name leads to another llm, that llm is always a program: L runs it (see "exec" in aos-spec/base) and passes the key through env, not in the arguments of the record.

To connect an llm that accepts requests, record a program that sends requests. Then the key is on the other side, and L does not give it.

## Keys only guard against mistakes

Agents, tools, and hooks that call L by the rules cannot touch the keys. Programs under the same user account can still read that file and L's env; to stop them, use the runtime environment.

## Details

### Keys stay on L's side

- On a system whose files have no permission bits (Windows), "readable only by its owner" means no other account can read the file; how L checks this is up to the implementation.
- It is suggested not to put the key file under any endpoint.
- kernel's `exec` passes the kernel's env to every proc it starts (see aos-spec/proc/kernel): do not put keys in the env of the kernel that starts L; use the key file.
