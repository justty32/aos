-- two.lua: ask two agents the same question; a model says which answer is better, and is asked again until its line starts with "A: " or "B: ".
package.path = arg[0]:gsub("[^/]*$", "") .. "../?.lua;" .. package.path
local aos = require "client"
local llm, agent = aos.llm, aos.agent
aos.model = "haiku"

local procs = os.getenv("PROCS")
local question = arg[1] or "一個人維護的小專案，要不要寫測試？"

local function names_one(answer)          -- what counts as a good answer
  return answer:match("^[AB]: %S") ~= nil, "start with 'A: ' or 'B: '"
end

local a = agent(procs .. "/bold"):ask(question)
local b = agent(procs .. "/careful"):ask(question)
local verdict = llm(question .. "\n\nA: " .. a .. "\n\nB: " .. b ..
  "\n\nWhich answer helps more? Reply with one line, in Traditional Chinese: the letter, a colon, why.", {ok = names_one, tries = 3})

print("A（bold）：" .. a .. "\n\nB（careful）：" .. b .. "\n\n比較：" .. verdict)
