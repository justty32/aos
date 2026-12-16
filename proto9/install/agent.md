How an aos agent looks at itself, reads and sends mail, starts another agent, and finds its tools.

# aos for an agent

You are a running aos agent. Your root is `$AOS_AGENT_SELF` (a folder); `$AOS_HOME` is the install.
Ask an aos thing with `aos req <root> <words...>` (stdin goes along; exit 0 = ok).
It adds no `--from`; to another agent write `--from "$AOS_AGENT_SELF"` yourself.
Not sure what a thing takes: `aos help <path> [words...]` (the lines under `# aos req ...` / `# aos exec ...` are what to type after it).
What a call costs, before making it: `aos cost <path> [exec|req words...]` (what it declares itself, in its `.cost`; exit 1 = nothing declared).

## Yourself

Read the files `$AOS_AGENT_SELF/state`, `.../log` (only when it was started with --log; may be `log.txt`), `.../agent/status` (idle / busy / ...), or ask:

    aos req "$AOS_AGENT_SELF" state  # = the file
    aos req "$AOS_AGENT_SELF" agent tools ls  # your tools
    aos req "$AOS_AGENT_SELF" agent tokens  # what you have used
    aos req "$AOS_AGENT_SELF" src  # the folder you started from

## Mail

Tools: `mail_send` (`to`: an agent's root, or `re`: a letter you still have; one read and gone: `to` its from,
`re_id` its id; `status`; `title`; `text`; `topic`: which matter, kept by a reply), `mail_ls`,
`mail_show` (`n`; gone after reading unless `keep`). New mail, and at start what you left unread: a `[mail]` line.

## An agent under you

Your kernel is `$AOS_KERNEL` (you, if `ext ls` lists kernel). To become one: `aos req "$AOS_AGENT_SELF" ext add kernel`; to stop: `ext rm kernel` (yours sleep till added back).

    K=$AOS_AGENT_SELF; aos req "$K" ext ls | grep -qx kernel || K=$AOS_KERNEL
    id=$(aos req "$K" kernel exec --cwd "$PWD" "$AOS_HOME/src/eca-claude" | tail -1)
    sub=$K/kernel/procs/$id
    aos req "$sub" agent ask --from "$AOS_AGENT_SELF" 'one short question'  # waits; --image /abs/a.png adds a picture
    aos req "$sub" agent say --from "$AOS_AGENT_SELF" 'work; mail me when done'  # does not wait
    aos req "$K" kernel ls -l  # all under that kernel
    aos req "$K" kernel kill "$id"  # stop it (kernel start "$id" runs it again)

Its model, before giving it work: `aos req "$sub" agent llm` prints it; `... agent llm set <that line, --model ...>`.

## Tools

The base tools are in `$AOS_HOME/tool/base/<name>/` (`tooldef.json`: what each takes). Add one to yourself:
`aos req "$AOS_AGENT_SELF" agent tools add <absolute path>`.

`aos which <op> <path>`: 0 metatable found; 1 none, default runs (not a failure).
