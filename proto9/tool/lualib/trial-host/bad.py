# bad.py: the misbehaving object for check; new(dir [, "newraise" | "newhang"]), one word per way of going wrong.
import os, re, sys, threading, time

WORDS = ('ok', 'raise', 'exit', 'badreturn', 'osexit', 'hang', 'spin', 'regex', 'eat')


def new(dir, mode=''):
    if mode == 'newraise':
        raise RuntimeError('new() raises on purpose')
    if mode == 'newhang':
        threading.Event().wait()
    lock = threading.Lock()

    def call(argv, stdin, out):
        word = argv[0] if argv else ''
        if word == 'ok':
            out.write('ok\n')
        elif word == 'raise':
            raise RuntimeError('on purpose')
        elif word == 'exit':
            sys.exit(3)
        elif word == 'badreturn':
            return 'nonsense'
        elif word == 'osexit':
            os._exit(7)
        elif word == 'hang':
            with lock:
                threading.Event().wait()
        elif word == 'spin':
            end = time.monotonic() + float(argv[1])
            while time.monotonic() < end:
                pass
        elif word == 'regex':
            re.match(r'(a+)+$', 'a' * 26 + 'b')       # one C call that holds the GIL
        elif word == 'eat':
            hoard = []
            while True:
                hoard.append(bytearray(10 << 20))
        elif word == 'help':
            out.write(''.join(f'{w}\ta way to go wrong\n' for w in WORDS))
        else:
            out.write('error: unknown word\n')
            return 2
        return 0

    return call
