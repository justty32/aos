# rules.py: the words of p9ft -- interface names, --have / --nohave / --view values, and top folders named as rules (have=a,b,nohave=c); parsing only, nothing read from the disk.
import re


def spec_ok(x):
    """An interface name is a domain name (or kernel): letters, digits, "_", "-" (no "+": one interface per --view item)."""
    return bool(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_-]*', x))


def plain(x):
    """A top folder name: not empty, no "/", "=", ",", not starting with "." or "@"."""
    return bool(x) and '/' not in x and '=' not in x and ',' not in x and x not in ('.', '..') and not x.startswith(('@', '.'))


def parse_specs(opt, s):
    """--have / --nohave value: "a,b,c" -> ['a', 'b', 'c'] (plain names). Raises ValueError."""
    out = s.split(',')
    for x in out:
        if not spec_ok(x):
            raise ValueError(f'{opt}: bad interface name "{x}" in "{s}": want plain names split by commas, e.g. {opt} agent,kernel')
    return out


def parse_views(s):
    """--view value: "p1,p2,p3=x" -> [('p1', None), ('p2', None), ('p3', 'x')]. Raises ValueError."""
    out = []
    for item in s.split(','):
        name, eq, spec_name = item.partition('=')
        if not plain(name) or (eq and not spec_ok(spec_name)):
            raise ValueError(f'--view: bad item "{item}" in "{s}": want NAME or NAME=SPEC split by commas '
                             f'(plain names, one interface each), e.g. --view normals,agents=agent')
        out.append((name, spec_name or None))
    return out


def parse_rule_name(name):
    """A top folder named as a rule (user paragraphs 330, 354): "have=a,b", "nohave=q", "have=a,c,nohave=b", and the
    same with ";" between the groups, "have=a,c;nohave=b" (";" needs quotes in a shell). Split on "," and ";": a word
    with "=" starts a group, one without goes on the group before. Either order, each key at most once, no name both
    in have and nohave (nothing would be kept, as with --have a --nohave a). Returns (have, nohave) lists, or None
    when the name is not such a rule (then it is simply not there: No such file or directory)."""
    groups = {}
    key = None
    for word in name.replace(';', ',').split(','):
        k, eq, v = word.partition('=')
        if eq:
            if k not in ('have', 'nohave') or k in groups:
                return None
            key, groups[k] = k, []
        elif key is None:
            return None
        else:
            v = word
        if not spec_ok(v):
            return None
        groups[key].append(v)
    if not groups:
        return None
    have, nohave = groups.get('have', []), groups.get('nohave', [])
    return None if set(have) & set(nohave) else (have, nohave)
