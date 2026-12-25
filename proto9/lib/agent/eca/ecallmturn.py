# ecallmturn.py: eca-llm's turn without the screen: one CLI run on the agent's conversation and its reply (agy: ecaagy.py; claude: ecallmclaude.py).
# The conversation: the session id kept in X/eca/session.json (X = $AOS_AGENT_SELF; --fresh: a new conversation every
# round, the newest one's id still kept there); no root: a conversation of its own that is not kept, no tools. On Claude
# Code with --claude-carried and a root (aos-spec/agent/eca/claude, ecaclaude.py, ecaclaudellm.py): each run gets its
# settings file, a recap owed is put before the round. On Claude Code with a root, the eca guard's hook goes into this
# start's settings when X/eca/guard/mode says log or block (ecaguardstart.offscreen, which also keeps a CLI without
# hooks from starting in mode block; with no root the agent decides, ecaguardstart.selfless). The line's --env and
# --merge-settings (ecaclaudemerge.py) go with each start. Every result is (0, the reply) or (rc, why in English).
import json
import os
import tempfile
import time

import aos_file
import ecaargv as EA
import ecaclaude as C
import ecaclaudellm as CL
import ecaclaudemerge as MS
import ecalib as E
import ecallmclaude as LC
import ecallmrun as R
import ecallmslot as SL
import ecamedia as M
import ecaguardstart as G
from ecallmusage import keep_usage, num


def _fork_prompt(root, sid, req, text):
    if root and not sid and 'round' in req and os.path.isfile(os.path.join(root, E.FORK_RECAP)):
        return E.fork_recap(root) + '\n\n' + text, True
    return text, False


def agy(exe, flags, root, opts, req, text):
    """agy, through its ACP server (ecaagy.py): the tools and the system text go with the session."""
    import ecaagy
    why = G.offscreen(root, flags, cli='agy')[1] if root else None      # no hooks: mode block, agy is not started
    if why:
        return 1, why
    sid = E.read_session(root, 'agy') if root and not opts['fresh'] else ''
    text, recapped = _fork_prompt(root, sid, req, text)
    t0 = time.time()
    env = dict(E.cli_env(), **E.start_env(root, 'eca-llm', opts['env']))
    rc, msg, keep, u, usage_rows = ecaagy.turn(exe, flags, root, sid, req.get('system') or '', text, env,
                                               join=bool(root) and 'round' in req and not text.lstrip().startswith('/'))
    if root and keep and keep != sid and (not recapped or rc == 0):
        E.write_session(root, 'agy', keep)
    kind = 'round' if 'round' in req else 'compact'
    for came, u_i in usage_rows:      # one usage.jsonl line per answer (ledger.md)
        keep_usage(root, {'usage': u_i}, round((came or time.time()) - t0, 3), kind)
    if rc:
        return 1, msg
    if recapped:
        E.fork_recap_done(root)
    reply = {'text': msg}
    if isinstance(u, dict) and isinstance(u.get('inputTokens'), int):
        reply['usage'] = {'in': num(u['inputTokens']), 'out': num(u.get('outputTokens')),
                          'cache_read': num(u.get('cachedReadTokens'))}
    return 0, reply


def turn(cli, flags, root, opts, req, text, cl, comp):
    """claude, codex or pi: one run. cl: it carries claude; comp: compact's call is the CLI's /compact."""
    sid = E.read_session(root, cli) if root and not opts['fresh'] else ''     # --fresh: a new conversation each round
    if comp and not sid:       # compact.md "When there is no conversation to compact"
        return 1, 'nothing to compact: the CLI has no conversation for this agent yet'
    plain, text = text, CL.compact_prompt(req) if comp else CL.owed(root, req, text) if cl else text
    text, recapped = _fork_prompt(root, sid, req, text) if not comp else (text, False)
    # the eca guard (aos-spec/agent/eca/guard): its hook in this start's settings when the mode says log or block;
    # it cannot be attached (no hooks; the flags' own --settings; --env): mode block, the CLI is not started (before a
    # session id is kept or a slot is taken); mode log, a warning line (ecaguardstart.py)
    mode = G.mode(root) if root else 'off'      # one reading for this start
    guard, why = G.offscreen(root, flags, cli=cli, envs=sorted(opts['env']), m=mode) if root else ({}, None)
    if why:
        return 1, why
    theirs = None      # --merge-settings F (claude only, as own_opts saw), read at each start (ecaclaudemerge)
    if opts['merge'] and cli == 'claude':
        try:
            theirs = MS.read(opts['merge'], mode == 'block', root, 'eca-llm')
        except C.Blocked as e:
            return 1, str(e)
    # "Joining a running turn" in aos-spec/agent/eca: a round of claude with a root runs with stdin open; not compact's
    # /compact, nor a prompt that is a slash command (as before: one `--output-format json` run)
    stream = cli == 'claude' and bool(root) and 'round' in req and not comp and not text.lstrip().startswith('/')
    if root and not stream:      # a call that cannot go into a CLI that stays ends it first (background.md)
        R.end_staying(root, f'the llm is {cli} now' if cli != 'claude' else 'compact\'s call' if comp or 'round' not in req
                      else 'the prompt starts with "/"')
    tmpd = tempfile.mkdtemp(prefix='eca-llm-')
    last = os.path.join(tmpd, 'last.txt')
    try:
        cmd, on_stdin, keep = EA.turn_argv(cli, flags, root, sid, req.get('system') or '', last, M.dirs_of(req), stream)
        if keep and root and not recapped:
            E.write_session(root, cli, keep)      # before the turn: a first turn that fails leaves no orphan
        if not on_stdin:
            cmd = cmd + ['--', text]
        env = E.cli_env()        # not the names of a Claude Code session we may run under (ecalib.FOREIGN_ENV)
        add = E.start_env(root, 'eca-llm', opts['env'])      # the line's --env; what aos adds itself goes on top
        env.update(add)
        if cl:     # its settings file, the account switch, the system snapshot, no CLI scheduling (ecaclaudellm.start)
            try:
                more, mine = CL.start(root, flags, sid, keep, req.get('system') or '', comp, guard, theirs)
            except C.Blocked as e:      # hook.md: hooks.json unreadable, the CLI is not started (a failed llm call)
                return 1, str(e)
            cmd[1:1] = more
            add.update(mine)
            env.update(mine)
        elif guard:      # not carrying claude: a settings file with the guard's hook alone, for this start only
            # in X/eca, not tmpd: a CLI that stays keeps its settings file after this call
            gs = os.path.join(E.eca_dir(root), 'settings-guard.json')
            aos_file.write_json(gs, MS.lay(root, 'eca-llm', {'hooks': guard}, theirs) if theirs else {'hooks': guard})
            cmd[1:1] = ['--settings', gs]
        elif theirs is not None:      # no settings of ours at this start: their file itself
            cmd[1:1] = ['--settings', opts['merge']]
        if cli == 'claude':
            dirs = M.dirs_of(req)
            stay = {'added': add, 'dirs': dirs, 'anew': 'a round with images' if dirs else
                    'a new conversation every round' if root and opts['fresh'] else None}
            result = LC.turn(cmd, env, root, req, sid, keep, text, plain, cl, comp, stream, stay if stream else None)
        else:
            try:
                rc, out, err = R.run(cmd, text.encode() if on_stdin else b'', env, cli)
            except OSError as e:
                return 1, f'cannot run {cli}: {e}'
            why = SL.refused(rc, err)      # no slot at the eca kernel: the CLI never started
            if why:
                return 1, why
            if cli == 'codex':
                result = codex_reply(root, sid, rc, out, err, last, save_failed=not recapped)
            elif rc != 0:
                return 1, f'pi exited {rc}: {R.ended(rc, "" if err.strip() else R.tail(out), err)}'
            else:
                result = 0, {'text': out.strip()}
        if recapped and result[0] == 0:
            # Keep a failed recap's next attempt fresh by recording its session only after success.
            if keep:
                E.write_session(root, cli, keep)
            E.fork_recap_done(root)
        return result
    finally:
        if comp:      # however the call ended (an OSError, a CLI that failed): no compact-wait mark is left behind
            CL.compact_clear(root)
        for f in os.listdir(tmpd):
            os.unlink(os.path.join(tmpd, f))
        os.rmdir(tmpd)


def codex_reply(root, sid, rc, out, err, last, save_failed=True):
    """codex names its own thread (its thread.started event, kept when new); its answer is the file -o wrote."""
    thread = ''
    for line in out.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if isinstance(ev, dict) and ev.get('type') == 'thread.started':
            thread = ev.get('thread_id') or thread
    failed = rc != 0 or not os.path.exists(last)
    if root and not sid and thread and (save_failed or not failed):
        E.write_session(root, 'codex', thread)
    if failed:
        return 1, f'codex exited {rc}: {R.ended(rc, "" if err.strip() else R.tail(out), err)}'
    with open(last, encoding='utf-8', errors='replace') as fh:
        return 0, {'text': fh.read().strip()}
