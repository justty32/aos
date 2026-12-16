This folder (spec-new) holds the new specs: spec/ covers how specs are split, laid out, and written; base (with iface, req, ext, hook, home under it) proc (with kernel under it), llm, and agent have moved here; the rest have not.

# spec-new

← [proto9](../README.md)

Version: 0.1.0. All of spec-new shares one version. Individual specs do not state their own version or which version of another spec they need.

This English version is the master. The Chinese version is `proto9/spec-zh` and follows this one.

Specs that have not moved are still in `proto9/iface`.

## Contents

| File | What it is |
|---|---|
| [spec/](spec/readme.md) | How the specs in this folder are split, laid out, and written: the four blocks and their order, file names and sizes, wording and layout |
| [base/](base/readme.md) | The base spec for everything; its subdomains, in order: iface, req, ext, hook, home |
| [proc/](proc/readme.md) | The proc spec: the calls every running thing must answer; its subdomain is kernel |
| [llm/](llm/readme.md) | The llm interface: how stdin, stdout, and the exit code are written when calling an llm; branches for images and tooldef; its subdomain is llm kernel |
| [agent/](agent/readme.md) | The agent spec: how a running agent converses, is controlled, asks the model, uses tools, registers hooks, and starts again; its extensions and timer, mail under it |
| [impl/](impl/readme.md) | The implementation spec: how the code that implements aos is laid out, sized, named, and checked; rules for every language, with py and cpp under it |
