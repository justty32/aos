This file covers the branch "how to lay out the endpoint's top level" of the request spec: which names the endpoint's top level should hold, with everything else in each domain's folder; the checker is called aos-layout-check.

# req: how to lay out the endpoint's top level

← [req](readme.md)

Endpoint: see "What a request is" in main; below, X is the endpoint. metatable, `.aosm`, `.decl` and `.cost`: see aos-spec/base.

## Wrap the endpoint's top level

The top level under endpoint X (`X/<name>`) should hold only these:

- The request format's own names: `.sock`, `.in`, `.out`.
- Metatable files of the base operations (see "File names and lookup" in aos-spec/base).
- `.aosm`, `.decl` and `.cost` (aos-spec/base).
- Names from aos-spec/proc: `state`, `log`, `src`.

Other domains' things should go under `X/<domain>/`.

This rule is a suggestion. A domain's spec can be stricter than this rule (for example, by saying all its things go under `X/<domain>/`); in that case, follow that domain's spec.

The program that checks whether an endpoint is wrapped is called aos-layout-check. For anything that does not follow this rule, aos-layout-check gives only a note; it is not an error.

## Details

### Wrap the endpoint's top level

- Names from aos-spec/proc also include `status` (an alias of `state`), and proc's subcommands `ctl` and `cwd` when they are laid out as files or folders.
- `X/<domain>.sock`, `X/<domain>.in`, `X/<domain>.out` are alternative spellings of `X/<domain>/.sock` and so on (see "Alternative spelling" under "Two ways to send a request" in main), and count as inside `X/<domain>/`.
