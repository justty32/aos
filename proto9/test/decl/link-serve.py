# link-serve.py: a tiny request taker for link-fixtures.sh: serves <folder>/.sock with the shipped serving library and answers help only. usage: python3 link-serve.py <home> <folder>
import sys, time
sys.path.insert(0, sys.argv[1] + '/lib/base')
import aospath      # noqa: F401  (puts the module folders on sys.path)
import aoslib as L

HELP = {(): 'box\tthe box level\nls\tlist the things\nrm <name>\ttake one off\nhelp [word...]\tthe words\n',
        ('box',): 'ls\tlist the things\n',
        ('rm',): 'rm <name>\ttake one off\n'}


def handle(argv, stdin, out):
    if argv[:1] != ['help'] or tuple(argv[1:]) not in HELP:
        out.write('error: only help is answered here\n')
        return 2
    out.write(HELP[tuple(argv[1:])])
    return 0


L.serve(sys.argv[2] + '/.sock', handle, 's4-serve')
while True:
    time.sleep(3600)
