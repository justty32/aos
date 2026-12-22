This page defines how objects state relations, how those relations order runs, and how runs record progress.

# claim: relations and flow

← [claim](readme.md)

An object states its relations to other objects in an assessment. Relations can say which runs wait for others.

This spec does not define conditions, loops, kinds of waiting, how a cycle of waits is found, or the format of written progress.

## Relations

The optional `relations` key holds a list of objects. Each entry has `rel` (a word) and `to` (a real path). An entry is an open object and may carry extra keys (aos-spec/base form.md, "Open objects"). Store `to` as a real path (aos-spec/base real.md, "Store real paths only").

`rel` is an open word. A reader skips an entry whose word it does not know.

- `waits_for`: this object cannot go on until `to` is done.
- `shares`: this object uses the same thing as `to`, such as a cache.
- `delegates`: this object hands work to `to`.
- `refers`: this object stores a reference to `to`.

## Claimed and measured relations

An object claims its relations in its self-claim. Relations that someone else sees, such as a kernel, belong in a `run` assessment kept by that measurer ("Other assessments" in [main.md](main.md)). Keep the two apart. Neither overwrites the other.

## Relations are not costs

Never add relations into an assessment's costs. What a delegate costs is in its own assessment.

## Flow

The order of runs comes only from `waits_for` and from `takes` and `returns` ("Takes and returns" in [function.md](function.md)). When B takes what A returns, B waits for A. Runs with no such relation between them may run at the same time. There is no other flow language.

## Progress is written down

A run with several steps writes down each finished step in a file under its own folder, outside its working memory. Another run can then go on from there after it ends. Check a step that may be half done before running it again ("Calling again" in [function.md](function.md)).

## Details

### Relations

```json
{
  "relations": [
    {"rel": "waits_for", "to": "/work/root/kernel/procs/prepare"},
    {"rel": "delegates", "to": "/work/root/kernel/procs/pack"}
  ]
}
```
