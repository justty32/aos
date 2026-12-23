This file holds how any_agent() picks an agent in the grow-prog-1223 answer, what aos can already read for each criterion, and how let_user_decise_name carries on after each of its two waits.

# grow-prog-1223: any_agent() and the two waits

← [README](README.md)｜[notes.md](notes.md)

## any_agent(): what can be read today

The user's ruling (12-23 late evening): one suitable agent, picked at call time by warm kv cache, knowledge, who is free, enough ability and tools, and so on. The pool is the running procs under the caller's own kernel (`kernel ls -j`), without itself.

| Criterion | Used as | Read today from | Nobody records |
|---|---|---|---|
| Reachable | Filter | `kernel ls -j` status; `P agent status` answers; first line `idle` or `busy` | |
| Not a human | Filter | The llm line names `human-llm`; the path is `AOS_USER_KERNEL` | No trait says "a human is behind this agent" |
| Tools | Filter | `P agent tools ls` | |
| Ability | Filter | Only the model name in `P agent llm`, matched against words the user lists (`able`) | What a model or an agent is able to do. The claim spec's `traits` could hold it; nothing writes it |
| Free | Rank | First line of `P agent status` | |
| Knowledge | Rank | How many of the paths or words the caller names appear in `P agent system` and `P agent history ls -l --tools full` | Anything about what an agent knows. A compact replaces the entries, so the signal is lost then |
| Warm kv cache | Rank | End time of the agent's last call in `L/llm/ledger/<date>` (`t`, `from`, `cache_read`) | How long a provider keeps its cache (`warm_sec` is a constant the user sets); any call time for an eca, whose CLI calls its provider itself |

Knowledge: the cheapest honest signal is "mentioned". It says the named files or words passed through the agent's conversation, not that it understood them, and it is printed as "2 of 3", never as a score. With no names given there is no signal and the criterion is skipped.

Ranking is one comparison after another in the order `rank` gives (default free, knows, warm), so no weights are made up. Free comes first because a busy agent most likely overruns the 240 s; knowledge before cache because the cache only saves tokens.

When nobody passes, the picker returns no agent and one reason per agent looked at; the function reports that and asks nobody. Each pick is one line in `<X>/grow/picks.jsonl`: who, why, and the row of every agent seen. The user corrects through `never`, `first`, `able`, `rank` in `lib/any_agent.json`, read at each call.

Unsure: that `from` in the ledger is the agent's endpoint; that an added proc's endpoint is `<kernel>/kernel/procs/<id>` in every case.

Three effects the user did not have before:

- Asking adds a round to the picked agent's conversation, and that agent pays for it with its whole conversation as input.
- The picked agent runs with its own tools and namespace. "Only answer" in the message is a request, not a bound, so this program's effect label no longer covers everything a call can cause.
- The user is an agent too. Without the "not a human" filter the picker could ask the user and spend attention outside the queue.

Later, not now: `aos-fork` could copy an fsm agent and ask the copy, which keeps the knowledge and leaves the original's conversation alone.

## The two waits of let_user_decise_name

A tool is killed after 300 seconds, so neither wait may sit inside one call unbounded.

1. The picked agent: `agent ask -t 240`. Answered: the call goes on. Exit 3 (taken into a round, will still be answered): the call ends and says so; the next call with the same question runs `agent listen <id>` for that same answer, cutting its own wait at 240 s because `agent listen` has no time limit. Not taken: as if never asked; the next call picks again.
2. The user: `user_ask` returns "taken" at once. The answer comes as a letter, which starts a new round by the shipped `new_mail` hook.

Where the function stands (`pick`, `wait_agent`, `ask_user`, `asked_user`) is in `<X>/grow/let_user_decise_name/<hash of the question>.json`, so it survives a compact or a restart, and a repeated call never asks the agent or the user twice.

Honest gap: after a slow agent (wait 1) nothing wakes the caller. The names sit there until the model calls the tool again, in whatever round comes next. Wait 2 has a waker (the letter); wait 1 has none short of registering a hook on the other agent, which would change it. Left as it is; the ledger shows how often it happens.

The picked agent answers in lines (`name | what it leads to`), not JSON, so a weak model can do it. If 2 to 4 names cannot be read, the function says so and the next call picks anew.
