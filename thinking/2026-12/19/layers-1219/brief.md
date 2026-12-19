This is the briefing for fable and astra on the user's three layers of aos (segments 723–726): rulings that bind, layer 1, and his older words (part 1 of 2; collected 12-19 by four sonnet readers, put together by opus-B).

# layers-1219 / brief, part 1

← [layers-1219](README.md) | Part 2: [brief-2](brief-2.md) (§3 layer 2, §4 layer 3, §5 what is missing).

Paths are from the repo root. The user's words are verbatim in 「」; the rest is summary. His full text is short: read segments 723–724 in `thinking/quotes/aos-原話/第722段起.md:5-6` and 725–726 in `第725段起.md:4-5` before anything else.

## 0. Rules that bind this round

- **Direction is his** (AGENTS.md rule 5). user.md: 「需求還不清楚時先發想，不急著出計畫與架構。」 He is still thinking: layer 1's metaphor is 「基本是廢話並且不太妥當，之後有空我會再去更精確的描述」 (723); on gcc/gdb 「我也還在想」 (725). Do not fix his words for him.
- **Settle by precedent yourselves** (`wf/workflows/common/user.md:20`): when C, Unix or plan9 already answers it, state the choice in one line. Source: 「改意思這種東西他媽的還好意思問我，媽的蠢問題」.
- **Interface level, not function level**: an interface is 「宣告+程式+規範，三位一體」 (`think-1219/README.md:33`; origin seg 706, 12-14: 「你甚至可以三位一體」). Spec form: `proto9/spec/spec/structure.md:66`.
- **.decl rulings, 12-19** (`thinking/2026-12/19/think-1219/README.md:21-37`, `he-1219.md:9`), do not reopen: base ops stay plan9's, no walk; include = claim, like C; included but not done = claimer's risk; new meaning = new name/version (`<name>-x.y.z`); `.iface` retired, layout comparison kept as one implementation; no `$lua` in v1; 「檔案不要進.decl，.decl保持小巧簡潔，如同C .h。」
- **Deferred by him**: kernel scheduling and resource management 「都是可以後續自己做」 (723); a real user interface 「等以後真的有需求了」 (724); distilling LLMs into fixed programs 「這個自然而然就會發生，所以不提」 (722); decl steps 6–8 (portable marks, moving more domains, help from decl) wait for his nod (`decl-v1-1219/README.md:77-79`); eca-kernel measures cpu/mem but does not limit, and does not close idle screens (`wf/progress/doing-eca.json`, eca-kernel).
- **Already on his idea list** (`wf/progress/later.json`, `ideas-after-1216`, 12-16): 「一些特殊成本，包括token額度，人類可理解性/專注力，確定性等，然後去做一些特殊的kernel」 and 「弄一些能快速建樹的範本，並且是用腳本配lib的方式」. No progress entry exists for kernel stacking, RSI or the compiler.

## 1. Layer 1: the filesystem as the language

**What the base spec says** (`proto9/spec/base/`):
- Object = anything a unix path points to, file or folder (`main.md:9-19`). A domain is a named set of rules, nestable (subdomains); an object has a domain by what it can do, not by a folder existing (`main.md:22-30`).
- Seven base operations: 「stat, read, write, create, remove, wstat, exec」 (`main.md:85`); six from 9P, exec added; 「Nothing else is an operation」 (`:93`). walk belongs to the user (`main-detail.md:37-50`).
- Metatable = program files named prefix + op (`.exec`, `.read`), prefixes from `AOS_MTPP`; no upward lookup; 「the object author's suggestion, not a lock」 (`main-metatable.md:11-57`). `.aosm` is the one reserved name.
- aoslua = 「a semantic model: objects, the seven base operations, and metatable lookup. It is not a Lua interpreter」 (`main.md:81`). One may follow part of it but must not then claim all.
- Calls: `aos req|exec <object> <domain>… <action>` (`call.md:16-17`); every level answers `help`, and `help <word>…` looks one level deeper without changing anything (`call-help.md:15-32`).

**.decl v1** (`proto9/spec/base/decl*.md`, `thinking/2026-12/19/decl-v1-1219/`):
- An interface = one folder in the spec tree: `decl.json` + spec pages + program; its name is its address `aos-spec/<path>` (`main.md:34`). Four exist: `base/req`, `base/ext`, `proc`, `agent/timer`.
- `include`: 「Including is claiming」, entries come in like a C header, own entries laid over (`decl.md:55`); nothing enforces it (`decl.md:99`).
- `at`: mounts an included decl under words, put after the first word of each `exec`/`req` key; nested `at` join outer first; other op keys only without `at` (`decl-include.md:49-54`).
- `aos decl X` prints the flattened whole; `--claims` prints only what X includes; `--check` is 「the linker」: checks entries against X's `help`/metatables, lists `unresolved` and `clash`, exit 1; the writer runs it, nothing runs it automatically (`spec/base/cmd/decl-check.md:9-41`; code `proto9/lib/base/cmd/aosdeclcheck.py`, `aosdeclcmd.py:14`).
- **Not installed.** All five steps are committed, but `~/aos/home` is from 12-18 and its `aosdeclcmd.py` has no `--claims` (checked). The live tree runs pre-v1 decl.

**Fold/expand and views today.** No spec page defines fold, expand, view or consensus. Closest pieces:
- Fold/expand: `help` walking (name → one level down); `aos decl X` (expanded) vs `--claims` (folded to interface names); `index_view` (`proto9/tool/base/index_view/.exec`, one line per entry, no expand).
- View: `p9ft --view P=X` mounts the tree showing only procs that fit interface X; procs left out vanish and their children are lifted up (`proto9/tool/p9ft/p9ft:9-23`). It is the only literal "view by interface". `ext ls` lists what a level carries (`spec/base/ext/main.md:24-26`).
- Nothing expands an *action* into the actions it is made of. A `req` word maps to a program, not to a visible composition.

**His older words on views and consensus:**
- 504 (12-12): 「有了名字(位址)，你才算存在。在此之上的就是視角……我只看到你的一部分(只看kernel界面)，那你對我來說就是kernel……而界面，就是世界之間的共識。」
- 385 (12-10): 「在aoslua中，一切都是可尋址物件，並且受到metatable影響，cd/ls/rm等操作在各物件中都會有所不同，這就是視角切換的基礎。」
- 488 (12-12): 「視角就是aos ls，或是類似那個fuse工具」
- 512 (12-12): 「界面(共識)->動態物件與錨點->組合語言與C語言與kernel」, with the risk that a false claim, trusted, brings chaos.
- Older notes: `thinking/2026-11/12/metainfo-views.md` (public vs private views, proto8); `thinking/2026-11/28/aos通用介面兩套-1128.md`.

## 2. His older words on compilers, trajectories, the company (for layer 3)

- 385 (12-10): 「5.完成地位等同於C,gcc,gdb的東西，這是後續的蓋屋工具」; 「aos主要提供的是各類方便工具，讓你能輕鬆設計自己的aos C/gcc/gdb。」
- 426 (12-11), on AI coding: 「不妨將其視作一個有幾率失敗，或者說不合我們要求的編譯器。而我們下給AI的判斷，就是所謂原始碼。」
- 484, 487 (12-12): 「llm是混沌的，我就寫出多個確定性的軌跡」; 「之後有空再去幫忙想想，如果可以寫不同視角下的軌跡，然後再來做生成。然後還有相應的gdb。」
- 502 (12-12), the lua lib: 「我們取其未來無數可能性中的一種，嘗試用程式去捕捉與做出反應，從而讓他的軌跡符合我們的預期」
- 429 (12-11): 「一開始應該會是一人公司，然後才慢慢去擴充團隊。」 443: 「員工就是run底下這些跑着的物件」
- 11-19 (`aos-vs-c-1119/00-使用者原話.md:16,30`): 「然後以後也用編譯、重新編譯來說，不要再用生、重生這樣」; 「不必一定要全部對回原始碼，畢竟我們都是狀態機了。」
