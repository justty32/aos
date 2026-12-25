aos: a strange, Unix-minded OS framework for the age of AI agents. This is its handbook: one short page per thing, in the manner of tldr. What it is, lines that do things with it, how it works; every answer ends in the spec rule behind it.

# how

- See what X is:
  `aos help X`
- See the parts of a page (`json_ls` is a tool; the word after it is its `path`):
  `json_ls $AOS_HOME/doc/handbook/mail.md`
- See every task of a part (tool `json_ls`, with `depth` 2):
  `json_ls $AOS_HOME/doc/handbook/mail.md#/req`
- Get one answer (tool `json_get`):
  `json_get $AOS_HOME/doc/handbook/mail.md#/req/mail send`
- The same in a shell, where the two tools are not commands (`json_get` likewise):
  `echo '{"path": "$AOS_HOME/doc/handbook/mail.md#/req", "depth": 2}' | aos exec $AOS_HOME/tool/base/json_ls`
- Search all pages, with a shell:
  `grep -rni timer $AOS_HOME/doc/handbook`

A word that `aos help X` lists under `# aos req X` as a domain (`agent`, `kernel`, `llm`, `webchat`...) is a page here. Only `# aos exec X` means X is a source or a tool. Every page can be read whole.

# parts

- what: what the thing is, in a sentence or two.
- req: lines that ask a running thing to do something (`aos req`). A heading is the words you type.
- exec: lines you run yourself, on a folder or with your own terminal (`aos exec`).
- works: how it works inside, a few steps in the order they happen.

`req` and `exec` are the two groups `aos help X` prints. Starting a thing is a request to a kernel whose word happens to be `exec`: page kernel, part `req`.

# read

- paths: a pointer starts at `$AOS_HOME`. `spec/...md#/<heading>` is one spec rule, and `json_get` takes it as it is. How the specs are laid out is in `spec/readme.md#/How to read`
- X: the root of the thing you aim at. Yourself is `$AOS_AGENT_SELF`. The kernel over you is `$AOS_KERNEL`. Other capitals (K, S, R, L, W...) are said in the first line of their page.
- flags: a line is one way that works. For all flags write `help` where `req` or `exec` is. If `help` answers `unknown call`, X runs older code and the usage is in the error. `spec/base/call-help.md#/help`
- no shell: `what` and `works` are all yours. A `req` or `exec` line you cannot send, so mail it to an agent that has a shell.
- the spec wins: the specs are the rules. Where a line here and a spec differ, the spec is right.

# things

- agent: a running agent, you or another. Talk to it, pause and cancel, compacting, goals, its model and tools. `doc/handbook/agent.md`
- agent-history: the conversation: list, change, clear. `doc/handbook/agent-history.md`
- mail: letters between agents. Send, read, answer. `doc/handbook/mail.md`
- timer: run a program for an agent later or again and again. `doc/handbook/timer.md`
- hook: run a program when something happens; the events. `doc/handbook/hook.md`
- eca: an agent with a CLI screen. Open, close, look; what the CLI does itself. `doc/handbook/eca.md`
- eca-kernel: the slots for coding CLIs on one computer. Who holds, who waits, the limits. `doc/handbook/eca-kernel.md`
- wca: an agent whose model is a web chat. `doc/handbook/wca.md`
- attention: the queue in front of the user. Ask the user, tell the user, get the answer. `doc/handbook/attention.md`
- kernel: what starts things and keeps them. Start, kill, list, sleep, wake; an agent under you. `doc/handbook/kernel.md`
- kernel-agent: start an agent under you or next to you, give it work, stop it. `doc/handbook/kernel-agent.md`
- proc: any running thing. Stop, state, log, what it may see. `doc/handbook/proc.md`
- llm: an llm kernel. Its models, one call, use, the queue. `doc/handbook/llm.md`
- webchat: a web chat page as a running thing. Send, conversations, limits. `doc/handbook/webchat.md`
- source: a folder a kernel starts from. See its defaults, make your own. `doc/handbook/source.md`
- decl: how a spec folder says what X must do; read the decl files, run the requires you pick. `doc/handbook/decl.md`
- tool: a tool an agent may call. What it takes, the shipped ones, giving one to an agent. `doc/handbook/tool.md`
- home: what is installed. The `aos` command, the folders, the three env names, which version. `doc/handbook/home.md`
- pictures: drawing a diagram or status picture as text: ASCII, box lines, SVG, one HTML page; when and how to ask for a generated image. `doc/handbook/pictures.md`
