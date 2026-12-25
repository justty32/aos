#!/usr/bin/env luajit
-- The same live counter in LuaJIT (the server and the object are in obj.lua); X = env AOS_PROC_SELF.
package.path = (arg[0]:match('^(.*)/') or '.') .. '/?.lua;' .. package.path
local M = require 'obj'
if arg[1] == 'help' and not arg[2] then io.write(M.HELP) os.exit(0) end
local root = assert(os.getenv('AOS_PROC_SELF'))
local fd = M.listen(root .. '/.sock')
local f = io.open(root .. '/state', 'w'); f:write('running\n'); f:close()
M.serve({{fd, M.new(root)}})
os.remove(root .. '/.sock'); os.remove(root .. '/state')
