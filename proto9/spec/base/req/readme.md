This file is the aos request spec: write argv and stdin to an object whose process accepts them (`.sock`, `.in` / `.out`), then read back the reply and exit code.

# req: the request spec

← [base](../readme.md)

One request = endpoint + argv + stdin, giving a reply and an exit code. The endpoint is an object with a process accepting requests on its `.sock` (or `.in` / `.out`). The reply is sent frame by frame; the last frame is the end frame, carrying the exit code.

This spec is for programs that send, accept, or forward requests.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | What a request is, two ways to send a request, each domain says where it accepts requests, exit codes and frames, only argv and stdin go with a request, no falling back between run and request, the bundled program is a wrapper |
| Details | [main-detail.md](main-detail.md) | Edge cases of two ways to send a request: the two kinds of sock, blanks and quotes in the first line, the end of the input, the order of alternative spellings, cleanup, cannot connect |
| Details | [main-detail-frame.md](main-detail-frame.md) | Edge cases of exit codes and frames: how frame headers are written, forwarding, the English line on an incomplete reply |
| Branch | [later.md](later.md) | Programs to run later: the `<target> [argv...]` registered first and run once each time by the side that took it; words with `$`, registered by a request, written in a file, a registered program is always run, cannot be called versus ran and failed, timeout and cancel |
| Details | [later-detail.md](later-detail.md) | Edge cases of later.md: whose env is used, how listing prints, single quotes in a shell, what counts as "cannot be called" |
| Branch | [top.md](top.md) | Which names the endpoint's top level should hold; the checker layout-check |
| Implementation | [impl.md](impl.md) | Not required by the spec: reaching a unix socket with a long path, seeing that a caller went away, non-ASCII characters in a JSON-string argument |
| Declaration | [decl.json](decl.json) | The decl file of this interface, `aos-spec/base/req`: X answers `help` to a request. The pages above say what it means |
| Declaration | [decl/](decl/) | More decl files of this interface, one per page checked (`main`): X is a socket, has `.sock`, or `.in` and `.out` FIFOs; the reply to an unknown word is complete |
| Test | [test/](test/) | Checks run with `--test`, against a fake endpoint (`fakeep.py`): frames and codes, the first line, pointer files, the order of the spellings, no falling back |

Runnable files: the scripts and `fakeep.py` of `test/` (run only with `--test`). The implementation that sends requests is outside the folder, in the aos command in `proto9/lib/base/cmd/`; layout-check is in `proto9/lib/base/req/layout-check`.
