This folder (spec) holds the new specs: spec/ says how specs are written; base (with req, ext, home under it) proc (with hook, kernel, ns under it), cost, claim, llm, webchat, agent, and other (with peer, folder under it) are here; "How to read" says where to start.

# spec

Version: 0.1.0. All of spec shares one version. Individual specs state no version, own or needed; only the name of a folder kept at a version does.

This English version is the master; edit only this tree. The Chinese tree `proto9/spec-zh` is made on demand by `wf/tools/spec-zh` (`sync` for the whole tree), kept out of git, with its record `.gen` beside the pages. Programs, `decl.json` and `test/` are in this tree only.

## How to read

- In each spec folder read `readme.md` first. It is at most 4 KB and ends with `## Contents` (one row per file, one sentence each) or with a line pointing to `index.md`. A small spec is all in `readme.md`. `main/` has no readme: its files are listed one level up.
- Other files are at most 8 KB, so any file can be read whole.
- A folder holds a few kinds of file. `main.md` or `main/` is main: read it first. `<word>.md` is a branch: read it when you need it. `<name>-detail.md` (split into `<name>-detail-<word>.md` when long), `main/detail.md`, or `## Details` at the end of a file fills in a rule: formats, flags, exit codes, failures. `impl.md` holds what our implementation chose; the spec does not require it.
- A domain's name is its folder's name: `eca` is the folder `agent/eca/`. When folders share a name, write the path from the top: `kernel` is `proc/kernel/`, `llm/kernel/`, or `agent/eca/kernel/`.
- A heading is the name of a rule. Most action words are headings: `say`, `ask`, `timer add`, `exec`, `ctl stop`. In one spec no two rules share a heading.
- One heading is in at most three files of a spec: the rule in main or a branch, its details under the same heading, and our choice in `impl.md`. Search the spec's folder for the heading once to find all three.
- `"<heading>" in aos-spec/<path>` is that heading in the folder `<path>` of this tree. Links go only one level up or down, so walk down one level at a time.
- The specs come in the order of the table below: base, proc, cost, claim, llm, webchat, agent, other, then impl. A later spec uses the words of earlier ones: a word not explained where you read it is explained earlier, most often in base.

## Contents

| File | What it is |
|---|---|
| [spec/](spec/readme.md) | How the specs in this folder are split, laid out, and written: the four blocks and their order, file names and sizes, wording and layout |
| [base/](base/readme.md) | The base spec for everything; its subdomains, in order: req, ext, home |
| [proc/](proc/readme.md) | The proc spec: the calls every running thing must answer; its subdomains, in order: hook, kernel, ns |
| [cost/](cost/readme.md) | Cost types and stats, with money and time as conversion targets |
| [claim/](claim/readme.md) | Assessments of execs, self-claim files, measurers, and interface matching |
| [llm/](llm/readme.md) | The llm interface: how argv, stdin, stdout, and the exit code are written when calling an llm; branches for images in, images out, and tooldef; its subdomain is llm kernel |
| [webchat/](webchat/readme.md) | The webchat interface: a web chat page wrapped as a proc that can be called; `send` one message and wait for the answer, conversations, the queue and the limit, keep-or-delete; branches for required and optional, hook |
| [agent/](agent/readme.md) | The agent spec: how a running agent converses, is controlled, asks the model, uses tools, registers hooks, and starts again; its extensions and timer, mail under it |
| [other/](other/readme.md) | Specs outside the domains: peer, a port for another machine that carries letters between two trees; folder, a folder for tidying |
| [impl/](impl/readme.md) | The implementation spec: how the code that implements aos is laid out, sized, named, and checked; rules for every language, with py and cpp under it; std under it holds the choices of our standard implementation |
