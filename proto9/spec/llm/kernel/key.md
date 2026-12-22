This file is the "Keys" branch of the llm kernel spec: storage, prohibited locations, masking, and passing keys to another llm; details are at the end.

# kernel: keys

← [kernel](readme.md)

Model list, model names: see main. Run (exec): see aos-spec/base. Below, L is the endpoint of the llm kernel.

## Keys stay on L's side

L reads keys from its own env or a file specified in the model record.

- Only the owner may read that file (on unix: mode 0600).
- Remove keys read from env from L's own env afterward. Hooks called by L cannot get them.

## Where keys never appear

Never include keys in argv, stdin, stdout, state, log, or files under `L/llm/`.

L has no subcommand that accepts or prints keys.

## Masking keys

Before forwarding errors or output from called endpoints, replace any string equal to a key with `***`.

## Keys for another llm

An llm behind a model name is always a program. L runs it (see "exec" in aos-spec/base) and passes the key in env, not recorded arguments. The name of the environment variable carrying the key does not start with `AOS_` (see "Words with $" in the details of aos-spec/base/req).

For an llm accepting requests, record a request-sending program. The key then stays on the other side; L does not supply it.

## Keys only guard against mistakes

Agents, tools, and hooks using L as specified cannot access keys. Programs under the same account can still read the key file and L's env. Use the runtime environment to prevent that.

## Details

### Keys stay on L's side

- On systems without file permission bits (Windows), "readable only by its owner" means no other account can read it. How L checks this is up to the implementation.
- Recommendation: keep key files outside endpoints.
- A kernel's `exec` passes its env to every proc it starts (see aos-spec/proc/kernel). Keep keys out of the env of the kernel starting L; use a key file.

### Masking keys

- In output that is JSON, also look inside each string and object key as it reads once decoded: an escape such as `\u0031` must not hide a key. If one holds a key, write the JSON again with that string masked. Leave other output as it is.
- An object key that is one of the llm reply's own field names (`text`, `calls`, `usage`, and so on) stays as it is, also when a short key is part of it: the name is public, and without it the reply cannot be read.
- A key found in JSON outside every string: inside a number, that number becomes a masked string, so the JSON stays valid; anywhere else, the whole output becomes one placeholder line. Whether output is JSON is judged on the text as it came.
