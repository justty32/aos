This file is the "the adapter's exit codes" branch of the wca spec: the webchat adapter uses non-zero codes 1, 2, 5, and 6, never 3 (webchat's own 7 is mapped to 1).

# wca: the adapter's exit codes

← [wca](readme.md)

"Exit code" of an llm: see aos-spec/llm. `llm_failed`: see aos-spec/agent. send's exit codes: see aos-spec/webchat. The webchat adapter and "Switch when it does not match": see main. "Forced compacting" and "Forced cutting from the front": see the branch [long.md](long.md). Below, W is the endpoint of the webchat proc wca uses.

## The adapter's exit codes

The adapter follows "Exit code" in aos-spec/llm: 0 means it replied; non-zero means the call failed, with the reason on stdout in English. Non-zero codes are further divided, and the agent's `llm_failed` event carries this number:

- 1: retrying later may work. Includes webchat's exit codes 1 (not sent) and 7 (sent but no answer received; the next call switches conversations per "Switch when it does not match" in main), failure to connect to W, and a missing end frame.
- 2: the call is wrong. Includes invalid adapter argv or stdin and webchat's exit code 2, for example a model name the page cannot select.
- 5: retrying will not help; a person must intervene. Includes webchat's exit code 5 and content that cannot fit per "Forced cutting from the front".
- 6: content exceeds the limit or the conversation is full; compact first per "Forced compacting". Pass webchat's exit code 6 through unchanged.

Do not use 3: it has a fixed meaning for an llm. Map webchat's 7 to 1 here.
