# tgproc.py: tg as an aos proc (aos-spec/proc): kernel exec runs tg with no argv and AOS_PROC_SELF=X; X answers ctl stop, state, log, help and "tg line [names]"; the serve loop runs on X/tg.
import os
import shutil
import sys
import threading

import tgbot as T
import tgctx as TX
import tgline as TL
import tgserve as TS
import tgstate as S

EVERY = 5.0             # seconds between two looks at the mailbox, as `tg serve` without --every
FILES = ('line.json', 'held.json', 'seen.json', 'offset', 'sent.jsonl', 'announced.json', 'log')
ROWS = [('line', 'the line now: butler, or short<TAB>root<TAB>since ...<TAB>by ... (as tg line)'),
        ('line names', 'the agents that can be put through, one short<TAB>root a line (as tg line names)'),
        ('help [WORD...]', 'what this level takes')]


def lib():
    """aos's lib/ (the folder holding base/aospath.py) above this file, or a lib/ beside a folder on the way up (the
    repo: proto9/tool/tg -> proto9/lib); its base/ goes on sys.path and aospath is imported. None when not found."""
    d = os.path.dirname(os.path.realpath(__file__))
    while d != '/':
        for c in (d, os.path.join(d, 'lib')):
            if os.path.isfile(os.path.join(c, 'base', 'aospath.py')):
                sys.path.insert(0, os.path.join(c, 'base'))
                import aospath  # noqa: F401
                return c
        d = os.path.dirname(d)
    return None


if not lib():
    raise ImportError('tgproc: no aos lib/ (base/aospath.py) above %s' % T.HERE)
import aoslib as L      # noqa: E402
import proclib as P     # noqa: E402


def source_help():
    """`S help` of a source folder whose .exec leads to tg ("help" in aos-spec/base/call): one row, nothing done."""
    sys.stdout.write(L.help_text([L.source_row('tg')]))
    return 0


def adopt(old, st):
    """First start of the proc (none of FILES in its folder yet) while the out-of-tree serve's folder <user>/tg has
    them: each is copied over once (the old folder stays) -> the names copied."""
    if any(os.path.exists(os.path.join(st.dir, f)) for f in FILES) or not os.path.isfile(os.path.join(old, 'seen.json')):
        return []
    took = []
    for f in FILES:
        p = os.path.join(old, f)
        if os.path.isfile(p):
            shutil.copyfile(p, st.path(f))
            os.chmod(st.path(f), 0o600)
            took.append(f)
    return took


class TgProc(P.Proc):
    """X: proclib's proc (X/.sock, X/state, the signals) carrying the tg domain; the bridge itself is the serve loop."""
    DOMAIN = 'tg'

    def __init__(self, root, ctx):
        super().__init__(root)
        self.ctx = ctx

    def dom(self, argv, stdin, out):
        if not argv:
            raise L.unknown_word('', ROWS, 'tg')
        rc = L.help_at(argv, ROWS, out, 'tg', lambda a: self.dom(a, stdin, out))
        if rc is not None:
            return rc
        if argv == ['line']:
            out.write(TL.describe(TL.read_line(self.ctx.st)) + '\n')
            return 0
        if argv == ['line', 'names']:
            out.write(TL.names_text(self.ctx.user))
            return 0
        if argv[0] == 'line':
            raise L.UsageError('tg line %s: only "tg line" and "tg line names" here (nothing done)' % ' '.join(argv[1:]))
        raise L.unknown_word(argv[0], ROWS, 'tg')

    def serve(self):
        try:
            TS.loop(self.ctx, True, True, EVERY, False)
        except Exception as e:          # guard catches each step's errors; this is a bug of the loop itself
            self.log('error: the serve loop ended: %s' % type(e).__name__)
        self.stop()

    def up(self):
        self.set_state('running')
        threading.Thread(target=self.serve, daemon=True).start()
        self.declare({('tg',): ROWS})
        self.log('up: %s (state %s, user %s)' % (self.root, self.ctx.st.dir, self.ctx.user))

    def stopping_now(self):
        self.ctx.stop.set()

    def wait_done(self):
        """The update or round in hand finishes (a long poll is not waited for: its updates come again)."""
        if self.ctx.busy.acquire(timeout=4 if self.killed else 20):
            self.ctx.busy.release()
        else:
            self.log('warning: a step did not finish in time; stopping all the same')


def main(root):
    """Run as the proc X=root -> exit code. Everything that keeps it from serving is said before X/.sock opens."""
    os.environ.pop('AOS_PROC_SELF', None)
    os.environ.pop('AOS_KERNEL', None)
    try:
        env = T.read_env(os.path.expanduser(T.ENV_DEFAULT))
        ctx = TX.Ctx(env, os.path.join(root, 'tg'), T.bot_from(env))
        if env.get('AOS_TG_HELD', 'notice') not in ('notice', 'quiet'):
            T.die('AOS_TG_HELD: notice or quiet', 2)
        S.ECHO = lambda line: L.logline('tg', line)
        old = os.path.join(ctx.user or '/nonexistent', 'tg')
        other = TS.alive(S.State(old).read('serve.pid'))
        if other:
            T.die('the out-of-tree tg serve (pid %d) still runs on %s; stop it first (tg-up stop)' % (other, old))
        took = adopt(old, ctx.st)
        if took:
            ctx.st.log('state: taken over from %s once: %s' % (old, ' '.join(took)))
        if ctx.user and S.user_of(ctx.st.dir) != ctx.user:
            ctx.st.log('warning: AOS_TG_FROM is %s, but this proc hangs under %s' % (ctx.user, S.user_of(ctx.st.dir)))
        TS.start(ctx, every=EVERY)
    except (T.Fail, OSError) as e:
        print('error: tg: %s' % e)
        return getattr(e, 'code', 1)
    return TgProc(root, ctx).run()
