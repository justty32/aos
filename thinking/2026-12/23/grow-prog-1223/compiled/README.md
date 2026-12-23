This folder is the example output of compiling ../try-2225.txt by hand, following ../compiler.txt: an aos agent source in src/ and the compiler's own records in kept/.

# compiled

Written by hand on 2026-12-23 as a design example. Nothing here was run, and no model was called. `src/.exec`, `src/meta.json`, `src/agent/meta.json`, `src/agent/llm` and the three tool stubs are copies of the shipped `proto9/src/fsm-text`; the rest is new.

```
src/                              the program: start it with `kernel exec <src>`
  .exec  meta.json                it is an agent (shipped agent-src runs it)
  rev                             which try.txt this was compiled from
  cost.json                       what the whole program needs, touches, costs, risks (a claim, not a measurement)
  agent/
    llm                           one line: how the model is called
    meta.json                     the agent's extensions, as fsm-text has them
    system.md                     the two lines of main, then the plan
    tools/
      read_file  list_dir  write_file          some_tools
      let_user_decise_name/                    the function of lines 39-42
        tooldef.json  .exec  cost.json         .exec keeps where it stands in <X>/grow/let_user_decise_name/
    hooks/
      llm/notify/record           one line per model call into <X>/grow/ledger.jsonl
      tool/notify/record          a link to the same program
  lib/
    any_agent  any_agent.json     any_agent() of line 40: picks one suitable agent, records why in <X>/grow/picks.jsonl
kept/                             what the compiler keeps; the running agent never reads it
  map.json                        each piece of try.txt: what it became, and when an edit to it takes effect
  words.json                      how each made-up word was read: confirmed or guess
  asked.json                      the questions for the user, as attention items: four open, one answered
```

Read `kept/map.json` first. `<X>` is the running agent's own folder.
