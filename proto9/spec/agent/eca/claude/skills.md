This file is the "skills" branch of the claude extension: aos-mcp tools, source-defined skills for this agent's CLI, choosing between a tool and a skill, and calling skills.

# claude: skills

← [claude](readme.md)

tools, "Calling a tool", `before_tool`, `tool`, and system: see aos-spec/agent. `tools call`: see aos-spec/agent/tools-call. aos-mcp: see aos-spec/agent/aos-mcp. The CLI adapter and "Three things left alone": see aos-spec/agent/eca. "Slash messages are not put in": see aos-spec/agent/eca/eca-a2a. Starting the CLI, "The user's own settings are left alone", and "Say so when it cannot be done": see main. Below, X is the endpoint of an eca carrying claude and S is its source.

Skill: how-to instructions for Claude Code, in one folder with `SKILL.md` as its entry. Normally, only the one-line description is in the conversation; the CLI reads the full text when using it.

## Tools still go through aos-mcp

The agent's tools (`X agent tools`) reach the CLI through aos-mcp, per "CLI adapter" in aos-spec/agent/eca. Argument checks, `before_tool`, and the `tool` event remain unchanged. The tool names the CLI sees are up to the implementation.

## Skills come from the source

`S/eca/claude/skills/<name>/`: one folder per skill, in Claude Code's skill format. The adapter passes these to the CLI at each start.

- They reach only this agent's CLI. They are not installed in the user's config folder or visible to other agents' CLIs.
- Changes, additions, and removals under `S/eca/claude/skills/` take effect at the next CLI start. Whether an open screen picks them up is up to the implementation.
- The user's and project's skills remain available; this spec leaves them alone. Claude Code's rules resolve name clashes.
- A missing folder means no skills; it is not an error. If skills cannot be passed to the CLI, follow "Say so when it cannot be done" in main.

## Tool or skill

- Use an agent tool if arguments must be checked, `before_tool` must be able to block it, a `tool` event must be kept, or other kinds of llm must use it.
- Use a skill if it is only how-to instructions (steps, templates, files to read). Unlike system, it does not occupy the conversation every round.
- Commands a skill tells the CLI to run use the CLI's own tools, not the agent (see "Three things left alone" in aos-spec/agent/eca). A skill that needs to touch aos things names the agent tool to call.

## Calling a skill

- The model reads the description and decides whether to use it.
- `X agent say /<name>`: pass the message unchanged to the CLI, which treats it as a skill call.
- While the screen is open, eca-a2a does not put in slash messages (see "Slash messages are not put in" in aos-spec/agent/eca/eca-a2a). A person calls the skill by typing in the screen.

## A skill is not an agent tool

`X agent tools ls` does not list skills, and `X agent tools call` cannot call them.

When the CLI changes to another kind, it does not read `S/eca/claude/skills/`. Put essential agent rules in system or a tool description, not only in a skill.
