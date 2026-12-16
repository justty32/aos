This file records the meaning check of the English spec (proto9/spec-new) against the Chinese master (proto9/spec-zh) after sol's polish: what was fixed, what is left, and the verdict.

# spec-en review after sol (12-16)

Method: 5 opus forks, each comparing its files zh↔en clause by clause and checking the pre-sol snapshot to see who caused each error. Headings: 0 changed (395 lines, same as before). Links: 124, 0 broken.

## Fixed (33 meaning fixes + 1 term fix)

- **sol's 13 ambiguous sentences**: all rewritten to say what the zh says. For example, "Branches are not divided into kinds."; in .aosm, names with a special use in the folder (e.g. `.exec`) point to other paths or are replaced; and for iface, whichever one is used (`.iface` or `.exec`) must be an executable, otherwise the check fails and does not go on to "Comparing layouts".
- **Dropped "suggested" (建議) or a prohibition** (translator): base/main "Running a folder" `.exec` is the suggested entry; AOS_MTPP prefix advice is suggested; aoslua "must not claim" (不要說).
- **sol added or narrowed a rule**: kernel/main-restart added "must be under X/kernel/", now removed; exec --env "value" narrowed to "argument"; hook "return value" narrowed to "what it returns" (2 places); rename turned a statement into an instruction.
- **Dropped content**: proc/pause lost "waking after it is killed"; kernel/main-detail `kill -9` lost "not cleaned up" and added a `kill` claim; askernel lost "at most" (最多); kernel/readme lost "under it" and turned 叫醒 into a plain restart.
- **Other**: req/main uses "what it points to" instead of "target" (a term clash); req/top: the subcommands belong to proc; ext-original: only the copy step is provisional; 上次沒來得及收 → "not cleaned up in time".
- **Terms**: ext/readme had "attach/detach" in 3 places, now "add/remove" (glossary, last section). 名單 is "registry list" everywhere in proc/kernel body text. A bare "list" would clash with ext's list, so the heading "Where the list and state are stored" stays as it is. iface and req already use "list". Using "remove" in both ext and hook is fine, because each sits next to its command.

## Left

1. **Size (needs the user)**: three files were already over before sol: spec/readme.md 4515 B (limit 4 KB), base/main.md 8544 B and base/cmd.md 8640 B (limit 8 KB). The zh versions are under the limits. The limit is only a suggestion. Splitting the files would mean restructuring them, which is beyond this review.
2. **ext/main "For example agent and kernel; agent is written too."**: the zh (例如 agent、kernel；agent 也寫) is itself unclear, so the English was left as it is.

## Verdict

The meaning is ready. Item 1 needs the user: split the files, or accept the overage.
