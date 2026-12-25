# ecaopts: eca-llm's own flags (own_opts), the ones the agent puts in, and the agent's llm line split by them.
import os
import re

CLIS = ('claude', 'codex', 'pi', 'agy')     # agy: the Antigravity CLI, through its ACP server (ecaagy.py)
A2A_WAIT = 30.0       # T of "Delivered" in aos-spec/agent/eca/eca-a2a: 30 s unless --a2a-wait says otherwise
LLM_NAMES = ('eca-llm', 'aos-eca-llm')     # eca-llm in lib/, aos-eca-llm its command in bin/

A2A_CLIS = ('claude',)     # eca-a2a: the CLIs with an inbox here (codex and pi: none), the implementation's to say


# eca-llm's own flags the agent puts in, not set by hand -> the key of own_opts' opts
AGENT_FLAGS = {'--claude-carried': 'claude', '--cli-compact': 'compact'}
# --env: names aos sets itself (ecalib.FOREIGN_ENV too), and names that decide what programs load or run (env_refused)
ENV_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*\Z')
ENV_OURS = ('CLAUDE_CODE_DISABLE_CRON', 'CLAUDE_CODE_PLUGIN_DIRS')
ENV_LOAD_PREFIXES = ('LD_', 'DYLD_', 'BASH_FUNC_')
ENV_LOADS = ('PATH', 'SHELL', 'IFS', 'ENV', 'BASH_ENV', 'SHELLOPTS', 'BASHOPTS', 'ZDOTDIR', 'NODE_OPTIONS', 'NODE_PATH',
             'PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP', 'PERL5LIB', 'PERL5OPT', 'RUBYLIB', 'RUBYOPT')
LINE_FLAGS = ('--env', '--merge-settings', '--eca-kernel', '--a2a', '--no-a2a', '--a2a-wait', '--fresh')      # eca-llm's own that a person writes
MASK = '***'        # what `agent llm` prints in place of an --env value
UNLISTED_WHY = 'its eca ext list has no eca-a2a ("X eca ext add eca-a2a" takes it on)'


def env_refused(name):
    """Why --env (and a --merge-settings file's "env") may not set name -> the reason, or ''."""
    import ecalib      # here: ecalib imports this module
    if not ENV_NAME.match(name):
        return 'it is not a variable name (letters, digits and _, not starting with a digit)'
    other = 'to give it to the whole proc: kernel exec --env'
    if name.startswith('AOS_') or name in ecalib.FOREIGN_ENV or name in ENV_OURS:
        return f'aos sets it itself; {other}'
    if name.startswith(ENV_LOAD_PREFIXES) or name in ENV_LOADS:
        return f'it decides what programs load or run; {other}'
    return ''


def env_word(word):
    """The word after --env -> (name, value); bad: ValueError, which never holds the value."""
    name, eq, value = word.partition('=')
    if not eq:
        raise ValueError('--env wants NAME=VALUE; the word given to it has no "="')
    if not ENV_NAME.match(name):
        raise ValueError(f'--env wants NAME=VALUE: what stands before the first "=" is not a variable name')
    why = env_refused(name)
    if why:
        raise ValueError(f'--env may not set {name}: {why}')
    if value == MASK:
        raise ValueError(f'--env {name}: "***" is what `agent llm` prints in place of a value; give the value again')
    return name, value


def mask_env(words):
    """words with the value of every --env NAME=VALUE / --env=NAME=VALUE, anywhere in them, as `***`."""
    def mask(w):
        name, eq, _ = w.partition('=')
        return f'{name}={MASK}' if eq else MASK
    out = list(words)
    for i, f in enumerate(words):
        if f.startswith('--env='):
            out[i] = '--env=' + mask(f[6:])
        elif i and words[i - 1] == '--env' and f != '--env':
            out[i] = mask(f)
        elif i and out[i - 1] in (MASK, '--env=' + MASK) and not f.startswith('-'):      # no "=" in "--env NAME VALUE": the value is what stands before the next flag
            out[i] = MASK
    return out


def shown(llm):
    """The llm words as they may be printed: in an eca-llm line every --env value is `***` (also among the CLI's own
    flags: a CLI may have such a flag, and a value of it is hidden all the same); else as they are."""
    words = list(llm or [])
    if not words:
        return words
    head = words[0]
    if head.startswith('$'):      # a replaced word: look at what it stands for
        try:
            import aos_later
            head = aos_later.replace([head])[0]
        except Exception:      # noqa: BLE001 -- only shown: a line that cannot be replaced is masked all the same
            head = LLM_NAMES[0]
    return mask_env(words) if os.path.basename(os.path.realpath(head)) in LLM_NAMES else words


def own_prefix(argv):
    """argv (eca-llm <cli> ...) -> (i, n) for each of eca-llm's own flags at the front, in order: the words argv[i:i+n].
    The one list of them outside own_opts, which judges them."""
    i = 2
    while i < len(argv):
        f = argv[i]
        if f in ('--a2a-wait', '--eca-kernel', '--env', '--merge-settings') or f == '--bin' and argv[1] == 'agy':      # a value follows
            n = 2
        elif (f in ('--fresh', '--a2a', '--no-a2a', '--a2a-unlisted') or f in AGENT_FLAGS
              or f.startswith(('--a2a-wait=', '--eca-kernel=', '--env=', '--merge-settings='))):
            n = 1
        else:
            return
        yield i, n
        i += n


def agent_free(argv):
    """argv (eca-llm <cli> ...) with the agent's own flags (--a2a-unlisted, AGENT_FLAGS) taken out of eca-llm's own-flag
    prefix: only the agent says them (agentclaude.eca_flags), one written into the line by hand counts for nothing."""
    out, end = list(argv[:2]), 2
    for i, n in own_prefix(argv):
        if argv[i] != '--a2a-unlisted' and argv[i] not in AGENT_FLAGS:
            out += argv[i:i + n]
        end = i + n
    return out + list(argv[end:])


def env_of(llm):
    """The agent's llm argv -> {name: value} of the --env words in eca-llm's own-flag prefix, the other flags not judged
    (a line as saved has words not replaced yet, which own_opts may refuse); {} when it is no eca-llm."""
    if split_llm(llm) is None:
        return {}
    env = {}
    for i, n in own_prefix(llm):
        if llm[i] == '--env' or llm[i].startswith('--env='):
            name, eq, value = (llm[i][6:] if n == 1 else ''.join(llm[i + 1:i + 2])).partition('=')
            if eq:
                env[name] = value
    return env


def misplaced(cli, rest):
    """Refuse (ValueError, no value in it) one of eca-llm's own flags written among cli's flags, rest: the CLI does not know it
    and would end at once. codex has an --env of its own, whose word has no "=": left to it."""
    for i, f in enumerate(rest):
        name, eq, word = f.partition('=')
        if f == '--':      # the CLI's flags end here
            return
        if name not in LINE_FLAGS or name == '--env' and cli == 'codex' and '=' not in (word if eq else ''.join(rest[i + 1:i + 2])):
            continue
        raise ValueError(f'{name} is eca-llm\'s own flag and stands among the flags of {cli}, which does not know it: '
                         f'write it right after "{cli}", before {cli}\'s own flags')


def own_opts(flags, cli=None):
    """eca-llm's own flags, before the CLI's: --no-a2a / --a2a (the last counts; eca-a2a is on where the CLI has an inbox,
    A2A_CLIS, off when the CLI's flags carry their own --settings), --a2a-wait S (T of "Delivered" in aos-spec/agent/eca/eca-a2a), --fresh (a new
    conversation each round without a screen), --eca-kernel K (the eca kernel's root, an absolute path: opts "kernel"), --bin P (agy's program),
    --env NAME=VALUE (any number: env of the CLI alone, opts "env" {name: value}; env_refused), --merge-settings F (claude: a
    settings file of the person's, merged under aos's own: opts "merge"); and the agent's own, put in by it at each call
    (agentclaude.eca_flags): --a2a-unlisted, --claude-carried (opts "claude": it carries the claude extension),
    --cli-compact (opts "compact": this call is the CLI's /compact). -> (opts, the CLI's flags); bad value, or one of them
    behind a flag of the CLI (misplaced; with cli given): ValueError."""
    opts, i, no, unlisted = {'a2a': True, 'wait': A2A_WAIT, 'off': '', 'fresh': False, 'bin': '', 'kernel': '', 'claude': False,
                             'compact': False, 'env': {}, 'merge': ''}, 0, False, False
    while i < len(flags):
        f = flags[i]
        if f == '--a2a-unlisted':     # put in by the agent: its source does not list eca-a2a
            unlisted, i = True, i + 1
        elif f in AGENT_FLAGS:        # put in by the agent: what it decided for this call (aos-spec/agent/eca/claude)
            opts[AGENT_FLAGS[f]], i = True, i + 1
        elif f == '--fresh':
            opts['fresh'], i = True, i + 1
        elif f == '--bin' and i + 1 < len(flags) and cli in (None, 'agy'):     # the CLI's program, not on PATH
            opts['bin'], i = flags[i + 1], i + 2
        elif f == '--env' or f.startswith('--env='):
            if '=' not in f and i + 1 >= len(flags):
                raise ValueError('--env wants NAME=VALUE')
            name, value = env_word(f[6:] if '=' in f else flags[i + 1])
            opts['env'][name] = value
            i += 1 if '=' in f else 2
        elif f == '--merge-settings' or f.startswith('--merge-settings='):
            v = f.split('=', 1)[1] if '=' in f else (flags[i + 1] if i + 1 < len(flags) else '')
            if not v.startswith('/'):
                raise ValueError(f'--merge-settings wants the absolute path of a JSON settings file, not "{mask_env([v])[0]}"')
            if cli is not None and cli != 'claude':
                raise ValueError(f'--merge-settings is only for claude (Claude Code\'s settings file), not {cli}')
            opts['merge'] = v
            i += 1 if '=' in f else 2
        elif f == '--eca-kernel' or f.startswith('--eca-kernel='):
            v = f.split('=', 1)[1] if '=' in f else (flags[i + 1] if i + 1 < len(flags) else '')
            if not v.startswith('/'):
                raise ValueError(f'--eca-kernel wants the eca kernel\'s root, an absolute path, not "{mask_env([v])[0]}"')
            opts['kernel'] = v
            i += 1 if '=' in f else 2
        elif f in ('--a2a', '--no-a2a'):
            no = f == '--no-a2a'
            i += 1
        elif f == '--a2a-wait' or f.startswith('--a2a-wait='):
            v = f.split('=', 1)[1] if '=' in f else (flags[i + 1] if i + 1 < len(flags) else '')
            try:
                w = float(v)
            except ValueError:
                raise ValueError(f'--a2a-wait wants seconds (a number >= 0), not "{mask_env([v])[0]}"')
            if not w >= 0:
                raise ValueError(f'--a2a-wait wants seconds (a number >= 0), not "{mask_env([v])[0]}"')
            opts['wait'] = w
            i += 1 if '=' in f else 2
        else:
            break
    rest = list(flags[i:])
    if cli is not None:      # None: the line is only looked at or shown
        misplaced(cli, rest)
    own = any(f == '--settings' or f.startswith('--settings=') for f in rest)
    if own and opts['merge']:
        raise ValueError("--merge-settings and the CLI's own --settings cannot both be there: use one of them")
    if cli is not None and cli not in A2A_CLIS:
        opts['off'] = f'{cli} has no inbox'
    elif unlisted:
        opts['off'] = UNLISTED_WHY
    elif no:
        opts['off'] = '--no-a2a'
    elif own:
        opts['off'] = "the CLI's flags have their own --settings, left as they are"
    opts['a2a'] = not opts['off']
    return opts, rest


def split_llm(llm):
    """The agent's llm argv -> (cli, the CLI's flags without eca-llm's own, which a2a_of gives) when it is eca-llm, else None."""
    if not llm or os.path.basename(os.path.realpath(llm[0])) not in LLM_NAMES or len(llm) < 2 or llm[1] not in CLIS:
        return None
    try:
        return llm[1], own_opts(llm[2:])[1]
    except ValueError:
        return llm[1], shown(llm)[2:]      # bad own flags: only looked at or shown, never run (eca open refuses them)


def a2a_of(llm):
    """The agent's llm argv -> eca-llm's own options (own_opts), or None when it is no eca or they are bad."""
    if split_llm(llm) is None:
        return None
    try:
        return own_opts(llm[2:], llm[1])[0]
    except ValueError:
        return None
