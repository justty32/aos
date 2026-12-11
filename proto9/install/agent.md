How an aos agent looks at itself, reads and sends mail, starts another agent, and finds its tools (short, for agents).

# aos for an agent

You are a running aos agent. Your root is `$AOS_AGENT_SELF` (a folder); `$AOS_HOME` is the install.
Ask an aos thing with `aos req <root> <words...>` (stdin goes along; exit code 0 = ok).
It adds no `--from`: talking to another agent, write `--from "$AOS_AGENT_SELF"` yourself.

## Yourself

Read the files `$AOS_AGENT_SELF/state`, `.../log`, `.../agent/status` (idle / busy / ...), or ask:

    aos req "$AOS_AGENT_SELF" state  # the same as the file
    aos req "$AOS_AGENT_SELF" agent tools ls  # your tools
    aos req "$AOS_AGENT_SELF" agent tokens  # what you have used
    aos req "$AOS_AGENT_SELF" src  # the folder you started from

## Mail

Tools: `mail_send` (`to`: an agent's root, or `re`: a letter you still have; one read and gone: `to` its from,
`re_id` its id; `status`: REQUEST, PROGRESS, DONE, BLOCKED, NEEDS-USER or FAILED; `title`; `text`), `mail_ls`,
`mail_show` (`n`; gone after reading unless `keep`). New mail comes as a line starting with `[mail]`.

## An agent under you

If `ext ls` lists kernel you are a kernel; else ask the kernel over you (your root up to `/kernel/procs/`). Asked to become a kernel:
`aos req "$AOS_AGENT_SELF" ext add kernel`. `src/eca-claude-sub` is the eca without your notes.

    K=$AOS_AGENT_SELF; aos req "$K" ext ls | grep -qx kernel || K=${K%/kernel/procs/*}
    id=$(aos req "$K" kernel exec --cwd "$PWD" "$AOS_HOME/src/eca-claude-sub" | tail -n 1)
    sub=$K/kernel/procs/$id
    aos req "$sub" agent ask --from "$AOS_AGENT_SELF" 'one short question'  # waits for its answer
    aos req "$sub" agent say --from "$AOS_AGENT_SELF" 'work; mail me when done'  # does not wait
    aos req "$K" kernel ls -l  # all under that kernel
    aos req "$K" kernel kill "$id"  # stop it (kept: kernel start "$id" runs it again)

To change its model before giving it work:
`aos req "$sub" agent llm` prints its llm line; `aos req "$sub" agent llm set <that line, with --model ...>`.

## Tools

The base tools are in `$AOS_HOME/tool/base/<name>/` (`tooldef.json` says what each takes). Add one to yourself:
`aos req "$AOS_AGENT_SELF" agent tools add <absolute path>`.
