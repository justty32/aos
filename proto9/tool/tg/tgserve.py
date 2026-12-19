# tgserve.py: the serve loop: one process takes the inbox round and the long poll in turn, never ends by an error of its own, ends when ctx.stop is set.
import os
import time
import traceback

import tgbot as T
import tginbox as TI
import tgpoll as TP


def alive(pid_text):
    """The pid in serve.pid when that process is still a tg (tg, aos-tg, or a source folder's .exec leading to tg), else None."""
    try:
        pid = int((pid_text or '').strip())
        with open('/proc/%d/cmdline' % pid, 'rb') as f:
            cmd = [c.decode('utf-8', 'replace') for c in f.read().split(b'\0') if c]
    except (ValueError, OSError):
        return None
    names = {os.path.basename(c) for c in cmd} | {os.path.basename(os.path.realpath(c)) for c in cmd if c.startswith('/')}
    return pid if pid != os.getpid() and names & {'tg', 'aos-tg'} else None


def guard(ctx, part, once, fn, *args):
    """fn(*args); on any error: log its kind and where, tell the chat once per kind (not a Telegram error: that one
    cannot be told), and go on -> fn's result, or None. serve never ends by an error of its own."""
    try:
        return fn(*args)
    except T.TgError as e:
        ctx.st.log('%s: %s' % (part, e))
        if once:
            T.die(str(e))
    except Exception as e:
        tb = traceback.extract_tb(e.__traceback__)[-1]
        kind = '%s: %s at %s:%d' % (part, type(e).__name__, os.path.basename(tb.filename), tb.lineno)
        ctx.st.log('%s (going on)' % kind)
        if once:
            T.die(kind)
        if kind not in ctx.told:
            ctx.told.add(kind)
            ctx.tell(T.w('broken', what=kind))
    return None


def start(ctx, do_poll=True, do_inbox=True, every=5.0):
    """What must hold before a loop runs (raises T.Fail): a chat, a user, no other tg on this state folder; then
    serve.pid is this process and the log says it started."""
    if not ctx.chat:
        T.die('AOS_TG_CHAT not set (run: tg setup)', 2)
    if not ctx.user:
        T.die('AOS_TG_FROM not set in the env file', 2)
    other = alive(ctx.st.read('serve.pid'))
    if other:
        T.die('another tg (pid %d) runs on %s; two would take the same updates' % (other, ctx.st.dir), 2)
    ctx.st.write('serve.pid', '%d\n' % os.getpid())
    ctx.st.log('start (pid %d): poll=%s inbox=%s every=%gs' % (os.getpid(), do_poll, do_inbox, every))


def loop(ctx, do_poll, do_inbox, every, once):
    """serve (both), poll or inbox until ctx.stop is set; the long poll lasts at most until the next inbox round."""
    back, nxt, handled, sent = 1, 0.0, 0, 0
    while not ctx.stop.is_set():
        if do_inbox and time.time() >= nxt:
            nxt = time.time() + every
            with ctx.busy:
                sent += guard(ctx, 'inbox', once, TI.inbox_round, ctx) or 0
        if do_poll:
            wait = 0 if once else (TP.POLL_S if not do_inbox else max(1, min(TP.POLL_S, int(nxt - time.time() + 0.999))))
            n = guard(ctx, 'poll', once, TP.poll_once, ctx, wait)
            if n is None:
                ctx.stop.wait(back)
                back = min(back * 2, 60)
            else:
                handled, back = handled + n, 1
        elif not once:
            ctx.stop.wait(max(0.0, nxt - time.time()))
        if once:
            T.out(', '.join((['handled %d update(s)' % handled] if do_poll else []) +
                            (['handled %d letter(s)' % sent] if do_inbox else [])))
            return 0
    return 0


def run(ctx, do_poll, do_inbox, every, once):
    """`tg serve|inbox|poll`: start, then the loop."""
    start(ctx, do_poll, do_inbox, every)
    return loop(ctx, do_poll, do_inbox, every, once)
