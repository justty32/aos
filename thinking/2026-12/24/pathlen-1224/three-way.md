Three-way reading of pathlen-1224: where fable, astra and argon agree and differ on path length limits in aos, the final conclusion, and the decisions for the user.

# pathlen-1224: three-way reading (fable, astra, argon)

**Process.** Fable (one draft, made from a fact sheet read out of the code), astra (a GPT-family model), argon (a Google model). The outside
parties first answered without the facts and without seeing any draft (62 s, 67 s). In round 2 they got a summary of the facts and the others'
conclusions and answered point by point (22 s, 34 s); a fable reader did the same with both outside drafts. All answered. Limits: that
summary mentioned only one of the two 256 limits fable wants raised, so argon's objection on the second is already met in fable's draft;
fable replied before seeing their round 2. Nothing was run; sizes and depths are arithmetic or estimates.

## 1. What all three agree on

- The full real path stays the one address: stored, sent and compared whole. No hash, no flat store, no limit on nesting.
- Three things must be kept apart: the address, the spelling used for one system call, and the form shown to people and agents.
- The 107-byte socket limit is solved on Linux by going through the open folder (`/proc/self/fd/...`); sockets longer than that are in use
  today. Never `chdir` inside a library with threads.
- What stops something first is aos's own rule: a caller name of at most 256 characters. With ordinary names an agent 7 to 11 levels deep
  would be refused every model call. Fix that first.
- What misleads today is display: names cut to the first 40 characters without a mark make siblings look the same. Keep the tail, mark the
  cut, lengthen until distinct, and never cut silently.
- A FUSE mount path is good for showing and typing; it is turned back into the real path before use and never becomes a second identity.

Both outside parties moved here after seeing the facts: astra from walking deep trees step by step, argon from shortening the layout.

## 2. Real disagreements

**A. Is 4096 the right new number?**
- Fable: yes, the length of a path; about 10 lines of code (estimate).
- Astra: 4096 characters can be more than the system's 4096 **bytes** (the closing zero included), and a file name still has to fit behind it.
- Favoured: astra. Count bytes, and leave room for the longest suffix inside a folder (119 bytes seen today). The exact number is a detail.

**B. Shorten the layout (`kernel/procs/<id>` to `p/<id>`, ids at most 32)?**
- Argon, round 1: yes, it saves 11 bytes a level and helps on Windows. Round 2: not needed on Linux, the other two repairs come first.
- Astra: eight levels with 32-character ids are already 280 characters, over Windows' 260. Fable: it would move every stored address.
- Favoured: do not. Only Windows would gain, and not for certain.

**C. Systems without `/proc` (macOS, Windows)?**
- Fable's draft: a clear error is enough. Argon: that is no plan; macOS allows only 104 bytes.
- Favoured: argon in part. Fable now adds a small single-thread launcher that enters the folder first. The Windows build was not read by anyone.

**D. Cut names in logs?**
- Fable: one shown form for lists and logs. Astra: in lists yes; a log keeps the full name, because "distinct" today may clash tomorrow.
- Favoured: astra. A list can be compared as a whole when it is printed; a log line cannot.

## 3. What the outside parties saw that the fable draft missed

- Astra: order of the repair. If one kernel accepts long names while another still drops them silently, the books disagree on who called.
  Set one rule for caller names, change the receivers first, refuse openly what is not supported.
- Astra: a short alias or an open folder handed to a shut-in proc can show it more than it may reach.
- Astra: resolve a mount path before **comparing**, not only before storing or sending.
- Astra: opening the parent folder by its full path still meets PATH_MAX. (Only at 51 levels or more; not a matter now.)
- Argon: look for every other silent length limit inside aos, not only the two found. Nobody has done that search completely.
- Argon: the outside programs (tmux, tar, the LLM command lines) may have trouble in very deep folders; not checked.

## 4. The fable party's final conclusion

1. The address is the full real path, stored, sent and compared whole; call spelling and shown form are separate and never stored.
2. Raise aos's own 256 to 4096 first, after checking every reader of that field; a refusal names the limit and the length it got.
   (Astra's byte count in 2A came after this was written.)
3. One function for shown forms: tail kept, `...` in front, lengthened until distinct; never taken as input.
4. Sockets: one shared helper with O_PATH (needs a test); a single-thread launcher where `/proc` is missing; no socket directory, no hash.
5. A mount or folder handle given to a shut-in proc shows only what it may reach. Shortening the layout and the Windows side go to the
   Windows line.

## 5. Decisions for the user

1. When is the 256 limit repaired (both kernels together)?
   - [ ] Now, on its own (recommended)
   - [ ] With the mount-path work already decided on 12-17
   - [ ] When a tree reaches nesting 6 (today at most 4)
2. How do lists show a long name?
   - [ ] The tail with `...`, lengthened until distinct; logs keep the full name (recommended)
   - [ ] Always the full path
   - [ ] As today
3. Windows' 260 characters?
   - [ ] Give the numbers to the Windows line; here only a recipe that finds paths that are too long (recommended)
   - [ ] Read the Windows build now
   - [ ] Windows programs reach the tree only through a mount
4. How long may a new name be?
   - [ ] 64, as today
   - [ ] 32 (the longest in use is 15)
