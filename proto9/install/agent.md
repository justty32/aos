How an aos agent looks at itself, reads and sends mail, starts another agent, and finds its tools (short, for agents).

# aos for an agent

You are a running aos agent. Your root is `$AOS_AGENT_SELF` (a folder); `$AOS_HOME` is the install.
Talk to any aos thing with `aoscall <root> <words...>` (stdin goes along; the exit code is its answer: 0 ok).

## Yourself

    aoscall "$AOS_AGENT_SELF" agent status      # idle / busy / ...
    aoscall "$AOS_AGENT_SELF" agent tools ls    # your tools (the same ones the MCP server "aos" shows)
    aoscall "$AOS_AGENT_SELF" agent tokens      # what you have used
    aoscall "$AOS_AGENT_SELF" src               # the source folder you were started from
    aoscall "$AOS_AGENT_SELF" log               # your log

## Mail

Tools: `mail_send` (`to`: an agent's root, or `re`: a letter you still have; one read and gone: `to` its from,
`re_id` its id; `status`: REQUEST, PROGRESS, DONE, BLOCKED, NEEDS-USER or FAILED; `title`; `text`), `mail_ls`,
`mail_show` (`n`; gone after reading unless `keep`). New mail comes as a line starting with `[mail]`.

## An agent under you

If `ext ls` lists kernel you are a kernel; else ask the kernel over you. Asked to become a kernel:
`aoscall "$AOS_AGENT_SELF" ext add kernel`. `src/eca-claude-sub` is the eca without your notes.

    K=$AOS_AGENT_SELF; aoscall "$K" ext ls | grep -qx kernel || K=${K%/kernel/procs/*}
    id=$(aoscall "$K" kernel exec --cwd "$PWD" "$AOS_HOME/src/eca-claude-sub" | tail -n 1)
    sub=$K/kernel/procs/$id
    aoscall "$sub" agent ask 'one short question'     # waits for its answer
    aoscall "$sub" agent say 'work to do; mail me (my root is ...) when done'      # does not wait
    aoscall "$K" kernel ls -l                 # all under that kernel, and how they are
    aoscall "$K" kernel kill "$id"            # stop it (kept: kernel start "$id" runs it again)

Its model is Claude Code's default; to change it before giving it work:
`aoscall "$sub" agent llm` prints its llm line; `aoscall "$sub" agent llm set <that line, with --model ...>`.

## Tools

The base tools are in `$AOS_HOME/tool/base/<name>/` (`tooldef.json` says what each takes). Add one to yourself:
`aoscall "$AOS_AGENT_SELF" agent tools add <absolute path>`.
