This file is split off from decl.md, the fields of a declaration: the fields of one call, one argument item, stdin and stdout, the minimal form, and how to compose a call or a tool description from an entry; details in decl-detail.md.

# base: declaration fields

← [base](readme.md)

`.decl`, one declaration, "Declaration keys": see [decl.md](decl.md). "One way to call", "Common exit codes": see [call.md](call.md). How arguments are written into the words: see [call-abi.md](call-abi.md). "One cost": see [cost.md](cost.md). Below, X is the declared object, and an entry is one key of `"calls"` with its value.

The fields are for programs first: each field has one meaning, with no sentence to guess at. The lines shown to people can be printed from them.

## The fields of one call

An entry's value is a JSON object. Every field may be left out; a missing field means X did not say, not that there is none.

| Field | Value | Meaning |
|---|---|---|
| `"help"` | String | One English sentence: what this call does. The sentence of the `help` line. Should always be written |
| `"usage"` | String | The action word with its arguments: the first field of the `help` line. Example: `"open [--wait [S]]"` |
| `"args"` | Array | Arguments and flags, one item each, positional ones in order (see "One argument item") |
| `"stdin"` | Object or `null` | What it takes (see "Declared stdin and stdout"). `null`: it does not read stdin |
| `"stdout"` | Object | What it prints |
| `"exit"` | Object | This call's own exit codes: each key a number written as a string, each value an English sentence. Leave out the common ones; write only 1 with a narrower meaning, and 4 and above |
| `"changes"` | `true` or `false` | `false`: it only looks and changes nothing |
| `"needs"` | Array of strings | What the call needs to succeed: `"tty"` a terminal, `"env:<NAME>"` that env variable |
| `"cost"` | One cost | Written as "One cost" in cost.md |
| `"example"` | String | One line that runs as typed |
| `"spec"` | String | Which rule of which spec defines this call |
| `"name"` | String | The name when handed to a model as a tool, written like tooldef's `name` |

- There is no field for the side: it is in the key. A `req` entry needs X running; do not write that in `"needs"`.
- A failure explanation goes on stdout per "One way to call"; it is not written separately.

Example:

```
"req a send": {
  "help": "send a letter, the text on stdin",
  "usage": "send --to <root> --status S [title...]",
  "args": [
    {"name": "to", "flag": "--to", "type": "path", "required": true},
    {"name": "status", "flag": "--status", "required": true, "enum": ["REQUEST", "DONE", "FAILED"]},
    {"name": "title", "many": true}
  ],
  "stdin": {"type": "text", "help": "the text of the letter", "required": true},
  "stdout": {"type": "text", "last": "the id of the letter"},
  "changes": true,
  "example": "echo hi | aos req X a send --to /abs/root --status DONE hello"
}
```

## One argument item

An item of `"args"` is a JSON object:

| Key | Value | Meaning |
|---|---|---|
| `"name"` | String | The name programs use; the JSON key when composing a tool description |
| `"flag"` | String | How the flag is spelled, for example `"--to"`. Without this key the item is positional |
| `"type"` | `string`, `integer`, `number`, `bool`, `path`, `json` | Default `string`. A `bool` flag takes no value; a `path` is an absolute path |
| `"required"` | `true` or `false` | Default `false` |
| `"many"` | `true` or `false` | Flag: may be given several times. Positional: takes all remaining words |
| `"enum"` | Array | Only these values are accepted |
| `"value"` | `"optional"` | Flag: the value after it may be left out |
| `"dashdash"` | `true` or `false` | Positional: `--` must come before it |
| `"help"` | String | One English sentence |
| `"usage"` | String | The spelling as is, for example `"--to <root>"` |

Example, an entry that needs a terminal and can only be done on the caller's side:

```
"exec a open": {
  "help": "open the screen and put this terminal on it",
  "usage": "open -a [--wait [S]]",
  "args": [{"name": "attach", "flag": "-a", "type": "bool", "required": true},
           {"name": "wait", "flag": "--wait", "type": "number", "value": "optional"}],
  "needs": ["tty"]
}
```

## Declared stdin and stdout

`"stdin"` and `"stdout"` are JSON objects:

| Key | Meaning |
|---|---|
| `"type"` | For stdin one of `text`, `json`, `bytes`; stdout adds `lines` (one item a line) and `none` |
| `"schema"` | When `type` is `json`, a JSON Schema may be given |
| `"required"` | stdin only: `true` means it must be given |
| `"last"` | stdout only: what the last line is |
| `"help"` | One English sentence |

Example, a tool run without words, the argument JSON on stdin:

```
"exec": {
  "name": "mail_send",
  "help": "Send a letter, or reply",
  "stdin": {"type": "json", "schema": {"type": "object", "properties": {"to": {"type": "string"}}}}
}
```

## The minimal form

A line printed by `help` (usage and sentence, and the lines that explain an action), moved over as is, is a valid entry:

```
"req a say": {
  "help": "give it a message, answered later; prints the message id",
  "usage": "say [flags] <words>",
  "args": [{"usage": "--from <root>", "help": "who says it: an absolute root"},
           {"usage": "--queue", "help": "take it in only after the round running ends"}]
}
```

- An argument item holding only `"usage"` and `"help"` is valid too.
- For an argument without `"name"`, a reader can only compose the words from `"usage"` itself.

## Composing a call from a declaration

A reader holding "argument name to value" puts them into words by `"args"`. It composes only when every item has a `"name"`; `"args": []` is a call with no arguments. With no `"args"`, or an item without `"name"`, see "The minimal form".

- Flags come before positional arguments. A flag is its `flag` followed by the value; a `bool` is the `flag` alone when true and left out when false; with `"value": "optional"` and a `null` value, the `flag` alone; with `"many"`, the whole pair repeats for each value. A value starting with `-` is joined to its flag, so it is not read as a flag: `--flag=value` for a `flag` starting with `--`, `-fvalue` for any other.
- Positional arguments in `"args"` order; for `"many"`, the values one after another. A `"many"` with no values adds nothing, not even its `--`.
- `null` is a value only for a flag with `"value": "optional"`. Any other `null`, a `"required"` argument left out, a `"required"` `"many"` with no values, or a `"required"` `bool` that is false: do not compose; refuse the call.
- Put `--` before a `"dashdash"` positional. If another positional value starts with `-`, put `--` before the first positional. At most one `--` in all: once it is there, a later `"dashdash"` positional adds none.
- If `"stdin"` is an object (not `null`), that value goes on stdin; `json` is written as one line of JSON.
- Put in front: `aos`, the key's first word, X, the rest of the key's words; a `<name>` position in the key becomes the name being called. Example: key `req a send` gives `aos req X a send --to /abs/root --status DONE hello`.

## Composing a tool description

An entry with `"name"` can become a tool description for a model (`name`, `description`, `inputSchema`):

- `name` is `"name"`; `description` is `"help"`.
- `inputSchema` is an object schema: each argument with a `"name"` is a property; if `"stdin"` is an object (not `null`), one more property `stdin`.
- `"required"`, `"enum"`, and types are copied.
- With no `"args"`, and `"stdin"` of type `json` with a `"schema"` (for example a tool): `inputSchema` is that schema.
