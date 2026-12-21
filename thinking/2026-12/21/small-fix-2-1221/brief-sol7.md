Task for sol7 on line small-fix-2-1221 (repo /home/guanyu/repo/aos): reject a history message without "text" in the llm call path; and make wf/tools/spec-zh's default paths work on both machines.

Rules: edit ONLY the files named below. Change nothing else: no rewording, no reflowing, no "while I am here" fixes. Program output is English. Code: lines at most 200 characters, files under 900 lines / 24 KB. Write only the test cases named below, nothing more.

## A. A history message without "text"

Today, if a caller sends `{"role": "user", "content": "..."}` (the OpenAI key) instead of `"text"`, oailib.walk reads `e.get('text') or ''` and silently sends an empty message. A real case: the image model got nothing and drew an unrelated picture. The format is in proto9/spec/llm/main.md, section「## stdin」: a message is `{"role": "user|assistant|tool", "text": "..."}`.

1. proto9/lib/llm/oailib.py: add one small function, e.g. `textless(history) -> [n, ...]`: the numbers (counted from 1) of history messages that are dicts whose "text" is missing or not a string; and `textless_why(ns) -> str`: the English sentence, e.g.
   `history message 2 has no "text" (a message is {"role", "text"}; "content" is not read): nothing was sent`
   (plural form for several: `history messages 2, 5 have no "text" ...`). An empty string "" is fine (an assistant message with only calls). Do not change walk itself.
2. proto9/lib/llm/oaicli.py, function start: right after the existing check that history is a list of objects (the `die('stdin must be {"system", "history": ...`, 2)` lines), if textless(...) is non-empty, `die(textless_why(...), 2)`. Check the whole history as received (before --fresh trims). This covers openai-text, openai-image and openai-image-gen.
3. proto9/lib/llm/kernel/llmkpart.py, method call: right after the existing `tools` check, `raise Bad(O.textless_why(ns))` when non-empty (import oailib the way the other kernel files do, e.g. look at llmksend.py's `import oailib as O`). Only if history is a list; leave the non-list case as it is today.
4. proto9/spec/llm/main.md, section「## stdin」: add one bullet under the message line: a message without a string `"text"` is a wrong call: the llm sends no part of it and returns a non-zero exit code (not 3), stdout naming which message (counting from 1). An empty `"text"` is allowed. Keep it to one or two sentences in the page's style.
5. Test: proto9/test/misc/p-llm.sh already checks malformed `tools` through both openai-text and the llm kernel. Add the same two checks there for a history message `{"role": "user", "content": "hi"}`: exit 2 and stdout contains `has no "text"`, for openai-text and for the kernel. Also fix the file's first comment line only if needed to stay true (add a few words). Nothing else.

## B. wf/tools/spec_zh_call.py default paths

PROXY_ROOT and PROXY_FROM are hard-coded to /home/lorkhan/.... The live tree root is `~/aos/run/root` on the company machine and `~/aos/run` on the home machine.

- Add a small function `run_root()`: `~/aos/run/root` if `~/aos/run/root/kernel` is a folder, else `~/aos/run` (expanduser).
- Proxy default: `<run_root>/kernel/procs/llm-proxy`. From default: `$AOS_AGENT_SELF` if set, else `<run_root>/kernel/procs/repo-aos/kernel/procs/main`.
- SPEC_ZH_PROXY and SPEC_ZH_FROM stay overrides, checked first, as today. Compute at call time in call_proxy (not at import). Update the comments on those lines; if wf/tools/spec-zh's docstring line "Env: SPEC_ZH_PROXY ..." needs a few words about the defaults, add them; nothing else in spec-zh.
- Do not run spec-zh (a sync is running).

When done, reply with one line per file: what changed. Do not commit, do not run git, do not run tests (the lead runs them).
