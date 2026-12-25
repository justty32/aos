# ecallmscreen.py: eca-llm's path while the screen is open and eca-a2a is carried: this round's sentences go into the screen's CLI.
# "Blocked while the screen is open" in aos-spec/agent/eca: the words go into the screen's CLI by the extension eca-a2a
# (ecaa2a.py, ecaa2arun.py; on by default where the CLI has an inbox: claude); what cannot go in is blocked. With
# eca-a2a off (codex, pi, --no-a2a, --a2a-unlisted, the CLI's own --settings) eca-llm blocks before it comes here.
# When the CLI has told no inbox yet, the screen is looked at once: Claude Code's trust-this-folder question (ecausage.py) gets its own reason.
# Before any path: what the screen's CLI has already answered of this round is not asked again (answered_before).
import os

import ecalib as E
import ecamedia as M


def waits_on_trust(root):
    """Claude Code's trust-this-folder question is on the screen (ecausage.py, claude extension); False on any failure."""
    try:
        import ecausage as U
        return U.waits_on_trust(root)
    except Exception:
        return False


def answered_before(req, root):
    """Sentences of this round an earlier try put into the screen whose turn has ended since, whatever the CLI, flags and
    screen are now ("Not put in twice" in aos-spec/agent/eca/eca-a2a/interrupt) -> (result, rest, answers). result: all of
    them are settled, so (0, the reply) or (1, why) and no CLI is started; else None. rest: req without the settled ones,
    for a turn without the screen (req itself when none is); answers: theirs, to go in front of that turn's."""
    import ecaa2arun as R
    said = M.speakable(M.round_items(req))
    at, answers, stopped = R.settled(root, M.a2a_items(said))
    if not at:
        return None, req, []
    done = [said[n] for n in at]
    rnd = req.get('round') or []
    if len(at) < len(said):
        return None, dict(req, round=[i for i in rnd if not any(i is d for d in done)]), answers
    if not stopped:
        return (0, {'text': R.joined(answers)}), req, []
    gone = {d.get('id') for d in done}      # as run() at STOPPED_RC: the agent drops the round
    R.A.put_change(root, drop=lambda e: e.get('id') in gone)
    R.mark_stopped(root, [i.get('id') for i in rnd if isinstance(i, dict)])
    return (1, R.STOPPED_WHY), req, []


def after(answers, rc, x):
    """A turn's result (rc, x) with the earlier answers (answered_before) in front of its text; a failed one as it is."""
    if rc or not answers:
        return rc, x
    import ecaa2arun as R
    return rc, dict(x, text=R.joined(answers + [x.get('text', '')]))


def into_screen(cli, req, root, wait):
    """The screen is open and eca-a2a is carried: put this round's sentences into the screen's CLI and answer with its
    turns ("Putting into the screen", "The answer" in eca-a2a); what cannot go in is blocked ("Cannot put in").
    -> (0, the reply) or (1, why in English)."""
    import ecaa2a as A
    import ecaa2arun as R
    name = E.screen_name(root)
    head = f'the eca screen is open (tmux session {name})'
    then = 'close it (X eca close: the round then runs again by itself, "When the screen is gone" in aos-spec/agent/eca)'
    items = M.round_items(req)
    if cli not in A.HAS_INBOX:
        return 1, f'{head} and {cli} has no inbox to put the words into ("Blocked when it cannot put in" in aos-spec/agent/eca/eca-a2a); {then}'
    if R.slashed(items):
        return 1, (f'{head} and a sentence of this round starts with "/" (not put in, blocked: "Slash messages are not put in" in aos-spec/agent/eca/eca-a2a): type '
                   f'it in the screen yourself ({E.attach_cmd(root)}), or {then}')
    messages = M.a2a_items(items)
    for m in messages:      # with its id, what a later try of this round finds the message by
        m['sha'] = R.last_sha(m['text'])
    recapped = bool(messages and root and 'round' in req and not E.read_session(root, cli)
                    and os.path.isfile(os.path.join(root, E.FORK_RECAP)))
    if recapped:
        messages[0]['text'] = E.fork_recap(root) + '\n\n' + messages[0]['text']
    # the round's ids: a person's Escape on the turn that took them in leaves them in X/eca/a2a/stopped, and the agent
    # drops the round (aos-spec/agent/eca/eca-a2a/interrupt)
    rc, text = R.run(root, messages, wait, lambda: E.screen_open(root),
                     [it.get('id') for it in req.get('round') or [] if isinstance(it, dict)])
    if rc == 0:
        if recapped:
            E.fork_recap_done(root)
        return 0, {'text': text}
    if text.startswith(R.NO_INBOX):
        then = f'the round runs again {E.INBOX_MARK}, or when you {then}'
    if text.startswith(R.NO_INBOX) and waits_on_trust(root):
        text = (f'blocked: the CLI in the screen waits on its question whether to trust this folder (Claude Code asks once per folder): '
                f'attach ({E.attach_cmd(root)}) and answer it; nothing can be put in until then')
    if text.startswith('blocked: '):
        return 1, f'{head} and the words could not be put into it ("Blocked when it cannot put in" in aos-spec/agent/eca/eca-a2a): {text[9:]}; {then}'
    return 1, text
