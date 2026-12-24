This file contains the details of the mail spec; each section uses the corresponding rule's heading from main.

# mail: details

← [mail](../readme.md)

## put

- `"title"` must be one nonempty line without TAB or other control characters.
- If present, `"topic"` must be a string: one nonempty line of at most 80 characters, without TAB or other control characters.
- `"from"`, `"to"` and, if present, `"reply_to"` must be strings without TAB, line breaks or other control characters.
- Do not check other keys' formats or compare `"to"`. Keys not named in "Letters" are kept as they are.

## When R is running or stopped

Do not recheck stored letters for control characters when taking them into the mailbox. Mailbox `"title"`, `"topic"`, `"from"`, `"to"` and `"reply_to"` values may therefore contain control characters; `ls` prints these as spaces, and so does `mail_notify` with the title and topic.

## Box and spool limits

A mailbox takes no new letter while it holds 2000 unread ones, or would hold over 32 MiB of unread letters (their JSON); letters put meanwhile are refused by a running agent and wait in the spool of a stopped one. A sender puts nothing into a spool already holding 2000 entries, or over 32 MiB with this letter.

`X/agent/mail/limits.json` `{"letters": N, "bytes": N}` sets both numbers for the mailbox and for each spool: whole numbers, 0 or more; a missing key keeps its default. It is read at each use. It may lie in a shut-in agent's folder, so it is read with no link followed below X, only as a plain file of at most 4096 bytes. A wrong file is not used: the defaults are, and X writes one line in its log. The limit of one letter (1 MiB) does not change.

Letters taken in from a spool are counted after each one, so they may go over the bytes by one letter. A sender shut in that sees only R's `door`, not `R/agent/mail`, uses the default numbers for the spool. In a box `agent/mail` is read-only: X's file is written from outside.

## send

The `-j` JSON:

- send fills in `"id"`, `"from"`, and `"at"` itself; a JSON object with any of them is refused (non-zero exit code, English explanation on stdout, nothing sent).
- `"to"` in the JSON means the same as `--to`. Give `"to"` only once, not through both `--to` and JSON `"to"`; likewise `"re"` (not both `--re` and JSON `"re"`).
- Every other key goes into the letter unchanged, whatever its value.

## Replies and topic in send

- `--re` accepts only received letters. If the number identifies a sent letter, return a non-zero exit code and explain in English on stdout.
- `--re` cannot find a letter already read and removed. To reply, use `--to` and include `"re"` in the `-j` JSON yourself.

## ls

One letter per line:

```
number TAB in|out TAB new|seen|- TAB other side TAB at TAB title
```

For a letter without `"at"`, print `-` in that column. For a letter with `"topic"`, add one column after the title: TAB topic. Omit it otherwise. Print control characters in every column as spaces to preserve the column count.

## show and rm

- `show`: one "key: value" per line: first the keys of "Letters" that are present (`id`, `from`, `to`, `at`, `title`, `topic`, `re`, `reply_to`), then every other key, with a value that is not a string written as compact JSON; the body last. `-j` prints the letter unchanged.
- If `"re"` identifies a letter still in the mailbox, print an extra line with its number and title.

## mail_notify

An example line:

```
[mail] 2 new: #7 from main/repo-aos/main (/…/run/main/kernel/procs/repo-aos/kernel/procs/main) [dept-1212]: <title>; #8 from bob (/…/bob): <title>. Read: mail show <n> (gone after reading; add --keep to keep it). Reply: mail send --re <n>.
```

- The example is for an agent without the tools `mail_show` and `mail_send` (`X agent tools ls`), which reads its mail with commands. A model that has both tools may have no shell, so it is told the tools: `Read: call mail_show with n = <n> and keep = true (without keep it is gone after reading). Reply: call mail_send with re = <n>.` With a single letter in the line, write its number for `<n>`.
- Write the sender as a short name, followed by the full, unshortened endpoint in parentheses. The short name: the one path part just before the first `kernel/procs` in the endpoint (only that part, not the whole prefix), followed by the part after each `kernel/procs`, joined with `/` (`main/repo-aos/main` above). If there is no `kernel/procs`, use the last two parts.
- If the letter has `"topic"`, write `[topic]` after the sender. Print control characters in title and topic as spaces.
- If there is `"unread"`, append `N unread from before:` with one item per letter in the same format. If `"letters"` is empty, print only this part.
