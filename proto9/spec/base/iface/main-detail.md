This file contains the details of the interface spec: edge cases of "Comparing layouts"; each section uses the corresponding rule's heading from main.

# iface: details

← [iface](readme.md)

## Comparing layouts

Layout comparison settings go in the iface domain's meta; `.aosm` still only points.

### How to point to the meta

- Each folder level of interface folder A can write `"meta": {"iface": "<path>"}` in its own `.aosm`, pointing to the iface domain's meta for this level.
- `"meta"` written as a string points only to this folder's own meta (see "The meta key in .aosm" in aos-spec/base); it is the same as not pointing to iface, and is not an error.
- This uses the object form of "The meta key in .aosm" in aos-spec/base: keys are domain names; path resolution and coverage of only that level, without passing down, follow that rule. This spec looks only at `"iface"`.
- This meta follows "A domain's meta" in aos-spec/base. For now it accepts one key, `"layout"` (an object), holding the settings below; other settings of the iface domain will also go in this meta.
- When the referenced meta is at this level (in the same folder as this `.aosm`), it is not a member of this level: like `.aosm`, it is not a requirement on target and is not judged by the first four rules.
- The iface domain's meta has no default: if nothing points to it, there is none, and this level's `meta.json` is still a member and is still compared.
- A level with no referenced meta, or whose meta has no `"layout"`, works as before: what A has, target must have; what A does not have does not matter.

### The keys of layout

`"layout"` accepts five keys. Names in the lists are names on the target side (A's `.aosmi` maps to `".aosm"`).

Required and optional entries:

- `"all_optional": true / false`: whether target may be missing entries that A has at this level and that are not listed in `"optional"`, `"required"`, or `"callable"`. If absent or false, all must be there (same as having no `"layout"`). If true, all may be missing; when present, each is judged by A's entry.
- `"optional": [names…]`: the listed entries may be missing in target; when present, they are judged by A's entry.
- `"required": [names…]`: the listed entries must be in target and are judged by A's entry.
- Both lists can be written whether `"all_optional"` is true or false; the lists apply whether they state exceptions or repeat its setting.
- A list can include names that A does not have at this level: optional means allowed; required means it must be there. Either a file or a folder is accepted, without checking its contents. This allows names that cannot be put in an interface folder (`.exec`, `.iface`) and names that may be either a file or a folder.
- The same name in both `"optional"` and `"required"` is an interface error.

`"others": true / false / "<interface path>"`: unnamed members.

- If absent or true, they are not checked. If false, they are not allowed. If an interface path is given, each must match that interface (judge `target/<member>` by these five rules).
- Named means A has an entry of the same name at this level, or the name is listed in `"optional"`, `"required"`, or `"callable"`. target's `.aosm` never counts.
- Interface path: absolute paths are used as they are; a path starting with `$AOS_HOME/` has that part replaced by the value of `AOS_HOME`; anything else is relative to the folder containing this meta.

`"callable": [names…]`: entries that must be runnable. Each listed name must be in target (unless it is also listed in `"optional"`), and must be one of:

- An executable file.
- A folder with an executable `.exec` in it.

Also:

- Only the type and whether the file is executable (see "What an executable file is" in aos-spec/base) are checked; nothing is run. An ordinary file that can only be read does not count.
- `"."` is target's own folder. The name that makes it runnable (`.exec`) counts as named.
- When A also has an entry of that name at this level, the target entry must pass both: this check and the judgment by A's entry.
- "Actually calling it once to see" is not accepted for now.
- Other specs may make `"callable"` accept other shapes; the two above are not exhaustive.

### Order of checks

- First check for everything missing, of the wrong kind, not allowed, or not runnable at this level, and list all such problems. Only if there are none, run the checkers and the `"others"` interface.
- For a folder with an entry, only the entry runs; the meta it points to has no effect, and a one-line note is given.
- Only `.aosm` and meta on the interface side are read; whatever target's `.aosm` says does not affect the judgment.

### Mismatches and interface errors

Reasons for a mismatch, one per line:

```
T/x: missing
T/x: not allowed (not in the interface)
T/x: not callable (want an executable file, or a folder with .exec)
```

For an interface error, answer `error:` and exit with code 2:

- `.aosm` on the interface side is not a JSON object; `"meta"` is an empty string, neither a string nor an object, or `"iface"` is not a string.
- The meta is absent, is not an ordinary file, is not a JSON object, or has an unknown key; `"layout"` is not an object or has an unknown key; `"all_optional"` is not true or false.
- A list is not an array of strings, or a name is empty, contains `/`, is `..`, or repeats within one list; the same name is in both `"optional"` and `"required"`; `"."` is written in `"optional"` or `"required"`.
- `"others"` is not true, false, or a string; the interface path does not exist.

The only thing in `.aosm` that changes the result is `"iface"` under `"meta"`; other keys are still only read and listed.
