# ecastepsgit.py: what one git or aos call read, wrote and asked, for eca-steps-view's Bash reading (ecastepsbash.py;
# README.md, eca-steps). git: diff / show / blame read their paths; status, log... only look; a subcommand that writes
# says where when it can (git mv a b, git rm a, git restore a, git checkout -- a, git clone URL D, git init D, git worktree
# add D, git config --file F) and is known: true only then; every other writing one (commit, push, fetch, reset, stash,
# branch -D, remote set-url, config...) says what: repo, sure: false and is known: false, and so is a subcommand not here.
import re

from ecastepsbash import join, split

OPTARG = {'-C', '-c', '--git-dir', '--work-tree', '--namespace'}
SUBARG = set('-m -F -b -B -c -C -o -u -n -t --message --file --author --depth --branch --origin --reference --template '
             '--separate-git-dir --set-upstream-to --format --date --since --until --upload-pack --shallow-since'.split())
SUBARG_OF = {     # a subcommand's own options that take a value (git restore -s REV: REV is not a path)
    'restore': {'-s', '--source', '--pathspec-from-file'},
    'clone': SUBARG | set('-j --jobs --config --filter --shallow-exclude --server-option --bundle-uri --reference-if-able '
                          '--ref-format'.split()),
    'blame': SUBARG | {'-L', '-S', '--contents', '--ignore-rev', '--ignore-revs-file'},
    'init': SUBARG | {'--object-format', '--ref-format', '--initial-branch'},
}
GIT_READ = {'diff', 'show', 'blame'}
GIT_NOREAD = {'--stat', '--numstat', '--shortstat', '--name-only', '--name-status', '--dirstat', '--summary', '--quiet',
              '--check', '--raw', '-s', '--no-patch'}
GIT_LOOK = set('status log shortlog describe rev-parse rev-list ls-files ls-tree ls-remote cat-file grep reflog help '
               'version merge-base for-each-ref name-rev show-ref whatchanged count-objects var check-ignore '
               'show-branch cherry'.split())
BRANCH_LIST = {'-l', '--list', '-a', '--all', '-r', '--remotes', '-v', '-vv', '--verbose', '--contains', '--merged',
               '--no-merged', '--show-current', '--points-at', '--format', '--sort'}
CONFIG_READ = {'--get', '--get-all', '--get-regexp', '--list', '-l', '--show-origin', '--get-urlmatch', '--name-only'}
REMOTE_WRITE = {'add', 'set-url', 'remove', 'rm', 'rename', 'set-head', 'set-branches', 'prune', 'update'}
REV = re.compile(r'(HEAD|@|ORIG_HEAD|FETCH_HEAD)|[0-9a-f]{7,}$|main$|master$|origin/')


def git(v, p, cwd):
    """-> known: True when what it read and wrote is all said."""
    args, k, d = p['args'], 0, cwd
    while k < len(args) and args[k]['text'].startswith('-'):
        o = args[k]['text']
        if o == '-C' and k + 1 < len(args):
            d = None if (d is None and not args[k + 1]['text'].startswith(('/', '~'))) else join(d, args[k + 1]['text'])
        k += 2 if o in OPTARG else 1
    if k >= len(args):
        return True
    sub, rest = args[k]['text'], args[k + 1:]
    by = 'git ' + sub
    texts = [a['text'] for a in rest]
    after = rest[texts.index('--') + 1:] if '--' in texts else None
    opts, ops = split(rest, SUBARG_OF.get(sub, SUBARG))
    flags = {o for o, _ in opts}

    def repo(what='repo'):
        v.wrote.append({'path': d if d is not None else '.', 'by': by, 'what': what, 'sure': False})
        return False
    if sub in GIT_READ:
        if any(o.split('=')[0] in GIT_NOREAD for o in flags):
            return True
        paths = after if after is not None else [w for w in ops if not REV.match(w['text']) and '..' not in w['text']]
        for w in paths:
            last = w['text'].rstrip('/').rsplit('/', 1)[-1]
            v.path('read', w, d, by, sure=after is not None or '.' in last or w['text'].endswith('/'))
        revs = [w for w in ops if REV.match(w['text']) or '..' in w['text']]
        if not paths and sub == 'diff':      # two revisions (a..b, a b): the repo only; one or none: the tree too
            two = len(revs) > 1 or any('..' in w['text'] for w in revs)
            v.read.append({'path': d if d is not None else '.', 'by': 'git diff', 'what': 'repo' if two else 'tree',
                           'sure': d is not None})
        return True
    if sub in GIT_LOOK:
        return True
    if sub == 'branch':
        if flags & BRANCH_LIST or (not ops and not flags):
            return True
        return repo()
    if sub == 'remote':
        return repo() if ops and ops[0]['text'] in REMOTE_WRITE else True
    if sub == 'config':
        if flags & CONFIG_READ or (len(ops) == 1 and not any(o.startswith('--unset') for o in flags)):
            return True
        f = next((val for o, val in opts if o in ('-f', '--file') and val), None)
        if f:
            v.path('wrote', f, d, by)
            return True
        where = '~/.gitconfig' if '--global' in flags else '/etc/gitconfig' if '--system' in flags else None
        v.wrote.append({'path': where or join(d, '.git/config') if (where or d) else '.git/config', 'by': by,
                        'what': 'config', 'sure': False})
        return False
    short = ''.join(o[1:] for o in flags if o[:1] == '-' and o[1:2] != '-')
    staged = '--cached' in flags or '--staged' in flags or (sub == 'restore' and 'S' in short)
    if sub == 'restore' and staged and ('--worktree' in flags or 'W' in short):
        staged = False      # git restore -S -W a: the file too
    if sub in ('mv', 'rm', 'restore') and ops and not staged:
        for w in (after if after is not None else ops):
            v.path('wrote', w, d, by)
        return True
    if sub == 'checkout' and after is not None:
        for w in after:
            v.path('wrote', w, d, by)
        return True
    if sub == 'clone' and ops:
        if len(ops) > 1:
            v.path('wrote', ops[1], d, by, what='repo')
            return True
        name = ops[0]['text'].rstrip('/').rsplit('/', 1)[-1].rsplit(':', 1)[-1]
        name = name[:-4] if name.endswith('.git') else name
        v.wrote.append({'path': join(d, name) if d else name, 'by': by, 'what': 'repo', 'sure': False})
        return False
    if sub == 'init':
        if ops:
            v.path('wrote', ops[0], d, by, what='repo')
            return True
        return repo()
    if sub == 'worktree' and ops and ops[0]['text'] in ('add', 'remove', 'move'):
        for w in ops[1:2] if ops[0]['text'] != 'move' else ops[1:3]:
            v.path('wrote', w, d, by, what='tree')
        return repo()
    if sub == 'clean':
        return repo('tree')
    if sub == 'reset' and '--hard' in flags:
        return repo('tree')
    return repo()


def aos(v, p):
    a = p['args']
    if not a:
        return
    sub = a[0]['text']
    if sub == 'req' and len(a) > 1:
        words = [w['text'] for w in a[2:]]
        it = {'to': a[1]['raw'] if a[1]['subst'] else a[1]['text'], 'via': 'aos req', 'what': ' '.join(words[:3])[:200],
              'sure': not a[1]['subst']}
        if words[:3] == ['agent', 'mail', 'send']:
            to = next((a[k + 1] for k in range(2, len(a) - 1) if a[k]['text'] == '--to'), None)
            it.update(via='mail', to=to['text'] if to else '(reply: its sender)', sure=bool(to) and not to['subst'])
        v.asked.append(it)
    elif sub in ('read', 'cat'):
        for w in a[1:]:
            v.path('read', w, '/', 'aos ' + sub)
    elif sub in ('write', 'create', 'touch', 'mkdir', 'remove', 'rm', 'wstat', 'mv'):
        for w in a[1:]:
            if not w['text'].startswith('-') and '=' not in w['text']:
                v.path('wrote', w, '/', 'aos ' + sub)
