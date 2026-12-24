# kernenv.py: kernel exec --env NAME=VALUE ("exec --env" in aos-spec/proc/kernel/exec): checks the pairs, makes the dict the proc keeps.
# Start, wake and a kernel started again give it the same; a value is never put in a message (it may be a secret), only the name.
import json, re

NAME_RE = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
# AOS_PROC_SELF, AOS_KERNEL: the kernel's own ("exec", "AOS_KERNEL" in aos-spec/proc/kernel); AOS_USER_ANSWERS: the kernel's too, from
# K/kernel/user.json (aos-spec/proc/kernel/user.md); AOS_MT_BUSY: not passed on ("exec"); AOS_OBJ, AOS_OP: set by the one that runs it
# ("Who runs the metatable program" in aos-spec/base)
RESERVED = ('AOS_PROC_SELF', 'AOS_KERNEL', 'AOS_USER_ANSWERS', 'AOS_MT_BUSY', 'AOS_OBJ', 'AOS_OP')


def parse(pairs):
    """pairs: the --env values in the order given (None: no --env). -> (dict name -> value, '') or (None, why in English).
    The value is all after the first "=" (may be empty, may hold more "="), with no line break; the same name twice: the
    last one wins. why never holds a value."""
    env = {}
    for n, p in enumerate(pairs or (), 1):
        name, eq, value = p.partition('=')
        if not eq:
            return None, (f'kernel exec --env: the {nth(n)} --env has no "=" (it takes NAME=VALUE; what was given is not '
                          'repeated here, it may be a secret); nothing was started')
        if not NAME_RE.fullmatch(name):
            return None, (f'kernel exec --env: {json.dumps(name)} is not a name this kernel takes ("exec --env" in aos-spec/proc/kernel/exec): ASCII '
                          'letters, digits and "_" only, not starting with a digit, not empty; nothing was started')
        if name in RESERVED:
            return None, (f'kernel exec --env: {name} cannot be given ("exec --env" in aos-spec/proc/kernel/exec): AOS_PROC_SELF and AOS_KERNEL are '
                          'set by the kernel, AOS_USER_ANSWERS comes only from the kernel\'s kernel/user.json, AOS_MT_BUSY is '
                          'never passed on, AOS_OBJ and AOS_OP are set by the one that runs it; nothing was started')
        if '\n' in value:
            return None, (f'kernel exec --env: the value of {name} has a line break (not taken; the value is not repeated '
                          'here); nothing was started')
        if value == '~' or value.startswith('~/'):
            return None, (f'kernel exec --env: the value of {name} starts with "~", which the kernel does not expand (a '
                          'program would take it as a relative path under the cwd); give the absolute path, e.g. '
                          '$HOME/...; nothing was started')
        env[name] = value
    return env, ''


def nth(n):
    return f'{n}{"st" if n % 10 == 1 and n % 100 != 11 else "nd" if n % 10 == 2 and n % 100 != 12 else "rd" if n % 10 == 3 and n % 100 != 13 else "th"}'
