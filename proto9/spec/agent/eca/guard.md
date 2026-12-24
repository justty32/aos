This file is the "guard" branch of the eca spec: the hook that stops three slips before a Bash step of the CLI runs, its mode, what it stops and what it cannot, and when it cannot be attached.

# eca: the guard

← [eca](readme.md)

The CLI, the screen, a round off screen, "Three things left alone", and "The adapter uses AOS_AGENT_SELF": see main. llm-self: see aos-spec/agent/llm-self. log: see aos-spec/proc. "The user's own settings are left alone": see aos-spec/agent/eca/claude main. Below, X is the endpoint of an eca.

The CLI's own tools do not go through the agent ("Three things left alone"). The guard is eca's own hook on the CLI: it looks at a Bash step before it runs and stops the three slips below. It belongs to eca, not to an extension: an eca with or without claude, with or without eca-a2a, has it.

## Every start of the CLI

The guard applies to every start of the CLI: the screen and each round off screen are the same agent, and what protects one protects the other.

- The guard needs a hook that runs before a tool step, one aos knows: Claude Code has it. Other CLIs (codex, pi, agy) cannot be guarded ([When the guard cannot be attached](#when-the-guard-cannot-be-attached)).
- The guard is attached at a start: a mode set to `block` does not reach a screen already open without it.
- The steps event file stays the screen's ("The steps event file" in events); the guard does not.

## The mode

`X/eca/guard/mode` holds one word:

- `off`, or no such file, or anything else: nothing is judged.
- `log`: each Bash step is judged, never stopped.
- `block`: judged, and a step judged deny is stopped; the CLI gets a sentence for the model saying why.

A changed mode counts from the next Bash step in the screen. Off screen, a round is one start: a mode that was `off` (or had no file) at the start counts from the next start; once the guard is attached, a changed mode counts from the next Bash step.

## What it stops

Only Bash steps are judged; other tools and events pass.

- `no-destroy-outside-scratch`: deleting or resetting (`rm -r`, `find -delete`, `git reset --hard`, `git clean -f` and the like) aimed outside the scratch folders.
- `no-heredoc-into-repo`: writing a file in a repo through the shell (`cat`, `echo`, `printf`, `tee` into it); the CLI's Write tool is the way.
- `no-bare-ls`: a bare `ls` where its output is read (inside `$( )`, on the left of a pipe); alone on its line it is only noted.

The scratch folders and repos can be set per eca, and each rule can be switched off on its own: a rule switched off is not judged, so it neither stops nor leaves a line (impl). Settings that cannot be read switch nothing off.

## Each judged step is one line

A step judged (deny, unsure, or noted) is one line in the guard's log file under `X/eca/guard/`, in `log` and in `block`. A step with nothing to say leaves no line.

## Unsure passes

When a rule cannot tell, the step passes, with a line.

## A broken guard passes

Input it cannot read, an error, or running too long: the step passes, with a line. A broken guard must not stop the worker.

## What it cannot stop

- A command written into a script file and then run.
- A command put together from variables.
- Changing a repo with `cp`, `mv`, `sed -i` and the like.
- The CLI's Write and Edit tools (they are the right way).

## When the guard cannot be attached

The guard goes in through the settings file aos hands the CLI at that start, for the agent the CLI adapter works for. It cannot be attached when:

- The CLI has no hook before a tool step that aos knows (codex, pi, agy).
- The CLI's flags carry their own `--settings`: nothing of ours is handed over ("The user's own settings are left alone").
- The mode is `block` and the llm line gives the CLI env of its own, which can change how it runs. In `log` the guard goes in as always, with no warning.
- A round's llm call would go out without `AOS_AGENT_SELF` (the agent does not carry llm-self): the adapter does not know the agent ("The adapter uses AOS_AGENT_SELF" in main). The agent looks at this as the call goes out. compact's call for the summary is refused then anyway ("No compacting without AOS_AGENT_SELF" in [restart.md](restart.md)).

Then, by the mode:

- `block`: the CLI is not started. A round off screen is a failed llm call; `open` returns non-zero, nothing opened. stdout says why in English and what to do. A guard that should block must not be dropped silently.
- `log`: the CLI starts without the guard; one warning line in X/log at each such start.
- `off` or no mode file: nothing.
