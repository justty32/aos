This file covers the branch "callable accepts request takers" of the request spec: besides runnable shapes, the interface's `"callable"` list also accepts shapes that accept requests.

# req: callable accepts request takers

← [req](readme.md)

`"callable"` is a key of `"layout"` in "Comparing layouts" in aos-spec/base/iface; that rule defines the runnable shapes. This branch adds shapes that accept requests. Only interface authors and checker authors need to read it.

A, target, and `"optional"` and `"others"` of `"layout"`: see aos-spec/base/iface; sock, `.in`, `.out`: see "Two ways to send a request" in main.

## Shapes that accept requests

A name counts as accepting requests if it is one of these:

- A sock.
- A folder holding a `.sock` that is a sock, or `.in` and `.out` (both FIFOs).
- A name with `<name>.sock`, or `<name>.in` and `<name>.out`, next to it.

## callable also counts shapes that accept requests

A name listed in `"callable"` also passes if it is one of the "Shapes that accept requests". Thus `"callable"` means "runnable or accepts requests": each listed name must be in target (unless it is also listed in `"optional"`), and must be one of:

- Runnable as accepted by aos-spec/base/iface: an executable file, or a folder with an executable `.exec` in it.
- One of the "Shapes that accept requests".

Also:

- Only the type and whether a file is executable (see "What an executable file is" in aos-spec/base) are checked: nothing is run, connected to, or written. An ordinary file that can only be read does not count. Whether a regular file is a sock (a pointer file; see "sock" in the details of main) is told by reading its one line. Thus a `.sock` file left behind after its program died is also judged as accepting requests. The side that stops must clean up per "Cleanup" under "Two ways to send a request" in main.
- `"."` is target's own folder. The names that make it runnable or able to accept requests (`.exec`, `.sock`, `.in`, `.out`, `<name>.sock`…) all count as named.
- When A also has an entry of that name at this level, the target entry must pass both: this check and the judgment by A's entry.
- "Actually calling it once to see" is not accepted for now.

## Details

### callable also counts shapes that accept requests

Order of checks: first check for everything missing, of the wrong kind, not allowed, or neither runnable nor accepting requests at this level, and list all such problems. Only if there are none, run the checkers and the `"others"` interface.

The line on a mismatch:

```
T/x: not callable (want an executable file, or a folder with .exec, .sock, or .in and .out)
```
