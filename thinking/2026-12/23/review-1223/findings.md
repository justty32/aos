The defects the review-1223 line found in the code committed on 2026-12-23, with the input, the effect and what was done; the table is in README.md.

# Findings

← [README](README.md) | R21 to R30: [findings-watch.md](findings-watch.md)

Line numbers are of commit 43a9bcaac unless said, before the fixes. "Ran": reproduced with the real code (requests faked, or in a scratch install). "Traced": read only.

## kernel and aos-boot

- **R1** `lib/proc/kernel/kernel:41-47`. `aos-kernel --log` (value forgotten) was one word that is not refused, so K became `./--log`: folder made, kernel started. The class of bug c664b6470 set out to close. Ran. Fixed: usage error, exit 2.
- **R2** same place. `aos-kernel ""` or `aos-kernel --log x ""` (an unset shell variable) served the current folder, because `abspath("")` is the cwd. Older than today. Ran. Fixed: usage error, exit 2.
- **R3** `lib/proc/kernel/aos-boot:111-114`. `aos-boot --log --help` or `--log --nope` took the option as the log's name and, with no root left, started the default root `~/aos/run/root`: the live tree. Older than today, outside the commits; fixed all the same because of what it starts. A `--log` value starting with `-` is refused, exit 2.
- **R4** `lib/proc/kernel/kernel:43`. The new "unknown option" line went to stderr only. `spec/base/call-help.md` ("help") puts the explanation of an unknown word on stdout, also for a program that is run, and every other error of this program is on stdout. Ran. Fixed, and the test follows.

## aos-peer-setup

- **R5** `tool/peer/peer-setup:230-245, 369`. With the link `<ports>/<machine>` removed, a rerun without `--under`/`--name` started a second agent for the same port under the root, exit 0. The page 01-setup.md says it stops before starting anything. Ran. Fixed: it looks through the tree for a proc whose `peer/conf.json` has this port's address and names it.
- **R6** same place. With the link pointing at a removed proc, it said "for the port that is there, give --under <root> --name peer-<machine>"; nothing was there, and following it started a second port. Ran. Fixed: it says the link is old, and where the port really is.
- **R7** `:209-219, 378`. "nothing changed" was printed after the ports folder and `.src/eca-peer-<machine>` had been written (a name taken by another proc; a stopped agent). Ran. Fixed: refusals come before the first write.
- **R8** `:127-138`. When `agent llm` of the running agent could not be read once, the rerun wrote an llm line without its `--eca-kernel` and said nothing: the port then runs uncounted. Traced. Fixed: it stops, exit 1, unless `--eca-kernel` is given.
- **R9** `:300-307, 319, 328`. `--repo --no-timer` took the option as the hub; `--window ""` counted as "no window", so reports went nowhere; `--name help` passed and was refused only by the kernel, exit 1, after writing. Fixed: exit 2, nothing done.

## llm-setup

- **R10** `tool/llm/llm-setup:125-137`. "It never starts a second X" did not hold: the list named through a symlinked folder, or X three kernels deep, was not seen, and a second X was started, exit 0. Ran. Fixed: any depth to 16, links compared by where they end.
- **R11** `:165-169`. The list was read only after X was started. A bad list left an X with no link, and a rerun without the options then started a second one. Ran. Fixed: the list is read before anything is started.
- **R12** `:128, 148-150`. With an old, stopped `llm-proxy` beside a running `llms/api-proxy`, a run without options advised `kernel start llm-proxy`: two X on one list. Ran. Fixed: it refuses, exit 2, and names the running one.
- **R13** `:146-153`. Any running proc of the given name was taken as X: `--name llms`, a plain kernel, got the link and `ext add llm`. Ran. Fixed: it must carry `agent`; else exit 1, nothing changed.
- **R14** options: as R9 (`--window ""`, `--name help`, an option taken as a value). Fixed.
- **R15** The program had no test. Fixed: `test/misc/p-llm-setup.sh`, 10 cases.

## spec-zh

- **R16** `wf/tools/spec_zh_call.py:67-71`. With neither proxy in the tree it returned the old path unchecked, and each page failed with a general `llm call exit ...`. Today's rule asks for one line when neither place exists. Ran. Fixed, with `wf/tools/test_spec_zh_call.py`.

## aos-top -q

- **R17** `lib/proc/top/aos-top:47-59`. The first place whose folder exists won, even when that eca kernel was stopped. With `llms/eca-kernel` stopped and the old one running, only the stopped one was asked. Any failed or unreadable `queue` answer gave an empty set and no line, so agents waiting for a slot looked as if none waited. Ran. Fixed: the places are asked in order, the first that answers counts; when none does, one line each on stderr.
- **R18** `:27`. The two places were constants with no option, against today's rule. Fixed: `--eca-kernel <K>`, the name eca-llm, eca-run and peer-setup use already.
- **R19** `test/misc/p-top.sh`, `queue-old-no-note` checked only that stderr is empty, so it passed when the old kernel was never read. Fixed: a slot wait is checked at the old place, and with the new one stopped.
- **R20** `:58-70`. Queue callers were compared as text with the paths under `<kernel>` as typed, so a symlinked `<kernel>` showed no slot waits. Older than today. Traced. Fixed: compared by real path.

## The same class elsewhere

64 programs in lib and tool were read, plus the `.exec` files. None takes a bare `--help` as a root. What is left:

| Program | Input | Effect |
|---|---|---|
| `lib/base/cmd/aos` req, `aos_call.py` (cause: `base/req/aos_req.py:22`) | `aos req "" ctl stop` | `""` becomes the cwd: the request goes to the proc of the folder you stand in |
| `lib/agent/fork/aos-fork:30` | `"" ID NEW --apply` | the same: forks in the cwd's kernel |
| `lib/agent/eca/claude/eca-usage:120`, `lib/agent/wca/webchat-llm:90` | `""` | the same: types into, or sends through, the cwd's screen |
| `tool/p9ft/p9ft:104` | `""` as the mountpoint | mounts over the cwd when it is empty |
| `lib/base/cmd/aos_ops.py:86, 113` | `aos write --append f` | the unknown option is dropped and `f` is overwritten |
| `lib/agent/attention/me:133`, `lib/llm/userstate.py:54` | `me afk --help` | sets the user's away state, with the note `--help` |
| `tool/peer/peer:56-61` | `hold --help` | holds sending, with `--help` as the reason |
| `lib/llm/human-llm:23-30` | `--desk --model x` | makes a desk folder `./--model` |
| `tool/quotes/lib/aos_quotes/store.py:23` | `quotes --root "" append` | writes to the repo's own quotes |
| `lib/agent/butler/mail_copy:32` | `/butler --help` | `--help` becomes the topic |
| `lib/base/aos_log.py:107` (`log_name_why`) | `kernel exec --log --help ...`, `aos-kernel --log --help K` | a log file named `--help`; the spec allows the name |

Second pass: all fixed in 7eb38b974 (test: `p-empty-words.sh`, spec tests `cmd-main.sh`, `cmd-req.sh`), except:

- `eca-usage ""`: eca-bg-fix-1223 held `lib/agent/eca` at the time. Fix: refuse an empty X before `os.path.abspath`.
- `me afk --help`, `hu afk --help` (`userstate.py`): the word is a free note, kept as given by the spec, not a root or a name; me-hu-1223 is redesigning both commands.

## Left as they are

- `peer-setup` killed between starting the agent and making the link: the new agent has no `peer/conf.json` yet, so R5's search does not see it. A rerun with the same options repairs it; one with other options would start a second.
- `spec_zh_call.live_proxy` takes a stopped `api-proxy` before a running `llm-proxy`; the call then fails and says why.
- `install/docs/05-eca-kernel.md` still starts the eca kernel right under the root. That works and is found, but it is not where this machine has it now.

## Checked, no defect

992f6437b (money basis enum, `aos_stat_type.py` split), ce317a3af (5 s for each cost program, the running program ended on SIGTERM), 43a9bcaac (llm README split): read with their callers.
