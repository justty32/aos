# agent.py: on top of the agent: lists its plugs, puts the Agent class together, run and ask_once.
# run is a running agent: one process serving PROC/.sock (all argv), PROC/agent/.sock (argv after "agent"), PROC/ext/.sock
# (X ext, extdom), when it is a kernel too PROC/kernel/ (kernlib), when it carries llm PROC/llm/ (agentextllm); writing PROC/state (the proc's: running|stopping),
# PROC/agent/status (the agent's: idle|busy|paused|stopping) and its log lines; PROC = AOS_PROC_SELF from kernel exec.
# ask_once is a one-shot `S agent ask`, run in-process. Agent is the body's mixins (CORE: agent_state, agenthook,
# agenttalk, agentround, agenttimeout, agenttools, agentusage, agentctl, agentcalls, agenthist, agentmedia, agentext,
# agentextkern, agentsave, agenthelp) and the plugs' (PLUGGED: each module's PLUG, agent_plug.py); with agentbase
# (shared constants and helpers), agentsrc (a source folder) and agenttimer (the timer proc). Exit codes go back in the
# reply's trailer; 3 = taken, do not send again (ask, ctl pause -t).
import os, signal, threading

import aos_path  # noqa: F401  (the folders of the modules: an entry imported it first)
import aos_lib as L
import agentcalls, agentctl, agenthist, agenthook, agentmedia, agentround, agenttalk, agenttools, agentusage
import agentext, agentextkern, agentfollow, agenthelp, agentsave, agenttimeout, agenthelpwords
import agent_state
import agentcompact, agenteca, agentgoal, agentreset, agenttimer, agentwca, maildoor
import agentextllm, attention_plug
import agent_plug
from agent_plug import mixins
from agentbase import ASK_TIMEOUT, LOG, TAKEN, TIMED_OUT, drop_files, log, place_mail_exec, write_file
import agentsrc
from agenttimer import TimerLink

# ---------- the running agent ----------

CORE = (agent_state.StateMixin, agenthook.HookMixin, agenttalk.TalkMixin, agentround.RoundMixin, agenttimeout.TimeoutMixin,
        agenttools.ToolsMixin, agentusage.UsageMixin, agentctl.CtlMixin, agentcalls.CallsMixin, agenthist.HistMixin,
        agentmedia.MediaMixin, agentext.ExtMixin, agentextkern.KernelExtMixin, agentsave.SaveMixin, agenthelp.HelpMixin,
        agentfollow.FollowMixin)
# at a point (PLUG 'at', agent_plug.call) the plugs go in this order: ctl stop closes eca's screen before it stops the timer
PLUGGED = (agentcompact, agentgoal, maildoor, agenteca, agentreset, agentwca, agenttimer, attention_plug, agentextllm)      # the plug modules, in this order


class Agent(*CORE, *mixins(m.PLUG for m in PLUGGED)):
    PLUGS = tuple(m.PLUG for m in PLUGGED)
    EXT = agent_plug.ext_names(agentext.EXT, PLUGS)      # the names each ext level knows: the body's with the plugs' laid in (agentext)
    TOP = EXT['X']      # what X ext can add and remove; agent is there anyway and cannot be removed
    DOMS = {lv: names for lv, names in EXT.items() if lv != 'X'}      # the subdomains with an ext list of their own, in the order "X ext ls" lists them
    WORDS = agent_plug.words(agenthelpwords.WORDS, PLUGS)     # help rows: the body's with the plugs' laid in (agenthelp)
    ELSEWHERE = agenthelpwords.ELSEWHERE + tuple(w for p in PLUGS for w in p.get('help', {}).get('elsewhere', ()))
    SAVED = agent_plug.saved(agentsave.SaveMixin.SAVED, PLUGS)      # save.json's keys: the body's with the plugs' put in (agentsave)

    def __init__(self, *a, **k):
        agent_plug.check(self, self.PLUGS)      # a PLUG naming a method the Agent lacks: not started (agent-src)
        super().__init__(*a, **k)


def load_source(S):
    """agentsrc.load_source with the subdomains this Agent has (Agent.DOMS): what run, ask_once and agent-src read."""
    return agentsrc.load_source(S, Agent.DOMS)


def run(S, proc):
    """`S/.exec` with no argv and AOS_PROC_SELF=PROC ("exec" in aos-spec/proc/kernel): become a running agent with S's
    defaults (and what it had when it last stopped, PROC/agent/save.json: kernel start / wake, "Carry on from the instance"
    in aos-spec/agent), serving PROC/.sock (all argv), PROC/agent/.sock (argv after "agent", so PROC/agent is a root too)
    and, as a kernel for its subagents (aos-spec/proc/kernel/as-kernel), PROC/kernel/; writing PROC/state (the proc's),
    PROC/agent/status (the agent's) and its own log PROC/log, until ctl stop or SIGTERM. cwd (aos-spec/proc/cwd; "agent has
    no cwd of its own" in aos-spec/agent): a "cwd set" kept from before > the cwd it was started in (kernel exec --cwd,
    else PROC: "exec --cwd" in aos-spec/proc/kernel/exec)."""
    proc = os.path.abspath(proc)
    ad = os.path.join(proc, 'agent')
    os.makedirs(ad, exist_ok=True)
    # "Where the content comes from", "Who opens the file" in aos-spec/proc/log: the kernel that started us (AOS_PROC_SELF) has joined our stdout and stderr to PROC/log already;
    # we only print our log lines on stderr ("<time> agent: ...", and "<time> kernel: ..." for the kernel part)
    LOG['on'] = True
    write_file(os.path.join(proc, 'state'), 'running\n', ad)
    sl = os.path.join(proc, 'status')
    if os.path.islink(sl):       # older runs kept a link PROC/status -> state; the top level holds proc entries only ("Wrap the endpoint's top level" in aos-spec/base/req/top)
        os.unlink(sl)
    if not os.path.lexists(os.path.join(ad, 'state')):      # agent: state = status
        os.symlink('status', os.path.join(ad, 'state'))
    a = Agent(proc, S)
    d = load_source(S)
    a.apply_source(d)
    for w in a.warnings:         # a broken link in the source shows in X/log too, not only in status
        log('warning: ' + w)
    a.cwd = os.getcwd()          # the proc's cwd: kernel exec --cwd, else PROC ("exec --cwd" in aos-spec/proc/kernel/exec); no source default ("The source has no cwd" in aos-spec/agent/source)
    try:
        restored = a.restore()      # Unreadable / HomeUnset: no start, the file is left as it is ("Carrying on after a new install" in aos-spec/proc/updatable)
    except BaseException:
        drop_files(os.path.join(proc, 'state'), os.path.join(ad, 'status'))
        raise
    if not restored:      # "Items and the base": nothing kept = the base is what the source gave
        a.original = agentfollow.base_of(d)
    if restored:
        a.cwd = a.cwd_set or a.cwd
        a.llm_restored()
        log(f'restored from {ad}/save.json ({len(a.history)} history lines)')
    a.media_gc()                 # "No entry, no image" in aos-spec/agent/image: what no message points to any more (before it can take a call)
    a.ext_load()                 # takes on what the lists say (kernel, eca's X/eca/.exec too), registers it (agentext)
    a.image_start_warn()         # "image when X stops and starts again" in aos-spec/agent/image: pictures kept, image not listed
    a.wca_after_start()          # "Which wca extensions it carries" in aos-spec/agent/wca/as-wca: a wca without compact says so (agentwca)
    a.update_state()
    place_mail_exec(proc)
    maildoor.place_door(proc)    # X/agent/mail/door/: what a sender needs and nothing else
    a.timer = TimerLink(a)       # started after started ("timer when agent stops and starts" in aos-spec/agent/timer); a timer call before that waits for it
    sp, asp = os.path.join(proc, '.sock'), os.path.join(ad, '.sock')

    def agent_sock(argv, stdin, out):      # PROC/agent/.sock: the same calls as "agent ..." on PROC/.sock (help too)
        return a.handle(['agent'] + argv, stdin, out)
    def killed(sig, *_):      # before it answers: a stop right after a call is not lost; a kill cuts llm's calls in flight after a while
        if sig == signal.SIGTERM:
            a.kernel_told_stop()
        a.llm_kill()
        a.stop()
    signal.signal(signal.SIGTERM, killed)
    signal.signal(signal.SIGINT, killed)
    try:
        a.srvs = [L.serve(sp, a.handle, 'agent'), L.serve(asp, agent_sock, 'agent')]
        a.door_serve()               # X/agent/mail/door/.sock: one letter a call, nothing else (maildoor)
        a.ext_serve()                # X/ext/.sock (extdom), and X/kernel/... when a kernel
        log(f'up: {proc} (src {S}, cwd {a.cwd})')
        a.kernel_wake()
        # "Taking in letters at start" in aos-spec/agent/mail: it can take calls; the letters the .exec put while it was stopped are taken in (numbered) now ...
        unread = a.mail_unread()     # ... after what was in the box and not seen before it stopped ("new_mail" in aos-spec/agent/mail: told again)
        rows = a.mail_take_spool()
        # "When started fires" in aos-spec/agent/hook: it can take calls now and the procs it started are awake; before it starts any work.
        # init: true = from the source (first start, or nothing readable kept), false = going on from what it kept.
        a.fire('started', {'init': not restored})
        a.mail_event(rows, unread)       # ... and told in one new_mail after started ("new_mail" in aos-spec/agent/mail), with "unread"
        if rows:
            a.save()
        a.up.set()
        if not a.stopping:
            a.timer.start()      # "timer when agent stops and starts" in aos-spec/agent/timer: the timer after started
        t = threading.Thread(target=a.loop, daemon=True)
        t.start()
        a.screen_after_start()   # "When eca is stopped" in aos-spec/agent/eca/as-eca: no screen comes back; a round its screen stopped runs again
        agent_plug.call(a, a.PLUGS, 'up')      # the plugs at up: a round that waits for a usage limit's reset (agentreset)
        while t.is_alive():
            t.join(0.2)
    finally:      # a bug above, or in one of these: the rest is done all the same, so that nothing it runs is left alive
        L.each_step(
            log, a.stop,
            a.timer.stop,            # "timer when agent stops and starts" in aos-spec/agent/timer: the timer first (stop() did it already), then the procs it started
            lambda: a.timer.join(5),
            a.llm_down,              # "Stop and start" in aos-spec/llm/kernel/as-llm: then llm (in flight finish), then the agent's own wrap-up
            # the calls in flight end (listen: "agent stopped"; a chat sees the end of its stdin) and get their trailers out;
            # the subagents go to sleep with it (they wake when it starts again)
            lambda: L.stop_serving_all(a.srvs, 2),      # also takes our own .sock entries away ("Cleanup" in aos-spec/base/req)
            a.kernel_down,
            lambda: a.wait_hooks(2),
            lambda: a.screen_stop_wait(5),      # "When eca is stopped" in aos-spec/agent/eca/as-eca: its screen closes with it (started by stop())
            a.save,
            lambda: drop_files(os.path.join(proc, 'state'), os.path.join(ad, 'status')))   # "agent status" in aos-spec/agent: ended, X state is not answered
    log('stopped')
    return 0


def ask_once(S, text, queue=False, timeout=ASK_TIMEOUT, frm=None, images=()):
    """"One-shot agent ask" in aos-spec/agent/source: start one in-process, give it the sentence, print the answer, end it.
    -t (ours): on timeout it is ended either way; a failed or blocked llm call answers at once, -k or not."""
    a = Agent(None, S)
    a.oneshot = True
    a.apply_source(load_source(S))
    media = []
    if images:      # "Copied images live in the instance" in aos-spec/agent/image: the pictures stay only until this ask is over (a folder of its own, taken away at the end)
        rc, media = a.media_take(list(images))
        if rc:
            a.media_cleanup()
            return rc, media
    t = threading.Thread(target=a.loop, daemon=True)
    t.start()
    rc, ans = a.ask(text, queue, timeout, frm=frm, media=media)
    if rc == TAKEN:     # never 3 here: the one-shot is ended now, nothing answers later
        rc, ans = TIMED_OUT, (f'ask timed out after {timeout:g}s. The message was already taken in, but this was a one-shot '
                              f'agent (S agent ask), so it was ended now and will not answer; there is nothing to listen to '
                              'later.')
    a.stop()
    t.join(5)
    a.wait_hooks(5)
    a.media_cleanup()
    return rc, ans
