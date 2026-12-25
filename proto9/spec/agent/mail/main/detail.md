This file contains the details of the mail spec; each section uses the corresponding rule's heading from main.

# mail: details

← [mail](../readme.md)

## put

- `"title"` must be one nonempty line without TAB or other control characters.
- If present, `"topic"` must be a string: one nonempty line of at most 80 characters, without TAB or other control characters.
- `"from"`, `"to"` and, if present, `"reply_to"` must be strings without TAB, line breaks or other control characters.
- Do not check other keys' formats or compare `"to"`. Keys not named in "Letters" are kept as they are.
- The whole letter is nested at most 100 deep, each object and array counting one ("JSON from outside is at most 100 deep" in aos-spec/impl). This is checked for a letter found in a spool too.

## When R is running or stopped

Do not recheck stored letters for control characters when taking them into the mailbox. Mailbox `"title"`, `"topic"`, `"from"`, `"to"` and `"reply_to"` values may therefore contain control characters; `ls` prints these as spaces, and so does `mail_notify` with the title and topic.

## Box and spool limits

A mailbox takes no new letter while it holds 2000 unread ones, or would hold over 32 MiB of unread letters (their JSON); letters put meanwhile are refused by a running agent and wait in the spool of a stopped one. A sender puts nothing into a spool already holding 2000 entries, or over 32 MiB with this letter.

One sender gets only a share of both numbers, so it cannot fill the box for the others: a quarter of the letters (at least 1) and a quarter of the bytes (at least 1 MiB, so that one whole letter fits). A letter over its sender's share is refused by a running agent; a sender puts none over its share into a spool, and one found there stays until some of that sender's letters are read.

Whose share a letter counts in: for a caller of a running agent that is shut in (aos-spec/proc/ns) and whose box the agent can see, the instance that box belongs to, whatever `"from"` says; otherwise `"from"`, which nobody checks. So the share holds back a sender that says who it is, not a program that writes other names or writes files into the spool folder itself.

`X/agent/mail/limits.json` sets the numbers for the mailbox and for each spool; a missing key keeps its default:

| Key | Default | What |
|---|---|---|
| `letters` | 2000 | unread letters in the mailbox, entries in a spool; a whole number, 0 or more |
| `bytes` | 33554432 | their bytes; a whole number, 0 or more |
| `sender_letters` | a quarter of `letters`, at least 1 | those of one sender; a whole number, 0 or more |
| `sender_bytes` | a quarter of `bytes`, at least 1048576 | the bytes of one sender; a whole number, 0 or more |
| `idle_seconds` | 5 | how long a caller of `door/.sock` may send nothing before its whole request is there; over 0, at most 10 |

It is read at each use. It may lie in a shut-in agent's folder, so it is read with no link followed below X, only as a plain file of at most 4096 bytes. A wrong file is not used: the defaults are, and X writes one line in its log. The limit of one letter (1 MiB) does not change.

Letters taken in from a spool are counted after each one, so they may go over the bytes by one letter. A sender shut in that sees only R's `door`, not `R/agent/mail`, uses the default numbers for the spool, those of one sender too. In a box `agent/mail` is read-only: X's file is written from outside.

`door/.sock` answers 32 calls at once and gives each 10 s for its whole request. A caller that sends nothing for `idle_seconds` is cut off. When all 32 places are taken, a new call gets the place of the oldest one that is still sending after 1 s; when there is none, the new one is closed unread and its sender is told that R is busy.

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

For a letter without `"at"`, print `-` in that column. For a letter with `"topic"`, add one column after the title: TAB topic. Omit it otherwise. Print control characters in every column as spaces to preserve the column count. In `ls -j`, when a letter carries keys of its own named `n`, `dir` or `seen`, the mailbox's own values win; `show -j` has the original.

## show and rm

- `show`: one "key: value" per line: first the keys of "Letters" that are present (`id`, `from`, `to`, `at`, `title`, `topic`, `re`, `reply_to`), then every other key, with the body last. A value that is not a string, or that has control characters or line separators, is written as compact JSON on the one line; so is a key that has them, or that could be read as something else (`:` or `"` in it, a blank at an end, empty, or `n`, `dir`, `re letter`, `at local`, which are lines of show itself). `-j` prints the letter unchanged.
- After the keys come `n:` and `dir:`, then the body as `text:`, which is always last: everything from there to the end is the letter's text. When a later line of the text looks like a header line, the text starts on the next line after `text: (all N lines below, to the end)`. Control characters in the text other than TAB and line breaks are printed as spaces.
- After `at:`, print an extra line `at local: <the same time in local time, with the time zone>`, written as `timer ls` writes times (`2026-12-25T13:39:00+08:00`). Print none when `"at"` is not written as "Letters" says.
- Print an extra line `re letter: #<number> <title>` when the letter it answers is still in the mailbox. `"re"` is the id its sender's side gave, so:
  - in a received letter, it is the number of a letter sent from here (only one that went to this letter's `"from"`, or any one for a failure letter of a port);
  - in a sent letter, it is the `"id"` of a letter received (wherever the reply was sent), not a number of this mailbox.
- When it is not known which letter it is, print no such line.

## mail_notify

An example line:

```
[mail] 2 new: #7 from main/repo-aos/main (/…/run/main/kernel/procs/repo-aos/kernel/procs/main) [dept-1212]: <title>; #8 from bob (/…/bob): <title>. Read: mail show <n> (gone after reading; add --keep to keep it). Reply: mail send --re <n>.
```

- The example is for an agent without the tools `mail_show` and `mail_send` (`X agent tools ls`), which reads its mail with commands. A model that has both tools may have no shell, so it is told the tools: `Read: call mail_show with n = <n> and keep = true (without keep it is gone after reading). Reply: call mail_send with re = <n>.` With a single letter in the line, write its number for `<n>`.
- Write the sender as a short name, followed by the full, unshortened endpoint in parentheses. The short name: the one path part just before the first `kernel/procs` in the endpoint (only that part, not the whole prefix), followed by the part after each `kernel/procs`, joined with `/` (`main/repo-aos/main` above). If there is no `kernel/procs`, use the last two parts.
- If the letter has `"topic"`, write `[topic]` after the sender. Print control characters in title and topic as spaces.
- If there is `"unread"`, append `N unread from before:` with one item per letter in the same format. If `"letters"` is empty, print only this part.
