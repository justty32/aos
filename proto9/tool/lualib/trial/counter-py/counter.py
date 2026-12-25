# The live counter in Python: new(dir) gives call(argv, stdin, out) for the words after "counter".
import os, threading

from aos_file import write_file

LINES = {'get': 'get\tprint the count\n', 'inc': 'inc\tadd one\n'}


def new(dir):
    f = os.path.join(dir, 'count')
    try:
        with open(f) as fh:
            n = [int(fh.read())]
    except FileNotFoundError:
        n = [0]
    lock = threading.Lock()      # Proc answers each call in its own thread

    def refuse(out, rc, text):
        out.write('error: %s\n' % text)
        return rc

    def call(argv, stdin, out):
        if argv == ['help']:
            out.write(LINES['get'] + LINES['inc'])
        elif len(argv) == 2 and argv[0] == 'help' and argv[1] in LINES:
            out.write(LINES[argv[1]])
        elif not argv or argv[0] not in LINES:
            return refuse(out, 2, 'unknown word (nothing done); it takes: get inc help')
        elif argv[1:] == ['help']:
            out.write(LINES[argv[0]])
        elif argv[1:]:
            return refuse(out, 2, argv[0] + ' takes no arguments (nothing done)')
        elif argv[0] == 'get':
            out.write('%d\n' % n[0])
        else:
            with lock:
                try:
                    write_file(f, '%d\n' % (n[0] + 1))
                except OSError:
                    return refuse(out, 1, 'cannot write count (nothing changed)')
                n[0] += 1
        return 0

    return call
