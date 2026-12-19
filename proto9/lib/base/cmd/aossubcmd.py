# aossubcmd.py: the aos command's subcommands, one line each (the word, its usage and sentence): the list `aos help` prints and the usage said on a wrong call.
# "help" in aos-spec/base/call (a word, a TAB, one sentence); "Its own output and exit code" in aos-spec/base/cmd.

HELP = (     # "help" in aos-spec/base/call: a word, a TAB, one sentence; also the usage ("Its own output and exit code" in aos-spec/base/cmd)
    ('stat', 'aos stat [OPTIONS] [X]: stat (the metatable of X, a folder; else stat)'),
    ('ls', 'aos ls [OPTIONS] [X]: read (the metatable of X, a folder; else ls)'),
    ('read', 'aos read X: read (a file: its content; a folder: as ls)'),
    ('cat', 'aos cat X...: as read, several paths'),
    ('write', 'aos write X: write (stdin becomes the content)'),
    ('create', 'aos create [-d] P: create (the metatable of the folder of P; else touch, -d mkdir)'),
    ('touch', 'aos touch P: as create'),
    ('mkdir', 'aos mkdir P: as create -d'),
    ('remove', 'aos remove [OPTIONS] P: remove (the metatable of the folder of P; else rm)'),
    ('rm', 'aos rm [OPTIONS] P: as remove'),
    ('wstat', 'aos wstat P name=NEW | aos wstat P mode=OCTAL: wstat (the metatable of the folder of P)'),
    ('mv', 'aos mv A B: a rename in one folder is wstat; else mv'),
    ('exec', 'aos exec X [WORDS...]: run X (a program, a folder with an exec metatable, or the attached X/<word>/.exec)'),
    ('req', 'aos req X [WORDS...]: send one request to X (stdin goes to X)'),
    ('call', 'aos call X [WORDS...]: look at X once; aos exec or aos req when only that side answers, an error (exit 2) when both do'),
    ('cost', 'aos cost X [WORDS...]: what X declares a call costs, from its .cost (none: its .decl); calls nothing'),
    ('decl', 'aos decl [--check | --claims] X [WORDS...]: what X declares it takes, from its .decl (or X itself, a .json file), calling nothing; '
             '--check: asks the help of X entry by entry and lists what does not match (the request side needs X running); '
             '--claims: the interfaces it includes, one a line'),
    ('which', 'aos which [-a] SUBCOMMAND [ARGS...] | aos which call X [WORDS...] | aos which --any DIR: say which metatable would run or which side aos call would choose, run nothing'),
    ('help', 'aos help | aos -h | aos --help: this list; aos help SUBCOMMAND: its line; '
             'aos help X [WORDS...]: what X takes (both sides; the request side from its .decl when X takes no requests now)'),
)
