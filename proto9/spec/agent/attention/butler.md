This file is the "butler" branch of the attention spec: what changes when the user node has a butler: letters wait for its note, asks are copied to it, and it may answer a plain fact for the user.

# attention: with a butler

← [attention](readme.md)

The item, `listen`, the states: see [main.md](main.md). "Letters are passed on", "Spoken rounds are passed on": see the branch [as-attention.md](as-attention.md). Notes and marks on an item: see the branch [standard.md](standard.md). Letters, `re`, `topic`: see aos-spec/agent/mail. Below, U is the node that carries attention and B is its butler.

## With a butler

A butler is an agent under the user node that reads what is sent to the user first: it sorts, shortens, translates, and writes the user a note about each thing worth the user's time. attention does not need one. When one is named (or a proc called `butler` runs under U), attention works with it by letters only:

- attention never asks the butler anything and never waits for it longer than a fixed time;
- what the butler says reaches attention as a letter, and is tied to what it is about by that letter's `re`, never by its words;
- a butler that is stopped, slow or wrong only makes items arrive marked `unscreened`: nothing is lost.

## Letters wait for the note

A letter to U is copied to B by a hook outside attention (a notify hook on `new_mail` that sends each letter on with a `topic` of its own and records copy and original). While B runs, attention holds the letter instead of queueing it at once, up to a fixed wait (shipped: 600 s):

| What B does | What attention does |
|---|---|
| Writes a note: a letter to U, `topic` `butler`, `re` the copy | The note becomes the item; the original is named on it. The account charged is the original sender's |
| Reads the copy and writes nothing | The letter is not queued: B judged it not for the user. It stays in the mailbox |
| Has not read the copy when the wait ends, or is not running | The original becomes the item, marked `unscreened` |

- A reply that becomes a notice (see "Letters are passed on" in [as-attention.md](as-attention.md)) does not wait, also when it comes from B: it is queued at once, is not marked `unscreened`, and stays when B writes nothing. A note B writes about its copy takes the notice's place while the notice is still queued; after that the note is an item of its own.
- A letter from B with `topic` `butler` whose `re` matches no copy is a note of B's own and becomes an item of its own.
- A letter from anybody else that calls itself a note (`topic` `butler`) is an ordinary letter: it waits for B like any other.
- A note's title may begin with a mark that says what it is; the standard's `note_marks` maps each mark to one of: `decide` (an ask), `high` (an urgent ask), `note` (a note), `suspect`, `unsure` (kept as marks on the item). A note with no known mark is a note.

## Asks are copied

An item taken by `ask` is also sent to B as a letter (`topic` `attention-in`, the item's id and asker in the key `orig`), and held for B's look up to the same wait; an urgent one is copied and not held. An ask whose asker is B itself is not copied and not held. B may answer with a note whose `re` is that copy:

| The note's mark | Effect |
|---|---|
| `note` | B answered a plain fact for the user: see "An answer the butler gives" |
| `suspect`, `unsure` | The mark is put on the ask; `answer --all` leaves marked asks alone |
| any other, or no note in time | The ask goes on as it is; it is marked `unscreened` when B had not read the copy by then |

Copies are limited per asker per hour; an ask over that is not copied and not held.

A spoken round passed on in a language the standard does not accept is copied the same way; B's note about it takes the place of the item's words (a translation), and the item waits for it up to the same wait.

## An answer the butler gives

B may answer an ask itself when the answer is a fact the user listed for it. It sends the asker a letter of its own and writes the user a note (mark `note`, `re` the copy). Then:

- the ask's state is `proxied`; in the queue it is no longer a question but a note telling the user what was answered;
- the asker's `listen` exits 1, first line `proxied`: the answer is in B's letter, and that letter is not the user's answer and not an authorization;
- the user may still answer: the ask then becomes `answered`, `listen` exits 0 with the user's words, and the asker gets the user's letter as usual.

A butler never authorizes anything. Only the user's own words, sent by `answer`, carry the confirm text of "How an answer travels".

## Whose letters are translated

A letter is translated for the user also when its sender has ended or been removed since: a helper that reported and stopped is the usual case. By default the sender must belong to the user's tree (its root is the tree's own, or lies under it); the butler's owner may lift that. A translation is data like the letter: it authorizes nothing, whoever sent it.

The language is the one the user's standard asks for ("The language rule" in [standard.md](standard.md)), unless the butler's owner names another of its `langs`. An unknown one is refused with the known ones named; it is not replaced by another language. While the user's standard is broken nothing is translated, and B is told why. A translation kept before the language changed stays as it was. The shipped butler's own instructions say to write notes in Traditional Chinese: for a user of another language they, and the butler's words, are to be changed too.

## Translations are charged

When B has a letter translated, the translator's ledger records the original letter, its sender and the characters produced. The item that comes from a note about that letter gets the note `translated`, and the characters are added to the reading `tr_chars` on the original sender's account: writing in another language costs the writer, not the user. A note that maps to no translated letter is charged nothing.
