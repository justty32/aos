# ecallmscreen.py: eca-llm's path while the screen is open and eca-a2a is carried: this round's sentences go into the screen's CLI.
# "Blocked while the screen is open" in aos-spec/agent/eca: the words go into the screen's CLI by the extension eca-a2a
# (ecaa2a.py, ecaa2arun.py; on by default where the CLI has an inbox: claude); what cannot go in is blocked. With
# eca-a2a off (codex, pi, --no-a2a, --a2a-unlisted, the CLI's own --settings) eca-llm blocks before it comes here.
# When the CLI has told no inbox yet, the screen is looked at once: Claude Code's trust-this-folder question (ecausage.py) gets its own reason.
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
    for m, it in zip(messages, M.speakable(items)):      # what a later try of this round finds the message by
        m.update(id=it.get('id'), sha=R.last_sha(m['text']))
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
