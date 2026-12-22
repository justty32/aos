This page defines what a call takes, returns, touches, holds, and spends, and when it can be called again.

# claim: a call as a function

← [claim](readme.md)

A call works like a C function: it takes input, runs, and leaves output. Its run has its own folder (aos-spec/proc/kernel), but it may also reach things outside that folder. These keys are optional in any assessment. An absent key makes no claim.

This spec does not define words or exit codes of a call in these keys, temporary results, or who cleans up after a run.

## Takes and returns

`takes` describes what one call reads on stdin. `returns` describes what it writes on stdout. Each is either `{"fits": [<spec address>, ...]}`, meaning the value fits every listed interface (aos-spec/base, "Interface"), or `{"schema": <JSON Schema>}`.

A type name in place of a spec address is a name reference (aos-spec/base ref.md). It means something only through a map the caller supplies.

## Touches

`touches` has the form `{"read": [...], "write": [...]}`. Each entry is a reference (aos-spec/base ref.md) to something the call reads or writes besides stdin and stdout, such as a file, a folder, or `f.json#/v`. `traits.effects` lists kinds such as `network`; `touches` names the things.

## Held and spent

There is no `holds` key. The gauge and peak fields of values under `cost.start` and `cost.run` say what the run holds while it runs. Counter fields say what it spends (aos-spec/cost/type, "Kinds").

What a run holds, such as a lock, a slot, or an entry point, is given back when the run ends, however it ends. What it leaves, such as folders, logs, and results, is kept.

## Calling again

If a call ends without saying whether it took effect, or after doing part of its work, the caller does not call it again on its own. It first finds out what was done. Only when `traits.idempotent` is `true` may the caller simply call again. `idempotent: true` means a second call after a partial or unknown outcome leaves the same result as one whole call. False or absent means check first.

Exit code 3 still means do not send again (aos-spec/base call.md, "Common exit codes").

## Details

### Takes and returns

```json
{
  "takes": {"fits": ["aos-spec/cost/type/value"]},
  "returns": {"schema": {"type": "object"}},
  "touches": {"read": ["./settings.json#/input"], "write": ["./out.json"]},
  "traits": {"idempotent": true}
}
```
