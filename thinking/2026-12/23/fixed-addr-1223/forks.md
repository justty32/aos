The five points of fixed-addr-1223 that only he can rule: options, what follows, where each designer stands, and a recommendation only where all three agree.

# Forks

← [README](README.md)｜[agreed](agreed.md)｜for him, in Chinese: [給他看](給他看.md)

Merged by the host from draft-*.md and reply-*.md; no option is the host's own. The repairs in agreed.md and the three links he already ruled do not wait on these.

## 1. What gets a fixed address, beyond today's three?

- (a) Services now. Anything else only when it is needed: many outside stores name it, and callers want the job, not that individual. He approves each name. Follows: little to keep; a later move of an agent still costs edits once.
- (b) Selected jobs or agents now (a project's intake, `user`, `butler`). Follows: fewer edits later; someone must say what happens to unfinished work when the holder changes, and `butler` breaks today (agreed.md).
- (c) Every agent. Follows: every agent is easy to name; names must be handed out, cleaned up and kept unique, and each agent has two spellings.

fable (a), argon (a). astra writes (b), but "starting with infrastructure and admitting the first non-model job only on demonstrated demand", which is (a) in practice. **Recommended: (a), all three. Nobody wants (c).**

## 2. Who makes the links on a fresh tree?

Today nobody: `aos-boot` makes none, and `spec-zh` stops without one.

- (a) The recipe that sets up the services sets the links too; boot stays as it is. Follows: no kernel change; a link can outlive its service.
- (b) The service posts its own name when it starts and takes it back when it stops, as plan9's `/srv`. Follows: a dead service has no name; needs new code, a rule for two services wanting one name, and reverses `proto9/spec/proc/kernel/main-detail.md:83`.
- (c) A list read by `aos-boot`. Follows: automatic; boot must then know the layout, and at boot the services are not there yet.
- (d) By hand, as today. Follows: nothing to build; every new tree lacks them until someone remembers.

fable (a) (was (c)), argon (a), astra (a). **Recommended: (a), all three.**

## 3. How does a stored line name the root?

A role fixes the end of the address, not the front. The llm lines will say `/home/guanyu/aos/run/root/kernel/srv/eca-kernel`; at home the front differs.

- (a) Full path, as planned. Follows: nothing to build; copying an agent to another tree means one `aos-refs` rewrite.
- (b) A short spelling for "my tree's root", folded when stored, as `~` is today. Follows: the same line works in every tree; one new spelling he will see, and code to read it.
- (c) One fixed absolute path that each program sees as its own tree: this is where a mount is really needed. Follows: identical lines everywhere; every agent must start inside its own mount view, and paths in letters need translating.

fable (a) now, (b) when the first store is shared between trees. astra (a), and (c) only for a caller that shows the need. argon gave no final position. **No common recommendation; nobody asks for (b) or (c) now.**

## 4. What to try first?

- (a) Two scratch trees, the same role name, a different fake service behind each. One recipe runs in both and gets two answers; take one link away and that tree says so instead of using the other. Follows: shows something the three links have not shown yet; live tree untouched.
- (b) Move `api-local` for real behind its link and count the edits (expected: none). Follows: proves the saving on the live tree, and lets the spec say "can move"; touches the live tree without another reason to move.

fable (a) (was (b)), astra (a), argon (b). **Two to one; no common recommendation.** He has already ruled that the links be placed and the llm lines rewritten; that goes on either way.

## 5. Should `~/aos/mnt` show `srv`?

He walks the tree through the mount, and it shows procs only.

- (a) Yes, a small `srv` folder there. Follows: he sees what is shared where he already is; each service then appears in two places in that view.
- (b) No; `wf/tools/aos-srv ls` lists them. Follows: the mount keeps showing procs only; one command to know.
- (c) A mark beside the proc ("this one is api-proxy") instead of a second entry. Follows: no doubles; the mount needs a place to show marks.

fable (a), small and later. argon (b). astra: leave the mount, (c) optional. **No common recommendation, and nobody calls it urgent.**
