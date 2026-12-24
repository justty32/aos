Thinker A of lua-base-1224: what the interface above a Lua/Python base looks like, with one description serving both a code backing and a folder backing.

# interface (thinker A), lua-base-1224

## 1. Conclusion

1. aos already owns this interface: the base spec's "aoslua" = object + seven operations (stat read write create remove wstat exec) + metatable lookup, "not a Lua interpreter". A Lua/Python base makes that model literal.
2. Six primitives: object (named by a path), call (method + one JSON value in, one out), value (JSON), stream, error (code + English), ref (a path; holding it is the permission).
3. JSON Schema: yes for the shape of values (`tooldef.json` already uses it), not for the rest. Wrap it in a small domain description: per method `params`, `result`, `errors` plus four marks (`stream`, `long`, `effect`, `argv`). Help, LLM tool, argv form, file view and both backings come out of that file.
4. The path stays the name. A mount table says if a prefix is a real folder or an in-process object. `aos ls` (the read operation) works on both; shell `ls` reaches in-memory objects only through a FUSE view.
5. Callers cannot tell the backings apart if the description fixes names, error codes, all-or-nothing calls and JSON-only values. Always leaking: speed (about 1000x, unsure), dying halfway, whether `cat` sees it.

## 2. Pictures

P1. Today's things become six primitives.
```
root folder /run/k1  -> OBJECT  named by the same path
words + stdin        -> CALL    method + one JSON value (named arguments)
stdout text, -j line -> VALUE   JSON: string number bool null list map
tail -f, listen, log -> STREAM  values one by one; ends; can be cancelled
exit code + English  -> ERROR   {code, message}; today's codes kept
symlink, links.json  -> REF     a path inside a value; holding it = may call it
files as state       -> fields of the object (read, write)
.sock .in .out       -> a transport, not interface
ns list (bwrap)      -> the set of refs a proc was handed
```

P2. One description, five outputs.
```
               kernel.desc.json   (JSON Schema inside)
   +-----------+-----------+-----------+-------------+
 aos help   LLM tool    argv form   file view     stubs
 word TAB   name +      --flag per  folder/object Lua/Python caller
 sentence   inputSchema property    file/field    + server + contract test
            (= MCP tool)            one ctl each
```

P3. One call, two backings.
```
 k:exec{target="/src/bot", name="bot"}
        | look up /run/k1 in the mount table
   +----+---------------------------+
 (a) in-process                 (b) folder
 objs["/run/k1"].kernel.exec    arguments -> argv by the description
 a plain function, ~1 us        kernel/.sock, words + stdin, ~10 ms
 returns table or error{code}   -j stdout -> value, exit code -> error
   +----+---------------------------+
 {id="bot", ref="/run/k1/kernel/procs/bot"}
```

P4. The seven operations are Lua metamethods (aoslua made literal).
```
read   -> __index, __pairs   o.status   pairs(o.procs)
write  -> __newindex         o.env.TZ = "UTC"
create/remove -> new key / nil    wstat -> rename    stat -> aos.stat(o)
exec   -> __call             o(words...)   domain methods sit on this
Python: __getattr__ __iter__ __setattr__ __delattr__ __call__
```

P5. The file view from the same description (plan9 style).
```
/run/k1/kernel/
  desc.json       the description itself
  ctl             one JSON line in = one call (two writers at once: unsure)
  events          stream: one JSON line per event
  procs/bot/      one folder per object (the ref is this path)
    status        "running"      one file per field
    end_behavior  "on-failure"   writing it is `set`
    ctl           {"m":"kill"}
```

P6. Where JSON Schema stops; one key covers each gap.
```
stream      "stream": true, result = item schema     | D-Bus signal, MCP notification
long call   "long": true -> a job ref with status,   | today: ask -> id + listen;
            result, cancel                           | 9P Tflush = cancel
ref         {"format":"aos-path",                    | Cap'n Proto capability,
             "interface":"kernel/proc"}              | WIT resource, D-Bus object path
permission  not in the schema: hold the ref or not;  | 9P Tattach + Twalk;
            "effect": read|write|spawn per method    | MCP readOnlyHint
version     one per domain; only add optional things | WIT @since
```
Take 9P's names and few verbs, D-Bus's triple (method, property, signal), MCP's tool shape. OpenAPI, WIT: too heavy.

## 3. Examples

E0. One call described.
```json
{"domain":"kernel","version":"0.1","methods":{"exec":{
 "summary":"Start a proc from a target folder","effect":"spawn",
 "params":{"type":"object","required":["target"],"properties":{
  "target":{"type":"string","format":"aos-path"},
  "name":{"type":"string"},
  "args":{"type":"array","items":{"type":"string"}},
  "end_behavior":{"enum":["stay","on-failure","always"],"default":"stay"}}},
 "result":{"type":"object","properties":{"id":{"type":"string"},
  "ref":{"type":"string","format":"aos-path","interface":"kernel/proc"}}},
 "errors":{"usage":2,"refused":1},
 "argv":{"positional":["target"],"rest":"args"}}}}
```
- help: `exec [--name <name>] [--end-behavior stay|on-failure|always] [--] <target> [args...]` TAB summary.
- LLM/MCP tool: `{"name":"kernel_exec","description":summary,"inputSchema":params + "root"}`.
- argv: property -> `--kebab-name value`; boolean -> bare flag; list -> repeated flag; map -> repeated `K=V`; `positional` last; `text` may come from stdin. Back: string -> stdout, object -> `-j` line, error code -> exit code.

E1. Start a proc, list procs.
```sh
aos req /run/k1 kernel exec --name bot --end-behavior on-failure /src/bot | tail -1
aos req /run/k1 kernel ls -j | jq -r '[.id,.status]|@tsv'
```
```lua
local k = aos.open("/run/k1").kernel
local p = k:exec{target="/src/bot", name="bot", end_behavior="on-failure"}
for _, d in ipairs(k:ls{}) do print(d.id, d.status) end
```
```python
k = aos.open("/run/k1").kernel
p = k.exec(target="/src/bot", name="bot", end_behavior="on-failure")
for d in k.ls(): print(d["id"], d["status"])
```

E2. Send a letter; ask and wait (a long call).
```sh
echo body | aos req /run/a1 agent mail send --to /run/a2 --topic build "nightly failed"
ans=$(echo "done yet?" | aos req /run/a2 agent ask -t 600) || echo "code $?"  # 3: still coming
```
```lua
a1.agent.mail:send{to="/run/a2", topic="build", title="nightly failed", text="body"}
local ok, r = pcall(a2.agent.ask, a2.agent, {text="done yet?", timeout=600})
if not ok and r.code == 3 then r = a2.agent:listen{id=r.id} end
```

E3. Dense logic: an owner's own restart rule. Today's rule is fixed in the kernel (`kernend.py`); another one is an outside script:
```sh
while sleep 5; do
  for id in $(aos req /run/k1 kernel ls -j | jq -r 'select(.status=="stopped").id'); do
    [ "$(cat /tmp/n.$id 2>/dev/null | wc -l)" -lt 3 ] || continue
    date +%s >>/tmp/n.$id; aos req /run/k1 kernel start "$id"
  done
done   # polling, side files, no window, races the kernel
```
```lua
local made = {}                               -- id -> start times
k:on("ended", function(p, exit)
  if p.end_behavior == "stay" or (exit == 0 and p.end_behavior ~= "always") then return end
  local t, now = made[p.id] or {}, aos.now()
  while t[1] and now - t[1] > 600 do table.remove(t, 1) end
  if #t >= 3 then return k:log(p.id .. " left stopped") end
  t[#t + 1] = now; made[p.id] = t
  aos.after(({2, 10, 60})[#t], function() k:start{id = p.id} end)
end)
```

## 4. Analogies

- Menu and kitchen: the description is the menu; the dish is cooked in-house (function) or delivered (folder). Same name, different wait.
- Linux `/proc`: paths with no disk behind them, each read answered by code. The precedent for "path stays, backing is code".
- Shop window and counter: a FUSE view lets you look (ls, cat); buying goes through the counter (ctl).

## 5. Uncertain

- The 1000x was not measured: one `aos req` today (Python start, socket) against a function call.
- Lua values: `{}` is both empty list and empty map, nil cannot sit in a list. JSON in and out needs one rule; Python has no such trouble.
- Python cannot shut in code inside one process; Lua can (`_ENV`). Untrusted Python backings keep a process wall.
- Generic argv rules will not reproduce every hand-made form (title words after flags, "last stdout line is the id"). Experiment: describe kernel's words, diff generated help against `aos help`.
- Screens (`aos call`) are not "one value in, one out"; they need a raw byte stream.

## 6. Decisions

1. The master of an interface is
   - [ ] the description file; help, tools, argv are generated
   - [ ] the English spec; the description is written beside it
   - [ ] both, with a test that they agree
2. The real call form is
   - [ ] named JSON arguments; argv is generated sugar
   - [ ] argv words; JSON is a second door (like `-j` today)
3. An in-memory object is visible to `ls` and `cat`
   - [ ] always: the FUSE view is part of the base
   - [ ] on demand: `aos ls` everywhere, mount when wanted
   - [ ] only when the object chooses it
