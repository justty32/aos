This folder (spec-new) holds the new specs: spec/ covers how specs are split, laid out, and written; base (with iface, req, ext, hook, home under it) proc (with kernel, ns under it), llm, webchat, and agent are here.

# spec-new

← [proto9](../README.md)

Version: 0.1.0. All of spec-new shares one version. Individual specs do not state their own version or which version of another spec they need.

This English version is the master. The Chinese version is `proto9/spec-zh` and follows this one.

`proto9/iface` holds the old copy of these specs. It is frozen: read it, do not change it.

## Contents

| File | What it is |
|---|---|
| [spec/](spec/readme.md) | How the specs in this folder are split, laid out, and written: the four blocks and their order, file names and sizes, wording and layout |
| [base/](base/readme.md) | The base spec for everything; its subdomains, in order: iface, req, ext, hook, home |
| [proc/](proc/readme.md) | The proc spec: the calls every running thing must answer; its subdomains are kernel and ns |
| [llm/](llm/readme.md) | The llm interface: how stdin, stdout, and the exit code are written when calling an llm; branches for images and tooldef; its subdomain is llm kernel |
| [webchat/](webchat/readme.md) | The webchat interface: a web chat page wrapped as a proc that can be called; `send` one message and wait for the answer, conversations, the queue and the limit, keep-or-delete; branches for required and optional, hook |
| [agent/](agent/readme.md) | The agent spec: how a running agent converses, is controlled, asks the model, uses tools, registers hooks, and starts again; its extensions and timer, mail under it |
| [impl/](impl/readme.md) | The implementation spec: how the code that implements aos is laid out, sized, named, and checked; rules for every language, with py and cpp under it |
