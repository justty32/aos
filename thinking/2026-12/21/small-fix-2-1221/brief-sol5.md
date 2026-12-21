Task for sol5 on line small-fix-2-1221 (repo /home/guanyu/repo/aos): four small doc fixes and one error hint, from the newcomer round 4 notes.

Rules: edit ONLY the files named below. Change nothing else: no rewording, no reflowing, no "while I am here" fixes. Docs are Traditional Chinese (keep the style of the lines around); program output is English. Lines at most 200 characters. Write only the one test named below, nothing more.

Background: thinking/2026-12/21/newcomer-r4-1221/README.md, the K table (K18–K21).

1. K18 — proto9/install/docs/03-update-and-faq.md, section「換版」, the paragraph under the code block. The two developer-only steps (the `warning: … neither installed nor declared` / `tool_installed` / `tool_not_installed` sentence, and the `wf/tools/waiting-reinstall` sentence) are not for an installed user. Move those two sentences, nearly verbatim, into one short note at the end of that section, starting with「開發者附註（在 repo 裡換版的人）：」. The user part keeps only: same path, stop first, roll back, old agents keep old prompts, installing only what is committed.

2. K20 — proto9/install/docs/01-tree-and-run.md, section「起停」, the sh code block. Add one line after the `agent ask` line:
   `aos req ~/aos/run/root kernel ls -l   # 列出跑著的東西、狀態和從哪起的`
   (keep the column alignment style of the other comments roughly; do not touch other lines).

3. K21 — wf/workflows/testing/04-新人從零走一遍.md, step 5 (the line starting「5. 4 丙：」). Rewrite only that step: first `tmux -L <畫面名> capture-pane -p -t <畫面名>` to see which page is up; on the first two pages (color theme, security notes) press `Enter`; only at「Trust this folder?」press `Down` then `Enter` (Enter on its first choice「No, exit」closes the screen). Then `agent ask` again; before it is answered ask returns 3 (keep that sentence).

4. K19 — proto9/lib/base/cmd/aoshelpobj.py, function main, the branch `if not os.path.lexists(x):`. When X does not exist AND contains no `/`, the said line gets a hint so a newcomer typing `aos help agent mail` learns that domain words go after a root. Exactly:
   `<x>: no such file or folder; a word such as agent, kernel or mail goes after the root of what takes it: aos help <root> <x> [words...]`
   where `<x> [words...]` is `shlex.join([x] + list(words))` (so for `aos help agent mail` the tail reads `aos help <root> agent mail`). Keep exit code 2 (WRONG). When X contains `/`, the line stays exactly as today. Keep the file under 24 KB and lines under 200 characters; if the header comment needs it, add at most a few words.
   Test: add ONE check to an existing test that already runs `aos` against an installed home, preferably proto9/test/base/stub-view.sh or the closest file that already calls `aos help`; it runs `aos help agent mail` from a folder with no `agent` entry and checks exit 2 and that stderr contains `aos help <root> agent mail`. Do not create a new test file unless no existing one fits.

When done, reply with one line per item: the file and what changed. Do not commit, do not run git.
