Source: a folder S that a kernel starts a running thing from; it is not running itself. You run S, so its lines are `aos exec`; to start one, ask a kernel (page kernel, `kernel exec`). S is a full path.

# what

## source

The definition an agent is started from: its model line, system text, tools, hooks and extensions as they are just after start. The running agent's `src` points back to it.
Spec: `iface/agent/source.md#/Starting as an agent`

## shipped

`$AOS_HOME/src/` holds `eca-claude`, `fsm-text`, `fsm-image`, `fsm-image-gen`, `human`, `kernel` and `llm`; `$AOS_HOME/src/llm` has only a fake model. They are replaced at each install, so never change them there.
Spec: `iface/base/home/main.md#/What each folder holds`

## human

As shipped, a say or ask to `src/human` returns at once with a fixed acknowledgement, which is not a human-written answer, and the call is done; a reply, if any, comes later by mail. If the person switches it to park, a round waits for them instead and ask ends with exit code 3.
Spec: `iface/llm/impl.md#/human-llm`
Spec, when parked: `iface/agent/park.md#/ask when parked`

## exec metatable

What makes a folder runnable: `S/.exec`, found by the base lookup. `aos which exec S` says which one would run.
Spec: `iface/base/main-metatable.md#/exec`

## files

Defaults may sit in `S/agent/`: `llm`, `system`, `llm-timeout`, `tools/`, `hooks/<event>/notify/` and `hooks/<event>/blockable/`.
Spec: `iface/agent/source.md#/Folder layout`

## extensions

`S/meta.json` lists the domains to carry at start (it must list `agent`), and `S/agent/meta.json` the agent's extensions. Only what is listed is carried. S needs both files; with no extensions, `S/agent/meta.json` is `{"ext": []}`.
Spec: `iface/agent/source.md#/Which extensions the source carries`

# exec

## agent llm

- See the model line an agent starts with:
  `aos exec S agent llm`

Spec: `iface/agent/source.md#/Read-only defaults`

## agent system

- See the system text an agent starts with:
  `aos exec S agent system`

Spec: `iface/agent/source.md#/Read-only defaults`

## agent tools

- See the tools an agent starts with:
  `aos exec S agent tools ls`
- See one of them as its tooldef:
  `aos exec S agent tools get read_file`

Spec: `iface/agent/source.md#/Read-only defaults`

## agent hook

- See the hooks an agent starts with:
  `aos exec S agent hook ls -a`

Spec: `iface/agent/source.md#/Read-only defaults`

## agent ask

- Start it once, ask, get the answer, end it:
  `aos exec S agent ask 'what is in this folder'`

Mind: optional, so a source may not take it; `aos help S agent` says. `iface/agent/source.md#/One-shot agent ask`
Spec: `iface/agent/source.md#/One-shot agent ask`

## help

- See what S takes:
  `aos help S agent`

Mind: S only reads; there is no set, add or rm. Change a running agent instead (page agent). `iface/agent/source.md#/Read-only defaults`
Spec: `iface/base/cmd/help.md#/aos help`

## your own

- Copy a shipped one outside `$AOS_HOME`:
  `mkdir S && cp -a $AOS_HOME/src/fsm-text/. S`
- Nothing else to do: a shipped one holds no link into the install (its `.exec` is a stub plus a `mapping` in `meta.json`, its tools and hooks are stubs), they reach the install through `$AOS_HOME`, which must be set when S runs.
- What S must hold, as a checklist: `$AOS_HOME/iface/agent/decl/source.json`. Each require is a shell line, checked through a running agent `$AOS_OBJ` started from S; its `_note` says what each one checks. Run the ones you pick by hand (page decl).

Mind: never change `$AOS_HOME/src`, and keep keys and machine settings out of it. `iface/base/home/main.md#/No keys or machine settings`
Spec: `iface/base/home/main.md#/Paths pointing in are an interface`

## which exec

- Check that S can be run:
  `aos which exec S`
- Start it under kernel K:
  `aos req K kernel exec --cwd "$PWD" S`

Spec: `iface/base/cmd/which.md#/Explain by operation word`
Spec, where the defaults sit: `iface/agent/source.md#/Folder layout`

# works

## start

What happens when a kernel starts S, in the order it happens:

1. The kernel runs S with `AOS_PROC_SELF` set; without it S does not become an agent. `iface/agent/source.md#/Unknown calls to the source`
2. The new agent carries the domains and extensions S's meta lists. `iface/agent/source.md#/Which extensions the source carries`
3. It takes S's model line; one that cannot be called still starts, with a warning in status. `iface/agent/source.md#/Details/Folder layout`
4. Its cwd is the one `--cwd` gave, else its instance folder; it never looks at S for one. `iface/agent/source.md#/The source has no cwd`
5. From then on the agent's own settings change and S stays as it was. `iface/agent/source.md#/Read-only defaults`
