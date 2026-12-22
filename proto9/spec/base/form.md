This page defines how JSON objects admit extra keys, name them, and change form or meaning.

# base: JSON forms

← [base](readme.md)

## Open objects

A spec may say that a JSON object is open. A reader ignores keys it does not know. A relay keeps those keys and their values unchanged.
An operation that builds a new object, such as add, merge, or a reply, keeps only the keys its own rule names.

Compare `X-` headers in email and unknown fields in the Protocol Buffers binary format.

- Decl entries ignore extra keys such as `_note` (aos-spec/base decl.md, "One decl file").
- For `.aosm` lookup, each domain looks only at its own entry in `meta` (aos-spec/base, "The meta key in .aosm").
- An `eca.scope/v1` stat's `value` may carry `cli`, `how`, and `from`; add, sub, and merge drop them (aos-spec/agent/eca/kernel/costs/scope, "Fields").

## Who owns a name

The spec that defines a table owns its bare key names. Anyone else adding a key writes `<domain>.<key>`: their domain name, a dot, and the key.

## Short and long form

A position allows long form only if its spec says so. At such a position, a value `V` that is not a JSON object may also be written as `{ ".": V }` with extra keys beside `"."`.
The `"."` entry holds the main value.

An object at that position is invalid if `"."` is absent or its value is an object. To collapse long form to short form, keep only the value of `"."` and drop the other entries.
An object with no main value has no short form.

The `meta` key in `.aosm` uses the same shorthand for a string and an object whose `"."` holds that string (aos-spec/base, "The meta key in .aosm").
Its rule also allows objects that only name domain metas; those have no short form.

## Changing

An open object's shape can grow when new keys appear. Readers ignore the keys they do not know. Values can also change over time without changing shape, as with readings.

Giving an existing key a new meaning or a new kind of value changes the interface. Use a new address (aos-spec/base, "Interface").

## Strict tables

A spec marks a table strict when skipping an unknown key could silently allow more than the writer meant. A strict table rejects unknown keys.

- With an unknown key in `limits.json`, refuse all covered calls rather than risk leaving a limit unenforced (aos-spec/impl/std/limit, "A broken table lets nothing through").
- The ns list rejects unknown keys rather than starting a proc with more access than requested (aos-spec/proc/ns, "Not started when it cannot be done").
- `type.json` allows only its listed top-level keys because skipping an operation rule could change the answer (aos-spec/cost/type, "type.json").
