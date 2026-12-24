# ecaguardrules.py: the guard's X/eca/guard/conf.json: the rules' names, what the file may say, and which rules it switches off.
# Read by eca-guard-hook and, through rules_off, by the agent's peek; it imports nothing of the judging (ecaguard.py).
import json
import os
import stat

RULES = ('no-destroy-outside-scratch', 'no-heredoc-into-repo', 'no-bare-ls')
CONF = 'conf.json'
CONF_MAX = 1 << 20


def read(root):
    """X/eca/guard/conf.json -> (the dict, {} when there is none, what was wrong with it or None). A wrong file counts as
    none: every default, all rules on. Opened without waiting, so a FIFO there holds nobody."""
    f = os.path.join(root, 'eca', 'guard', CONF)
    if not os.path.lexists(f):
        return {}, None
    try:
        fd = os.open(f, os.O_RDONLY | os.O_NONBLOCK)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):      # the bare fd: open() on a folder would not close it
                raise ValueError('not a plain file')
            with open(fd, 'rb', closefd=False) as fh:
                conf = json.loads(fh.read(CONF_MAX))
        finally:
            os.close(fd)
        if not isinstance(conf, dict):
            raise ValueError('not a JSON object')
        for k in ('scratch', 'repos'):
            if k in conf and not (isinstance(conf[k], list) and all(isinstance(x, str) and x for x in conf[k])):
                raise ValueError('%s is not a list of folders' % k)
        if 'rules' in conf:
            rules = conf['rules']
            if not isinstance(rules, dict):
                raise ValueError('rules is not an object')
            for k, v in rules.items():
                if k not in RULES:
                    raise ValueError('rules: there is no rule %s; the rules are %s' % (k[:60], ', '.join(RULES)))
                if not isinstance(v, bool):
                    raise ValueError('rules: %s is not true or false' % k)
    except (OSError, ValueError, RecursionError) as x:
        return {}, '%s: %s' % (CONF, str(getattr(x, 'strerror', None) or x)[:200])
    return conf, None


def off(conf):
    """The names of the rules a conf read() accepted switches off, in the order of RULES."""
    return [r for r in RULES if conf.get('rules', {}).get(r) is False]


def rules_off(root):
    """-> [the names of the rules switched off for the agent at root]; [] when conf.json is bad. Never raises."""
    try:
        return off(read(root)[0])
    except Exception:      # noqa: BLE001 -- only shown: nothing about the file may break who asks
        return []
