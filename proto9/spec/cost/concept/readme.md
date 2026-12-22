This folder defines the concepts that cost types can fit.

# concept: cost concepts

← [cost](../readme.md)

A concept is a promise about what a cost type's operations mean. A type is the manifestation of a concept. A type fits a concept when the concept's checks pass on the type folder, as a Go type fits an interface or a C++ type satisfies a concept.

No concept is listed in `type.json`, and no fit is written down. The descriptor, operations, and wire remain as defined in aos-spec/cost/type. Concepts add meaning without changing any type.

## Main

### Sub-checks

A concept can require another spec by a sub-check on the same type folder.

| Concept | Requires |
|---|---|
| `comparable` | aos-spec/cost/type |
| `addable` | aos-spec/cost/type |
| `subtractable` | `addable` |
| `scalar` | `comparable` |
| `be-money` | aos-spec/cost/type |
| `be-time` | aos-spec/cost/type |

## Contents

| Folder | What it is |
|---|---|
| [comparable/](comparable/readme.md) | A partial order on stats of the type. |
| [addable/](addable/readme.md) | Sums in sequence and side by side. |
| [subtractable/](subtractable/readme.md) | Changes between stats. |
| [scalar/](scalar/readme.md) | One number and unit that agree with the order. |
| [be-money/](be-money/readme.md) | The money type or a declared conversion to it. |
| [be-time/](be-time/readme.md) | The time type or a declared conversion to it. |
