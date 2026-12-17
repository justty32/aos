# ecastepstable.py: the program table of eca-steps-view's Bash reading (ecastepsbash.py; README.md, eca-steps "Bash 怎麼翻"):
# which programs read, write or touch nothing, which options take a value (OPTARG), and which options are known to take
# none (NOARG: an option of a program listed there that is in neither makes the word after it sure: false).
import re

NOEFFECT = set('cd pushd popd echo printf true false : test [ [[ ]] export unset set local declare typeset read exit '
               'return shift wait trap pwd let readonly alias unalias shopt break continue umask ulimit hash getopts '
               'fi then do done else elif esac'.split())     # builtins: not listed in ran
QUIET = set('sleep kill ps date whoami id uname hostname seq yes basename dirname expr which type env printenv nproc '
            'free uptime df clear tput tty jobs sync'.split())     # programs known to read and write no file
READERS = set('cat head tail less more wc nl od xxd hexdump strings tac md5sum sha1sum sha256sum sha512sum b2sum '
              'cksum file diff cmp comm paste column fold fmt base64 sort uniq cut rev shuf expand unexpand source . '
              'bat zcat bzcat xzcat'.split())
NAMES = set('ls tree du stat realpath readlink'.split())     # read names of files, not what is in them
GREPS = set('grep egrep fgrep rg ag ack'.split())
WRITERS = set('tee touch mkdir rm rmdir unlink shred truncate'.split())
COPIERS = {'cp': 'read', 'mv': 'wrote', 'ln': None, 'install': 'read'}     # last operand (or -t DIR) written; the others
INTERP = set('python python3 python2 pypy3 node nodejs perl ruby lua lua5.1 lua5.4 luajit bash sh zsh dash ksh'.split())
OPTARG = {     # options that take the next word as their value
    'head': '-n -c --lines --bytes', 'tail': '-n -c -s --lines --bytes --pid --sleep-interval',
    'sort': '-k -t -o -S -T --key --field-separator --output --buffer-size --temporary-directory',
    'cut': '-d -f -c -b --delimiter --fields --characters --bytes', 'nl': '-b -d -f -h -i -l -n -s -v -w',
    'od': '-A -t -j -N', 'xxd': '-s -l -c', 'fold': '-w', 'column': '-s -c', 'base64': '-w', 'uniq': '-f -s -w',
    'paste': '-d', 'tac': '-s', 'diff': '-U -C -L -x -X -I -S -F -W -D --exclude --exclude-from --label',
    'truncate': '-s -r --size --reference', 'shred': '-n -s --iterations --size',
    'grep': '-e -f -m -A -B -C -d -D --regexp --file --max-count --exclude --include --exclude-dir --exclude-from '
            '--label --binary-files --devices --directories --context --after-context --before-context',
    'rg': '-e -f -m -A -B -C -g -t -T -M --glob --type --regexp', 'sed': '-e -f -l --expression --file',
    'awk': '-f -v -F -i -E --file --assign --field-separator --include --exec','cp': '-t -S --suffix --target-directory', 'mv': '-t -S --suffix --target-directory',
    'ln': '-t -S --suffix --target-directory', 'install': '-m -o -g -t -S --mode --owner --group --target-directory',
    'mkdir': '-m --mode', 'touch': '-d -r -t --date --reference', 'ls': '-I -w -T --ignore --width --tabsize',
    'du': '-d -B -t -X --max-depth --block-size --threshold --exclude-from', 'stat': '-c --format --printf',
    'find': '', 'chmod': '--reference', 'git': '-C -c --git-dir --work-tree --namespace',
}
OPTARG = {k: set(v.split()) for k, v in OPTARG.items()}
NOARG = {     # program: its short options that take no value (LONG_NOARG: long ones; STOP_AT: one after which the rest of
    # the word is its value, sed -i.bak)
    'cat': 'AbeEnstTuv', 'head': 'qvz0123456789', 'tail': 'fFqvz0123456789', 'wc': 'cmlLw', 'sort': 'bdfgiMhnRrVcCmsuz',
    'uniq': 'cdDiuz', 'cut': 'snz', 'nl': 'p', 'diff': 'qsucyiEZbwBNraTtpl0123456789', 'comm': '123iz', 'tac': 'br',
    'md5sum': 'bctwz', 'sha1sum': 'bctwz', 'sha256sum': 'bctwz', 'sha512sum': 'bctwz', 'b2sum': 'bctwz', 'base64': 'di',
    'grep': 'EFGPiyvwxcoqsbHhnTZzrRlLaIU0123456789', 'cp': 'abdfiHlLnPpRrsTuvx', 'mv': 'bfinTuv', 'rm': 'fiIrRdv',
    'rmdir': 'pv', 'mkdir': 'pv', 'touch': 'acfhm', 'ln': 'bdFfiLnPrsTv', 'tee': 'aip', 'chmod': 'cfvR',
    'chown': 'cfvRhHLP', 'chgrp': 'cfvRhHLP', 'ls': 'aAbBcCdDfFgGhHiklLmnNopqQrRsStuUvxXZ1', 'install': 'bcCdDpsvT',
    'du': 'abcDhHklLmPsSx0', 'stat': 'Lft', 'readlink': 'efmnqsvz', 'realpath': 'eLmPqsz', 'truncate': 'co',
    'shred': 'fuvxz', 'sed': 'nErsuzi',
}
LONG_NOARG = set('--recursive --force --verbose --interactive --parents --no-clobber --archive --preserve --dereference '
                 '--no-dereference --update --backup --symbolic --relative --append --ignore-case --invert-match '
                 '--word-regexp --line-regexp --count --files-with-matches --files-without-match --line-number '
                 '--with-filename --no-filename --only-matching --quiet --silent --null --extended-regexp '
                 '--fixed-strings --perl-regexp --text --all --almost-all --long --human-readable --summarize '
                 '--reverse --numeric-sort --unique --zero-terminated --follow --dir --one-file-system --no-target-directory '
                 '--color --colour --help --version --in-place --regexp-extended --separate --no-messages --strip'.split())
STOP_AT = {'sed': 'i'}
for _a, _b in (('egrep', 'grep'), ('fgrep', 'grep'), ('ag', 'rg'), ('ack', 'rg'), ('gawk', 'awk'), ('mawk', 'awk')):
    OPTARG[_a] = OPTARG[_b]
    if _b in NOARG:
        NOARG[_a] = NOARG[_b]
JQ2 = {'--arg', '--argjson', '--slurpfile', '--rawfile'}     # jq options with two values
DEVICES = re.compile(r'/dev/|/proc/self/fd/')
GLOB = re.compile(r'[*?\[]')
PREFIX = re.compile(r'\^([A-Za-z_][A-Za-z0-9_]*)')
