This file contains details of eca kernel rules in main; each section uses the corresponding rule's heading.

# kernel: details

← [kernel](readme.md)

K is the endpoint of the eca kernel.

## K is a proc

K has the list in the instance like any object (see "The list in the instance" in aos-spec/base/ext), as the llm kernel has.

- What K's level carries is `eca-kernel`: registered in `K/meta.json` once `K/eca-kernel/.sock` is open. On the first start `"ext"` and `"ext-original"` are both `["eca-kernel"]`.
- `K ext ls` prints `eca-kernel`, and `ext add eca-kernel` says it is carried already: exit code 0. `ext add` cannot take on anything else, and `ext rm eca-kernel` cannot take it off: exit code 1, nothing done.

## Which eca kernel is asked

- Named, but K cannot be reached there (no K at that path, K stopped, a path that is not K): see "When the eca kernel cannot be reached" in main.
- Changing it is `X agent llm set …` like any llm line.

## eca-kernel status

A stale `K/eca-kernel/status` left after a forced kill such as SIGKILL is not handled. If `K/state` is absent, do not trust `K/eca-kernel/status`.

## take

- `<cli>`: 1 to 64 characters, lowercase letters, digits, and `-`, not starting with `-`.
- `--from <name>`: as the name in "llm call --from" in the details of aos-spec/llm/kernel (1 to 3840 bytes of UTF-8, with no TAB, newline, or other control character; a space may be in it). The refusal names the limit and the length it got.
- A flag may come anywhere among the words, as `--how screen` or `--how=screen`; after `--` every argument is a word.
- The key is one word without blanks, new for each slot given; only the slot line shows it.
- The call is wrong (2): not exactly one `<cli>`, a `<cli>` not of that form, `--how` other than `turn` or `screen`, an unknown flag, a flag without its value, a `--from` not of that form. Nothing is queued.

For example, a caller that has to wait gets nothing on stdout until its turn, then:

```
slot 12 3f9a0c1d2e4b5a69
```

## adopt

- Reasons for 1: the number is not in the line (it ended, or was never given); it is waiting, an orphan, or being returned; the key is not that slot's; K is stopping; with another `--how`, a limit that would make a `take` of that how wait or refuse it, or a broken table.
- `--how` the same as the slot's: as without it, the limits are not asked.
- The call is wrong (2): not exactly two words, `<number>` not a whole number from 1 up, `--how` other than `turn` or `screen`, an unknown flag.

## stdout on non-zero

An example of K's own reason, for `take --nowait` when it would have to wait:

```
eca kernel /home/u/aos/run/root/kernel/procs/eca-kernel: no slot now (--nowait): limit 1 (running all now cli claude): used 6, max 5
```
