# kernenv.py: --env NAME=VALUE of kernel exec and setenv ("exec --env" in aos-spec/proc/kernel/exec): checks the pairs, makes the dict the proc keeps.
# Start, wake and a kernel started again give it the same; a value is never put in a message (it may be a secret), only the name.
import json, re

NAME_RE = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
# AOS_PROC_SELF, AOS_KERNEL: the kernel's own ("exec", "AOS_KERNEL" in aos-spec/proc/kernel); AOS_USER_ANSWERS: the kernel's too, from
# K/kernel/user.json (aos-spec/proc/kernel/user.md); AOS_MT_BUSY: not passed on ("exec"); AOS_OBJ, AOS_OP: set by the one that runs it
# ("Who runs the metatable program" in aos-spec/base)
RESERVED = ('AOS_PROC_SELF', 'AOS_KERNEL', 'AOS_USER_ANSWERS', 'AOS_MT_BUSY', 'AOS_OBJ', 'AOS_OP')


def parse(pairs, what='kernel exec', none='nothing was started'):
    """pairs: the --env values in the order given (None: no --env). -> (dict name -> value, '') or (None, why in English).
    The value is all after the first "=" (may be empty, may hold more "=", line breaks, a "~"), taken as it is; the same
    name twice: the last one wins. what, none: the call, and what a refusal did, for the text. why never holds a value."""
    env = {}
    for n, p in enumerate(pairs or (), 1):
        name, eq, value = p.partition('=')
        if not eq:
            return None, (f'{what} --env: the {nth(n)} --env has no "=" (it takes NAME=VALUE; what was given is not '
                          f'repeated here, it may be a secret); {none}')
        if not NAME_RE.fullmatch(name):
            return None, (f'{what} --env: {json.dumps(name)} is not a name this kernel takes ("exec --env" in aos-spec/proc/kernel/exec): ASCII '
                          f'letters, digits and "_" only, not starting with a digit, not empty; {none}')
        if name in RESERVED:
            return None, (f'{what} --env: {name} cannot be given ("exec --env" in aos-spec/proc/kernel/exec): AOS_PROC_SELF and AOS_KERNEL are '
                          'set by the kernel, AOS_USER_ANSWERS comes only from the kernel\'s kernel/user.json, AOS_MT_BUSY is '
                          f'never passed on, AOS_OBJ and AOS_OP are set by the one that runs it; {none}')
        env[name] = value
    return env, ''


def tilde_warning(env, what='kernel exec'):
    """The one line (with its end) for the values that are "~" or start with "~/": taken as they are, not expanded; '' when none is."""
    names = sorted(n for n, v in (env or {}).items() if v == '~' or v.startswith('~/'))
    if not names:
        return ''
    return (f'warning: {what} --env {" ".join(names)}: the value starts with "~", which the kernel does not expand; the program '
            'gets it as it is (many take it as a folder "~" under the cwd): for the home folder give the absolute path, e.g. $HOME/...\n')


def nth(n):
    return f'{n}{"st" if n % 10 == 1 and n % 100 != 11 else "nd" if n % 10 == 2 and n % 100 != 12 else "rd" if n % 10 == 3 and n % 100 != 13 else "th"}'
