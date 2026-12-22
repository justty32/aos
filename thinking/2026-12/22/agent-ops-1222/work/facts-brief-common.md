Shared rules for the three fact-collecting sols of line agent-ops-1222 (agent top, watchdog, agent fork).

# Fact collection: common rules

- You collect **facts only**: what exists today, with file and line (or section) for each. No design, no proposals, no opinions. If something does not exist, say "not found in <files read>".
- Read only the files your brief names (plus files they link to, if needed to answer a question). Use list_dir and read_file; big files: read only the parts you need.
- Write in English, one file, at most 7 KB, the path your brief gives. First line: one sentence saying what the file is. Then one section per question, numbered like the brief.
- Do not edit any other file. Do not send requests to anything in `~/aos/run` (the live tree). Do not run tests.
- `thinking/2026-12/22/agent-ops-1222/work/live-snapshot.md` is a read-only snapshot of real command output from the live tree; use it as evidence too.
- When done, answer with one line: the path written and its size.
