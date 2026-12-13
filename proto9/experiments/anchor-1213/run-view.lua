#!/usr/bin/env lua
-- run-view.lua: run.lua on a view file (X/eca/steps/view.jsonl of agent-1207's eca-steps-view) instead of an events
-- file: the same runner, contract checks, output and ledger; one "event" is one step (a line of the view), and the
-- anchors are the view versions in anchors-view/ (they look only at read / wrote / ran / asked). run.lua is not
-- changed: this puts lib/view.lua in place of lib/events.lua and adds --anchors anchors-view unless one is given.
-- usage: lua run-view.lua [run.lua's options] VIEW.jsonl
local here = (arg[0]:match("^(.*)/[^/]*$") or ".")
package.path = here .. "/lib/?.lua;" .. package.path
package.loaded["events"] = require("view")
local given = false
for _, a in ipairs(arg) do if a == "--anchors" then given = true end end
if not given then table.insert(arg, 1, here .. "/anchors-view"); table.insert(arg, 1, "--anchors") end
arg[0] = here .. "/run.lua"
dofile(here .. "/run.lua")
