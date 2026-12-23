This file is the "standard" branch of the attention spec: the user's standard an item must meet, what is rejected and what is only noted as costly, the language rule, the order of the queue, the size of a batch, and the limits.

# attention: the standard

← [attention](readme.md)

The item, `ask`, `notify`, `check`, exit codes: see [main.md](main.md). `next`: see [main-user.md](main-user.md). `limits.json`, the three kinds of readings, `then`, exit 5, a broken table: see aos-spec/impl/std/limit. Below, U is the node that carries attention.

## Two files

The standard and the limits are two JSON files in `U/attention/`: `standard.json` and `limits.json`. Both are the user's: an implementation ships defaults that reject on form only and block nothing, and the node's own files tighten them.

- `standard.json` is laid over the shipped one key by key. An unknown key breaks it.
- `limits.json` replaces the shipped table whole (aos-spec/impl/std/limit).
- Both are read at every call: a change takes effect at the next one.
- A broken file blocks everything it governs: `ask`, `notify`, `check`, `record` and `next` exit 1 and say which file and why. `status`, `ls`, `get`, `listen`, `limit ls` still answer.

## Rejected: bad format

An item that breaks one of these rules is not taken. The call exits 2 and prints one line a rule broken, all of them at once, each `bad format <rule>: <what is wrong>`, then one `fix:` line saying what to do.

| Rule | Broken when |
|---|---|
| `json` | stdin is not one JSON object, a key is unknown, a value has the wrong type |
| `title` | no title, more than one line, wider than the standard allows |
| `lang-zh` | the standard asks for Chinese and a field is not (see "The language rule") |
| `figure` | a figure type that is not known, a TAB, a line wider than the standard allows |
| `options` | a `decide` without 2 to 4 options each with `key`, `text`, `then`, or without a `recommend` that is one of the keys |
| `steps` | a `do` without 1 to 5 steps |
| `detail` | `detail` is not the absolute path of a readable file, or the file is too large |

Which rules there are is fixed in this version: another set needs new code. The node's `standard.json` sets the widths, the largest `detail` file, and the language rule (on or off, and its share). The counts of options and steps are not settable yet. No model is asked, so the same item under the same standard is always judged the same, and `check` tells beforehand.

## Costly: note

An item that is well formed but dear to read is taken, and the caller is told with `note <name>: ...` lines. In the default order, noted items go behind others of the same level.

| Note | When |
|---|---|
| `lang-hant` | simplified characters where the standard asks for traditional ones |
| `no-figure` | much text and no figure |
| `no-detail` | much text, or a `review`, with no `detail` file |
| `long` | more lines of text, or a taller figure, than the standard says |
| `terms` | too large a share of words in another language |
| `words` | words the user asked not to hear |
| `long-line` | a long run with no punctuation |
| `translated` | the item had to be translated for the user (see the branch butler) |

## The language rule

When the standard asks for Chinese (`"lang": {"need": "zh", "share": 0.6}`), each of title, text, why, and every option's text and then is judged by itself:

- Count Chinese characters as one each. Count each run of another language's letters as one word. Do not count: anything inside backticks; a run that holds a digit or one of `_ / . : = $` (a name, a path, a number); punctuation and blanks. Punctuation at either end of a run is not part of it, except one of those characters at its start: `done.` and `Note:` are words, `/p`, `.env` and `$HOME` are names.
- The field passes when Chinese is at least the share of what was counted. A field with nothing counted passes, but the title must hold at least one Chinese character.

The share is per field so that one Chinese title cannot carry an English body. A shipped standard asks for no language.

## What a reading counts

`cost` on stdout, and the limits, use these numbers of one item:

| Name | What |
|---|---|
| `chars` | characters of text, options, why and steps, counted as the language rule counts (a Chinese character 1, a foreign word 1, code 0); a figure counts only when most of it is Chinese text |
| `lines` | lines of the text |
| `terms` | words of another language |
| `figures`, `options` | how many |

## The order

This order is a default, not a rule for every attention. It shows only in the batches `next` gives; `ls` does not follow it. Not settable yet: `standard.json` has no key for it, so another order needs new code.

Each time a batch is taken the waiting items are ordered by these, the next one deciding only among equals:

- level: high, normal, low;
- well formed and not noted before marked or noted ones;
- with a `--by` before without, the nearer first;
- fewer `chars` first;
- with a figure first;
- first come first.

Then items of one `--topic` are moved next to the first of them. This order asks no model and does not depend on who sent the item.

## A batch

One `next` gives at most a number of asks, a number of notes, and a number of `chars` in all (shipped: 3, 5, 500); the first item always goes in. Low notes are only counted. `--more` multiplies the three by a factor (shipped: 3).

## The limits

`limits.json` follows aos-spec/impl/std/limit. The readings attention measures:

| Reading | Kind | What |
|---|---|---|
| `chars`, `lines` | per call | of this item |
| `waiting` | held | asks not yet answered |
| `asks`, `notes`, `high`, `do` | used | items taken, of each sort |
| `chars_used` | used | `chars` of the items taken |
| `tr_chars` | used | characters translated for the user on this sender's account |

What an item adds to `asks`, `notes`, `high`, `do` and `chars_used` is known beforehand, so they are judged including this item, and exactly `max` is allowed ("Judging" in aos-spec/impl/std/limit). `tr_chars` is judged on what is already measured.

`who` is `all` or `each` (each asker, by `--origin` when given, else `--from`). A blocked call exits 5 with the first line of aos-spec/impl/std/limit; `then: wait` is treated as `refuse`: attention's own choice today, not settable yet. attention never lowers a level or shortens an item to make it fit: the caller does.
