This spec defines when a stat file fits a cost type folder that the caller hands over.

# value: a stat fits a type

← [type](../readme.md)

A stat fits a type folder when its `format` is the type's format and each field the descriptor declares has the declared JSON type or `null`: a string for a label, a number for every other kind (aos-spec/cost/type stat.md, "Stat"). Keys the descriptor does not name are allowed and ignored.

## Main

### The type is handed over

The caller names the type folder in env `AOS_COST_TYPE`. The check never finds a type from the stat's `format`. Without `AOS_COST_TYPE`, or when it does not name a folder, the stat does not fit.

### Checking a value

X is a stat file, one JSON object. A snapshot or a diff is checked the same way; its extra keys are ignored.

```
AOS_COST_TYPE=<type folder> <checker> <stat file> --spec aos-spec/cost/type/value
```

Runnable files: `decl/check-value` takes a stat file as X and the type folder from `AOS_COST_TYPE`.

## Contents

| File | What it is |
|---|---|
| `decl/` | The check that X fits the handed type. |
