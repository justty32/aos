This file says what an aos object is when a folder of scripts, live Python or live Lua may stand behind it: the idea, the contract, one counter three ways, the two worlds together, and the walls.

# An interface backed by code or by files

Architecture by fable; checked against the code and a probe afterwards. **[C]** marks a place where that check changed the design. **[H1]**-**[H4]** are holes in the design itself, named and not patched; the list is in [checks.md](checks.md). Numbers: [measured.md](measured.md). Every new name here is open (list in checks.md).

## 1. The idea

1. An object stays a real folder at a path. A caller relies on its words, help, exit codes and kept files, not on what answers.
2. Three backings do this today with no change to aos: scripts run per call, a live Python object, a live Lua object.
3. A live object runs in its own process, or a host process holds several.
4. A Lua world is such a host taken in earnest: one proc in today's tree; inside it a tree of Lua objects, `llm()` and `agent()` as functions, and any outside folder opened as an object.
5. The numbers speak for the interface and for memory, not for speed.

## 2. The contract

A caller may rely on:
- a real folder X;
- `aos call X <words>` giving the same output bytes and exit codes for the object's own words; `help` at every level; exit 2 for an unknown word;
- a value that must survive being a file in X, true as of the last answered change;
- a word that only looks changing nothing.

A caller may not rely on:
- the time of a call: 0.03 ms, or 17 ms and more when a process starts;
- surviving a neighbour's crash;
- **[C]** the door. `aos call` fits all three. `aos req` on a script folder fails (127), `aos exec` on a live object fails (126);
- **[C]** the object being there. A script folder always answers. A stopped live one does not: `call` gives 126.

**[C] The words sit under a domain word:** `X counter inc`, not `X inc`. Why: a live object must list `ctl`, `state`, `status`, `log` in its top `help` (the proc check asks for each), a script folder has no such words. So the top `help` cannot be the same bytes. At `X counter help` it can. The repo's `Proc` class already hands `counter ...` to one handler; a top-level `get` needed an override.

**[C] X is not the source.** For scripts, X is the source folder itself. For live code there are two folders: the source S (`.exec`, the module) and the object X. X is `K/kernel/procs/NAME`, or a folder under the host's root. S and X are never one folder: with `.exec` and `.sock` together `aos call` refuses (exit 2). `S/.exec help` prints how to start it; other words on S exit 2 with the same hint. **[H1]** So changing the backing changes the path a caller holds.

What each backing supplies:
- Scripts: `.exec` with the words and `help`; the values as files; a lock around each change. No `.sock`, no proc words.
- Live code: one constructor. It gets the folder for its values (`X/counter`) and returns a handler `(argv, stdin, out) -> exit code`, the shape `Proc.dom` and `aos_serve` take. The library or host adds `.sock`, `X/state`, the proc words and cleanup. The handler answers after the first line unless the word takes stdin.

A live object writes every lasting value by rename before it answers (0.010-0.015 ms), so a restart needs only the folder. A word may draw any view when asked; no file is kept in step for a view.

**Changing a value: one writer each.**
- The outside writes it (a setting): edit the file; the object reads it at use, as today.
- The object writes it: others ask, and the request says the change (`inc`) or the version it was based on (`set --if-version N`; a stale one is refused). A blind `set` after a `get` lost about 390 changes, so there is none.
- A hand edit of an object-written file is seen at the object's next write (a hash). It keeps the foreign file beside (`.theirs`) and says so in log and status. An alarm, not a lock: a gap of 2-11 microseconds stays. **[C]** Only the newest one is kept; the prototype kept each, about 180 files, against "nothing that grows forever".

**[C] One call at a time, but looking must go on.** The design ran calls to one object one after another. An object waiting 30 s on `llm()` would then not answer `get`. The handler has no way to say which words only look. **[H2]** The smallest answer: the constructor also gives the list of looking words. Changing words queue. Looking words run at once and see the state as it was at the last wait. `state`, `help` and `ctl stop` never queue; stop ends the wait with an error. Lua gets this nearly free: code runs alone between waits. A Python host needs a second lock, let go while waiting.

## 3. One counter, three ways

**[C]** The design's script locked `count`, the file `mv` replaces: 200 `inc`, 8 at once, gave 183, 187, 178. This one locks a file that stays: 200, three times (run here without aos).

```sh
#!/bin/sh
cd "$(dirname "$0")/counter" || exit 1
case "$*" in
help)           printf 'counter\ta counter\n' ;;
'counter help') printf 'get\tprint the count\ninc\tadd one\n' ;;
'counter get')  cat count ;;
'counter inc')  flock .lock sh -c 'n=$(($(cat count)+1)) && echo $n >count.n && mv count.n count' ;;
*)              echo 'error: unknown word; see help'; exit 2 ;;
esac
```
```python
def new(dir):                             # dir = X/counter
    f = dir + '/count'; n = [int(read(f) or 0)]
    def call(argv, stdin, out):           # the words after "counter"
        if argv == ['get']: out.write('%d\n' % n[0])
        elif argv == ['inc']: write_file(f, '%d\n' % (n[0] + 1)); n[0] += 1
        else: return rest(argv, out)      # help, unknown word
        return 0
    return call
```
```lua
return function(dir)
  local f = dir .. '/count'; local n = tonumber(aos.read(f) or 0)
  return { help = 'get\tprint the count\ninc\tadd one\n',
           get = function() return n end,
           inc = function() aos.write(f, n + 1); n = n + 1 end }
end
```
The Lua table is sugar of its library: word = key, return value = output, error = exit 1.

## 4. Two worlds together

```
today's tree: folders, procs, walls      the Lua world W: one proc, one node
K/kernel/procs/
  a1/  an agent, own proc   <- request --  agent(a1):ask(text)
  L/   llm kernel           <- request --  llm(text)
  any folder                <- request, read, list --  aos.open(path)
  W/   .sock state log      -- words walk W's tree ->  W = { counter={..}, rules={ bob={..} } }
                                         aos req W rules bob run
```

- Every crossing is a request, both ways (0.02-0.04 ms). No heap is shared.
- The kernel starts, stops, restarts and logs W as one proc. It cleans up W's own `.sock` and `state`, not those of hosted objects.
- An object inside W without a folder is a level of W, not an aos object of its own. The spec allows such levels.
- **[C]** A Python host keeps a list "name -> source S" and gives each name its own folder X. A hosted object answers its own `state` and `ctl stop` (only it is unloaded). It has no log file, so `X log` must exit 1 and name the host's log.
- A host that dies takes all its objects. Restarted, they come back from their folders. **[H3]**

## 5. The walls

Lost inside a host: one crash or `os._exit` ends all (killed 100 objects); one busy object (others waited 4.5 s in one loop, 0.04 s with a thread per call); the namespace box; own user, env and cwd; own memory limit; the fd limit (511 objects at 1024 fds); one long C call (froze a Lua host over 40 s). **[C]** Python cannot stop hosted code from calling `os._exit`. The test asks instead that nothing answered is lost.

What may be hosted: code we wrote, never model-written; nothing that needs a box; nothing that runs long without giving way; truth on disk. Anything else is a proc.
