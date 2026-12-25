# ecaclaudellm.py: the claude extension on eca-llm's side (a round off screen) and the marks its hook keeps in X/eca/claude/.
# A start off screen: the settings file X/eca/claude/settings-llm.json (ecaclaude.merge), --allow-account-switch on a
# resume, --system-prompt-snapshot off at every start while system differs from what the conversation recorded or that
# is not known ("system is appended" in claude/impl.md),
# CLAUDE_CODE_DISABLE_CRON=1 (keep.md "Timing still uses aos timer"). A conversation that cannot be continued (session.md):
# a new one, a log line, a recap of the last history entries, eca_session with "lost" (told by the hook, LOST); one never
# saved keeps its id, no recap. The compact item (compact.md; carried unless taken off, decided by the agent and told to
# eca-llm with --cli-compact): the CLI's own /compact on the same conversation, the summary from its PostCompact hook
# (COMPACTED, kept only while WAIT is there; both cleared at every start off screen, so a mark left by a call that was
# killed never holds a later summary).
import hashlib

import ecalib as E
import ecaclaude as C
import ecaclaudemerge as MS

SETTINGS = 'settings-llm.json'
SAID = 'said.json'         # {"session"}: that conversation had a turn, so the CLI saved it (session.md details)
LOST = 'lost.json'         # {"session", "lost"}: the next SessionStart of "session" is told with "lost"
RECAP = 'recap.json'       # {"lost", "why"}: a recap is owed at the next round off screen (lost when the screen opened)
SYSTEM = 'system.json'     # {"session", "sha"}: the system the CLI recorded on that conversation (no "sha": compacted)
UNKNOWN = 'unknown'        # the "sha" of a conversation whose recorded system is not known (never equals a real one)
WAIT = 'compact-wait'      # X agent compact with the compact item is running: PostCompact keeps its summary
COMPACTED = 'compacted.json'      # {"trigger", "summary"}: what PostCompact said while WAIT was there
NOT_FOUND = 'No conversation found'
RECAP_N, RECAP_CHARS = 6, 500     # session.md: how many entries and how long each is the implementation's
GONE = ('the CLI has no saved conversation under that id (its transcript expired or was deleted, or the config folder '
        'changed)')
SCREEN_COMPACT = ('compact: the eca screen is open and Claude Code compacts this eca\'s conversation itself (the compact '
                  'item): ask for it in the screen (/compact), or close the screen (X eca close) and call again')


def log(root, msg):
    import aos_log
    aos_log.append_log(root, f'{C.now()} eca-llm: {msg}\n')


def mark(root, name):
    return C.read_json(C.path(root, name)) or {}


def sha(text):
    return hashlib.sha256((text or '').encode('utf-8')).hexdigest()[:16]


def snapshot(root, sid, system, new):
    """claude/impl.md "system is appended": the CLI reuses the system it recorded on the conversation's first request (until it is
    compacted; a start with --system-prompt-snapshot off records nothing); when this start's differs, it is told to render
    it again (that flag), at every start while it differs. new: a new conversation (or one compacted, ecaclaudehook
    leaves the record without "sha"): this start's system is recorded. An existing one with no record of it (begun before
    the record was kept, or switched to in the screen): not known, recorded as UNKNOWN, so the flag goes at every start."""
    rec = mark(root, SYSTEM)
    if new or (rec.get('session') == sid and not rec.get('sha')):
        C.write_json(C.path(root, SYSTEM), {'session': sid, 'sha': sha(system)})
        return []
    if rec.get('session') != sid:
        rec = {'session': sid, 'sha': UNKNOWN}
        C.write_json(C.path(root, SYSTEM), rec)
    return [] if rec['sha'] == sha(system) else ['--system-prompt-snapshot', 'off']


def start(root, flags, sid, keep, system, compact=False, guard=None, theirs=None):
    """A round off screen (main "Starting the CLI") -> (more argv, more env). Raises C.Blocked (hooks.json unreadable).
    compact: this start runs /compact (WAIT set; any other start clears a WAIT left behind). guard: eca's own hooks for
    this start (ecaguardstart.offscreen), put in the settings file first, with the notice of memory kills (ecakmemkill).
    theirs: the --merge-settings file as read (ecaclaudemerge.read), merged under ours."""
    more = []
    if C.own_settings(flags):      # main "The user's own settings are left alone": theirs, not ours
        C.warn(root, 'eca-llm', "the llm line has its own --settings: claude's settings (memory, hooks, skills, inbox) "
                                'were not handed over')
    else:
        import ecakmemkill
        ours = dict(guard or {}, **({} if compact else ecakmemkill.hooks(root)))      # /compact: nobody reads it there
        doc = C.merge(root, {'hooks': ours} if ours else {}, False, True, 'eca-llm')
        if theirs:
            doc = MS.lay(root, 'eca-llm', doc, theirs)
        p = C.path(root, SETTINGS)
        C.write_json(p, doc)
        more += ['--settings', p]
    if sid:
        more += ['--allow-account-switch']      # session.md details: only the signed-in account changed
    more += snapshot(root, sid or keep, system, not sid)
    C.drop(C.path(root, COMPACTED))
    if compact:
        with open(C.path(root, WAIT), 'w'):
            pass
    else:
        C.drop(C.path(root, WAIT))
    return more, {'CLAUDE_CODE_DISABLE_CRON': '1'}


def recap(req, why):
    """session.md: say the previous conversation could not be continued, then the last history entries before this round."""
    h = [x for x in req.get('history') or [] if isinstance(x, dict)]
    while h and h[-1].get('role') == 'user':      # the round's own sentences: they follow the recap as the prompt
        h.pop()
    lines = [f'(The previous conversation could not be continued: {why}. This is a new one. The last {min(RECAP_N, len(h))} '
             "entries of this agent's history follow, then this round.)"]
    for x in h[-RECAP_N:]:
        t = str(x.get('text') or '')
        lines.append(f'[{x.get("role", "?")}] ' + (t[:RECAP_CHARS] + ' ...' if len(t) > RECAP_CHARS else t))
    return '\n'.join(lines) + '\n\n'


def owed(root, req, text):
    """A recap owed since the screen found its conversation lost (session.md: added at the next round off screen)."""
    d = mark(root, RECAP)
    return recap(req, d.get('why') or GONE) + text if d else text


def lost(root, sid, req, text, plain, system):
    """The CLI said it has no conversation `sid` -> (the id to start, the prompt). Never saved (no turn seen on it): the same
    id as a new conversation, no recap (session.md details), the prompt `text` as it was. Else a new one, one recap before
    the round's own words `plain` (session.md "A new conversation when it cannot be continued")."""
    if mark(root, SAID).get('session') != sid:
        snapshot(root, sid, system, True)      # started again as a new conversation: given this system
        return sid, text
    new = E.new_id()
    log(root, f'the conversation {sid} could not be continued ({GONE}); a new one, {new}, replaced it')
    C.write_json(C.path(root, LOST), {'session': new, 'lost': sid})
    C.drop(C.path(root, SAID))
    snapshot(root, new, system, True)
    C.drop(C.path(root, RECAP))
    return new, recap(req, GONE) + plain


def new_argv(cmd, sid):
    """A resume's argv made into a new conversation under sid: --session-id, without the flags only a resume gets here."""
    out, i = [], 0
    while i < len(cmd):
        a = cmd[i]
        if a == '--resume' or (a == '--system-prompt-snapshot' and cmd[i + 1:i + 2] == ['off']):
            out += ['--session-id', sid] if a == '--resume' else []
            i += 2
        elif a == '--allow-account-switch':
            i += 1
        else:
            out.append(a)
            i += 1
    return out


def answered(root, sid):
    """A turn went well on sid: it is saved, and no recap is owed any more."""
    C.write_json(C.path(root, SAID), {'session': sid})
    C.drop(C.path(root, RECAP))


def screen_session(root, sid, system, env=None):
    """The screen opens on sid -> (the id to open it on, more argv). One the CLI had saved and has no more: a new one, the
    log line, eca_session with "lost" (by the hook), the recap owed at the next round off screen (session.md "A new
    conversation when it cannot be continued"); one never saved keeps its id; a system changed since the conversation
    recorded it: --system-prompt-snapshot off ("system is appended" in claude/impl.md)."""
    if sid and not E.claude_saved(sid, env):
        if mark(root, SAID).get('session') != sid:
            snapshot(root, sid, system, True)      # the screen starts it as a new conversation (ecaargv.screen_argv)
            return sid, []
        new = E.new_id()
        C.warn(root, 'eca open', f'the conversation {sid} could not be continued ({GONE}); a new one, {new}, replaced it')
        C.write_json(C.path(root, LOST), {'session': new, 'lost': sid})
        C.write_json(C.path(root, RECAP), {'lost': sid, 'why': GONE})
        C.drop(C.path(root, SAID))
        E.write_session(root, 'claude', new)
        snapshot(root, new, system, True)
        return new, []
    return sid, (snapshot(root, sid, system, False) if sid else [])


def compact_prompt(req):
    """compact.md details: /compact with the caller's instructions as they are: what follows the English ask in the
    summary request itself, the last history entry agentcompact puts (not the joined prompt: a user entry appended by
    hand before it would come first there)."""
    from agentbase import COMPACT_ASK
    h = req.get('history') or []
    text = str(h[-1].get('text') or '') if h and isinstance(h[-1], dict) else ''
    note = text[len(COMPACT_ASK):] if text.startswith(COMPACT_ASK) else ''
    return ('/compact ' + note.strip()).strip()


def compact_clear(root):
    """The call that ran /compact is over, however it ended: no mark left to keep a later PostCompact's summary."""
    C.drop(C.path(root, WAIT))
    C.drop(C.path(root, COMPACTED))


def compact_end(root):
    """-> the summary text for the agent's history, or None when the CLI did not compact (no PostCompact seen)."""
    d = C.read_json(C.path(root, COMPACTED))
    C.drop(C.path(root, WAIT))
    C.drop(C.path(root, COMPACTED))
    if not isinstance(d, dict):
        return None
    s = d.get('summary')
    return s.strip() if isinstance(s, str) and s.strip() else 'Everything before this was compacted by the CLI.'
