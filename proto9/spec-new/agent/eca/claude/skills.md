This file is the "skills" branch of the claude extension: the agent's tools still go through aos-mcp, skills come from the source and reach only this agent's CLI, what to make a tool and what to make a skill, and how to call one; details at the end.

# claude: skills

← [claude](readme.md)

tools, "Calling a tool", `before_tool`, `tool`, and system: see aos-spec/agent. `tools call`: see aos-spec/agent/tools-call. aos-mcp: see aos-spec/agent/aos-mcp. The CLI adapter and "Three things left alone": see aos-spec/agent/eca. "Slash messages are not put in": see aos-spec/agent/eca/eca-a2a. Starting the CLI, "The user's own settings are left alone", and "Say so when it cannot be done": see main. Below, X is the endpoint of an eca carrying claude and S is its source.

Skill: a set of how-to instructions for Claude Code, one folder whose entry is `SKILL.md`. Normally only its one-line description is in the conversation; the full text is read when it is used.

## Tools still go through aos-mcp

The agent's tools (`X agent tools`) reach the CLI through aos-mcp, per "CLI adapter" in aos-spec/agent/eca: argument checks, `before_tool`, and the `tool` event all stay. The tool names the CLI sees are up to the implementation.

## Skills come from the source

`S/eca/claude/skills/<name>/`: one folder per skill, in Claude Code's skill format. The adapter hands these to the CLI each time it starts the CLI.

- They reach only this agent's CLI: they are not installed in the user's config folder, and other agents' CLIs do not see them.
- Changing, adding, or removing anything under `S/eca/claude/skills/` counts from the next start of the CLI. Whether an open screen picks it up is up to the implementation.
- The user's own skills and the project's skills stay available; this spec leaves them alone. When names collide, Claude Code's rules decide which wins.
- No such folder means no skills; it is not an error. If they cannot be handed over, follow "Say so when it cannot be done" in main.

## Tool or skill

- Make it an agent tool if its arguments must be checked, `before_tool` must be able to block it, a `tool` event must be kept, or other kinds of llm must use it too.
- Make it a skill if it is only instructions for "how to do this" (steps, templates, which files to read). Unlike system, it does not take up the conversation every round.
- A command a skill tells the CLI to run is run by the CLI's own tools: it does not go through the agent (see "Three things left alone" in aos-spec/agent/eca). A skill that must touch aos things names the agent tool to call.

## Calling a skill

- The model reads the description and decides whether to use it.
- `X agent say /<name>`: this message is handed to the CLI as is, and the CLI takes it as a call to that skill.
- While the screen is open and the message would go in through eca-a2a: slash messages are not put in (see "Slash messages are not put in" in aos-spec/agent/eca/eca-a2a). To call one, a person types it in the screen.

## A skill is not an agent tool

`X agent tools ls` does not list skills, and `X agent tools call` cannot call them.

When the CLI is changed to another kind, `S/eca/claude/skills/` is not read. Put rules the agent cannot do without into system or a tool's description, not only into a skill.

## Details

### Skills come from the source

How they are handed over is up to the implementation. Example: the adapter writes a plugin folder under `X/eca/claude/` for this start only and hands it over with `--plugin-dir`; skills handed over this way carry the plugin's name in front of their own.
