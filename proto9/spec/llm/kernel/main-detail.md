This file contains details of llm kernel rules in main; each section uses the corresponding rule's heading.

# kernel: details

← [kernel](readme.md)

L is the endpoint of the llm kernel.

## L is a proc

L has the list in the instance like any object (see "The list in the instance" in aos-spec/base/ext), as a kernel has its own list in aos-spec/proc/kernel.

- What L's level carries is `llm`: registered in `L/meta.json` once `L/llm/.sock` is open. On the first start `"ext"` and `"ext-original"` are both `["llm"]`.
- So `L/llm` is L's llm aspect folder (see "What an aspect folder is" in aos-spec/base/ext).
- `L ext ls` prints `llm`, and `ext add llm` says it is carried already: exit code 0. `ext add` cannot take on anything else, and `ext rm llm` cannot take it off: exit code 1, nothing done.
- When an object carries llm (see [as-llm.md](as-llm.md)), that object's own list names `llm` beside its other domains; the llm kernel does not write it a second time.

## llm status

A stale `L/llm/status` left after a forced kill such as SIGKILL is not handled. If `L/state` is absent, do not trust `L/llm/status`.

## Model list

- In a list file, resolve relative paths from its folder; when the file is a link, from the folder of the file it points to.
- When another llm is behind a name, that program and its arguments are written per "Programs to run later" in aos-spec/base/req; in a list file they follow "Written in a file" there, and a replaced word is not joined to that folder.
- Skip entries that violate this spec (for example key-file permissions or preset names) and write one line to L's log. Still start L.

## llm models

- Join several kinds taken or returned with `,`.
- In `-j`, `"media"` and `"media_out"` are empty arrays when there are no kinds; the keys are still present. Example:

```
{"name": "smart-and-can-see-image", "media": ["image"], "media_out": [], "about": "strong, takes pictures"}
```

## llm call asks the model once

If the caller must record its llm as a program, record this request-sending program:

```
$AOS_HOME/bin/aos req /abs/L llm call <preset>
```

Without a preset:

```
$AOS_HOME/bin/aos req /abs/L llm call --model <name> [flags...]
```

L's endpoint may be written as the replaced word `$AOS_LLM_KERNEL` (see "Words with $" in aos-spec/base/req), so the same line works in different trees:

```
$AOS_HOME/bin/aos req $AOS_LLM_KERNEL llm call --model <name>
```

- `AOS_LLM_KERNEL`: the endpoint of the llm kernel to use, an absolute path. It is in the env of the side that runs this line.
- When that side is a proc, give it at start: `exec --env AOS_LLM_KERNEL=<endpoint>` (see "exec --env" in aos-spec/proc/kernel). If it is in the env of the kernel above, everything that kernel starts carries it.
- If it is absent from the env, empty, or not an absolute path, the line cannot be called (see "Cannot be called, and ran and failed" in aos-spec/base/req). The side that runs the line checks this when it replaces the word, without waiting for the request-sending program to connect.

## llm call flags

Check flag support after combining preset flags and call flags.

## llm call --from

- The name is 1 to 3840 bytes of UTF-8 with no TAB, newline, or other control character. A space may be in it. It may be a word or the caller's endpoint. This covers `"agent"` in stdin and the `--from` of a button too.
- Why 3840: a path on Linux has at most 4095 bytes, and 255 are left for what stands behind a root.
- The refusal names the limit, and the length a too long name has.
- An agent's line needs no `--from`: the agent puts its endpoint in stdin as `"agent"`. A line that still has `--from` works, and `--from` wins.
- A caller in a box that comes through the door is named by its box, whatever it says (see [door.md](door.md)).

## Images in llm call

- L opens the files with its own rights, not the caller's, and checks them before it sends (see "Do not drop images silently" in aos-spec/llm/media and aos-spec/llm/impl).
- When L is confined in a namespace (see aos-spec/proc/ns), L must be able to read the folder where the caller puts images; otherwise the file counts as unreadable. Likewise, a caller confined in a namespace must be able to read images written behind L.
- A model's record of returning images is only for `llm models`: L always passes back images returned from behind, per "Do not drop returned images silently" in aos-spec/llm, and does not block them by that record.
- For a model recorded as returning images but not taking them, an assistant message with images in history is still not sent, as for any model not recorded as accepting images.

## llm call exit codes

Reasons for 1: a called endpoint failed (a non-zero code other than 2 and 3 that the implementation does not preserve), the upstream reported "too fast", or L is stopping.

Reasons for 2:

- Invalid argv.
- Unknown preset or model.
- Neither a preset nor `--model` was given.
- Unknown or unsupported flag.
- History has images, but the model is not recorded as accepting images.
- `"system"` or a `"text"` is not a string.
- `"history"` is not a list of objects.
- An image cannot go.
- stdin is over a size or time limit of the implementation.
- stdin is not a JSON object.
- `"agent"` in stdin is present but not a name as in "llm call --from" (1 to 3840 bytes, no TAB, newline, or other control character).
- A called endpoint returned 2: it says the call is wrong, for example a flag passed to it that it does not know.

## stdout on non-zero

An example of L's own reason:

```
llm kernel /home/u/aos/run/root/kernel/procs/2: unknown preset "x"; presets: fast, strong
```
