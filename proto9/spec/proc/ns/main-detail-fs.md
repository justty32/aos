Details of the namespace rules on paths in main: path formats, place names, `rest`, devices, and what `fs` always gives; sections use its headings.

# ns: details of fs

← [ns](readme.md)

X is a proc's endpoint.

## fs: which paths can be seen

Path format:

- Recognize absolute paths per "How absolute paths are recognized" in aos-spec/proc. `home/<rest>` is `<rest>` in the home folder. No `..`; do not expand `~` or `$NAME`.
- A path may be a folder or a single file.
- A path in `ro` or `rw` must exist. One in `hide` that does not exist at start hides nothing: a folder made there later is not hidden until the next start.
- `hide` covers what is at the path at start. If somebody outside renames or removes that and puts something new there, the proc sees the new one until its next start: no mount can prevent it. Hide the folder above it instead, or keep it outside what is given.
- A path in both `ro` and `rw` is writable. If the same file also has it in `hide`, it is hidden, also when listed through a link.
- Within one file, `hide` `a`, `ro` `a/b`, `hide` `a/b/c`, and `rw` `a/b/c/d` all hold. Deeper means under it by written path or by real path.
- A hidden folder with a child given back shows only the way to that child.
- The proc cannot rename or remove a hidden folder, or a folder on the way to one, so a hidden path cannot be moved out from under its name. The same for a path in `ro` (and the cwd or a needed path given read only) below something writable. Each such folder on the way is its own mount inside: a rename or hard link from one of them to another folder fails with `EXDEV` (`mv` copies instead); renames within one folder work.
- A single file listed by itself goes stale when it is replaced outside (a rename puts another file at the name): list its folder instead.
- For a link, give access to its target. Both the written path and real path exist inside, and what the list says of anything below holds under both. A link to `/` that is not itself seen inside is refused.
- Giving `/a/b/c` makes `/a` and `/a/b` visible inside, containing only the path to `c`.

Names of places:

- `sys`. On unix: `/usr`, `/etc`, `/bin`, `/sbin`, `/lib`, `/lib64`. On Windows: system and program installation folders (`%SystemRoot%`, `%ProgramFiles%`).
- `home`: the running account's home folder. On unix: `$HOME`. On Windows: `%USERPROFILE%`.

`rest`:

- `"ro"`: unlisted paths are read only, including other people's files and the home folder. Use `hide` for paths it must not read.
- `"open"`: unlisted paths are as outside, retaining write access. Use this to hide only a few places, for example `{"fs": {"rest": "open", "hide": ["home"]}}`.
- `"ro"` and `"open"` do not block requests to visible socks. Use `"hidden"` to keep other procs inaccessible.
- Only `rest` `"hidden"` with `"net": "off"` holds a proc in. `"ro"`, `"open"`, and a list without `fs` do not: a visible sock, such as the user's session bus (`systemd-run --user`), runs commands outside every limit. `"ro"` therefore covers the session bus and manager socks (on Linux `/run/user/<uid>/bus` and `/run/user/<uid>/systemd`, and a `unix:path=` in `DBUS_SESSION_BUS_ADDRESS`) unless the list names them; that does not make it containment.

What is mounted outside after the start:

- With `rest` `"hidden"` it is not seen, neither below `ro` nor below `rw`: the folder it was mounted on is seen as it was. Start the proc again to give it. What was mounted at the start in a given folder stays there until the proc ends, also when it is unmounted outside, and is in use until then: stop the proc before taking a disk out. A file system that the system mounts only at first use has to be used once before the start.
- With `"ro"` or `"open"` it is seen, and unmounts are followed, as outside. It can be written there if it can be outside, also below a path in `ro`: nothing holds a later mount read only without keeping every file system of the machine in use. Use `"hidden"` where `ro` has to hold against that.

The system and implementation determine what "not seen" looks like. All these count:

- The path does not exist.
- It appears as an empty folder or file that cannot be opened or listed.
- It exists, but opening or listing it is denied.

## What fs always gives

- The temp folder is `X/ns/tmp`, emptied before each start, also of what the proc made read only. On unix, `/tmp` inside points to it. On Windows, `TEMP` and `TMP` point to it.
- With `rest` `"hidden"` or `"ro"`, a listed or needed path below the temp path is there too. The temp path itself in `ro` or `rw` is refused: list a path below it. So with `"ro"`, what else is in the outside temp folder is not seen.
- With `rest` `"open"`, give no separate temp folder; use the outside one.
- Use the cwd given by what starts it for this run. If that is the home folder, the home folder is given; hiding a folder above it does not take it away.
- When a `hide` of a folder above the cwd beats the entry that names the cwd in `ro`, the cwd is still given, read only. X stays writable whatever is listed.
- When a `hide` names exactly the cwd (by its written or its real path), it is an empty folder that cannot be listed or written; the proc starts in it. Not so for X and the temp path, which are given.
- If the target (for example a source folder's `.exec`) is a link, resolve it as running it would, following every link on the way, including links among the folders. Each of those links exists inside as the same link, and the file it ends at is read only. The rest of the folders those links and that file are in is not given.
- On unix with `rest` `"hidden"`, `/dev` is a private copy with only such entries as `null`, `zero`, `random`, and `tty`; `/proc` is its own, showing only the proc's own processes (as with `"ps": "own"`); `/sys` is absent.
- A character or block device under `/dev` named by itself in `rw` is given. In `ro` it is refused: a read-only mount does not stop writes to a device.
- With `rest` `"hidden"`, also refused: `/dev` itself, a folder under it (name its devices one by one), anything else under it, `/proc`, `/sys`, and what is in them. Listing `/` gives none of these three. With `"hidden"` or `"ro"`, terminals (`/dev/pts/*`, `/dev/ptmx`) are refused. Both the written and the real path are judged.
- On unix with `rest` `"ro"` or `"open"`, `/proc` and `/sys` are as outside. `/dev` is a private copy for `"ro"` and the outside one for `"open"`. `/proc` becomes its own only with `"ps": "own"`.
