# agentbasetext.py: the English stdout of an ask that timed out, stalled, was parked, gave way, or met a stop (kept, or maybe lost), and a stopped round's reason cut for a status line.

REASON_MAX = 800      # characters of a round's reason kept in its status line (short_reason)
REASON_TAIL = 300     # of them, from its end: what to do about it is said last


def short_reason(text):
    """A reason on one line, at most REASON_MAX characters: a longer one loses its middle, not the advice at its end."""
    t = ' '.join(str(text).split())
    if len(t) <= REASON_MAX:
        return t
    return t[:REASON_MAX - REASON_TAIL - 5] + ' ... ' + t[-REASON_TAIL:]


def screen_way(reason):
    """What becomes of a round that an eca's screen stopped (the reason has ecalib.SCREEN_MARK): it runs again by itself ("When the
    screen is gone" in aos-spec/agent/eca/main-screen), or, when the CLI has not taken its words in, goes on once it does
    -> the words, or '' for any other reason. So does one cut at the time limit whose words are in that CLI's inbox."""
    if 'the eca screen closed before' in reason:
        return 'The round runs again by itself now that the screen is gone; do not send it again.'
    if 'the eca screen' in reason:
        said = ('The round runs again by itself once the screen is gone, or goes along with the next message said to the agent '
                '(one answer for all of them); do not send it again.')
        if 'did not take' in reason:
            said = 'The round goes on by itself once the CLI in the screen takes the words in; ' + said[0].lower() + said[1:]
        return said
    if 'the round goes on by itself once' in reason:      # ecalib.LATE_MARK
        when = 'that turn in the screen has ended' if 'once that turn has ended' in reason else 'the CLI in the screen has taken the words in'
        return (f'The round goes on by itself once {when}, or goes along with the next message said to the agent '
                '(one answer for all of them); do not send it again.')
    return ''


def ask_timeout_text(t, mid, where, root):
    """"ask waits too long" in aos-spec/agent: the English stdout of an ask that timed out. where: 'gate' | 'queue' | 'next' (withdrawn: exit 124)
    or 'round' | 'yielded' | 'stalled:<reason>' (taken in: exit 3, the last line is the id)."""
    head = f'ask timed out after {t:g}s. '
    if where == 'gate':
        return (head + 'The message had not been taken in yet (it was still waiting on the before_received hooks, so it never got '
                'an id), so it was withdrawn: the agent never saw it and will not answer it. Say or ask again if you still '
                'want an answer.')
    if where.startswith('stalled') and screen_way(where):
        return (head + f'The message (id {mid}) was taken in, but its round stopped without an answer ({where[len("stalled:"):]}). '
                f'{screen_way(where)} Use "aos req {root} agent listen {mid}" to get the answer later, or "aos req {root} agent ctl '
                f'cancel" before then to drop it.\n{mid}')
    if where.startswith('stalled'):
        return (head + f'The message (id {mid}) was taken in, but its round stopped without an answer '
                f'({where[len("stalled:"):] or "the model call failed or was blocked"}). It stays in the history and goes to '
                f'the model again with the next message said to the agent, and gets that answer. Use "aos req {root} agent listen '
                f'{mid}" to get it later, or "aos req {root} agent ctl cancel" before then to drop it.\n{mid}')
    if where == 'yielded':
        return (head + f'The message (id {mid}) was taken in, but its round was stopped because a person opened the screen. It is not '
                f'lost: it runs again by itself once the screen is left. Use "aos req {root} agent listen {mid}" to get the answer later, '
                f'or "aos req {root} agent ctl cancel {mid}" to drop it.\n{mid}')
    if where in ('queue', 'next'):
        at = ('it was still waiting in the queue (--queue) for the current round to finish' if where == 'queue'
              else 'it was waiting for the agent\'s next call to the model')
        return (head + f'The message (id {mid}) had not been taken in yet ({at}), so it was withdrawn: the agent never saw it '
                'and will not answer it. Say or ask again if you still want an answer.')
    return (head + f'The message (id {mid}) was already taken into the current round, so it could not be withdrawn: the agent '
            f'may still answer it. Use "aos req {root} agent listen {mid}" to get the answer later, or "aos req {root} agent ctl cancel" to '
            f'drop the whole round (and every message in it).\n{mid}')


def ask_stalled_text(reason, mid, root, pictures=0, eca=False):
    """"ask on a failed llm call" in aos-spec/agent: an ask (no -k) whose round stopped (llm failed / blocked) ends at once
    with exit 3 (taken, do not send it again). "llm failed|blocked: <reason>" (the reason as it is, any number of lines);
    then, in English, what became of the message; the last line is its id. pictures: how many entries (history, messages
    not taken in) carry pictures; with some, a failed call says the other two ways out ("When the llm takes no images"
    in aos-spec/agent/image); eca: X is an eca, whose history rm is refused (aos-spec/agent/eca)."""
    why = ('a before_llm hook blocked the model call' if reason.startswith('llm blocked:')
           else 'the model call did not go through')
    reason = reason.rstrip('\n')
    if screen_way(reason):
        return (f'{reason}\nThe round that took in this message (id {mid}) stopped without an answer: {why}. The message is not lost. '
                f'{screen_way(reason)} Use "aos req {root} agent listen {mid}" to get that answer (listen keeps waiting), or ask with -k '
                f'(--keep-waiting) to wait for it instead of ending at once. To drop it instead, "aos req {root} agent ctl cancel" '
                f'before then (it drops every message waiting from that round).\n{mid}')
    return (f'{reason}\nThe round that took in this message (id {mid}) stopped without an answer: {why}. The message is not lost: '
            f'it stays in the history and goes to the model again with the next message said to the agent, which answers it '
            f'too (one answer for all of them). Use "aos req {root} agent listen {mid}" to get that answer later (listen keeps waiting), '
            f'or ask with -k (--keep-waiting) to wait for it instead of ending at once. To drop it instead, "aos req {root} agent ctl '
            f'cancel" before the next message (it drops every message waiting from that round).'
            + (image_way_out(root, pictures, eca) if pictures and not reason.startswith('llm blocked:') else '') + f'\n{mid}')


def image_way_out(root, pictures, eca=False):
    """The two sentences a failed call adds while the history has pictures: one bad picture, or no more pictures. On an
    eca the bad picture is one of this round's (eca-llm hands only those): the round is dropped, history rm is refused."""
    one = (f'drop the round that carries it with "aos req {root} agent ctl cancel" (an eca\'s history rm is refused)' if eca
           else f'remove that entry with "aos req {root} agent history rm <n>" (the number "aos req {root} agent history ls" shows)')
    return (f' The history has pictures ({pictures} entr{"ies" if pictures != 1 else "y"}); if the llm refused them: when '
            f'only one picture is the problem (broken, or refused), {one}; if the llm takes no pictures at all, switch to '
            f'one that does ("aos req {root} agent llm set ...") and then "aos req {root} agent ctl retry", or, when this agent should take '
            f'no more pictures, "aos req {root} agent ext rm image" (each picture becomes a mark, the words stay).')


def ask_parked_text(reason, mid, root):
    """"ask when parked" in aos-spec/agent/park: an ask (no -k) whose round got exit 3 from the llm (taken, no answer yet) ends at once with exit 3:
    the reason as it is (the llm's stdout), then what became of the message; the last line is its id."""
    reason = reason.rstrip('\n')
    return (f'{reason}\nThe model took the round with this message (id {mid}) but has no answer yet (it exited 3), so the '
            f'round is parked: the message stays in the history, and it will not go along with the next message (that one '
            f'starts a round of its own). "aos req {root} agent ctl retry {mid}" runs the parked round again; "aos req {root} agent listen '
            f'{mid}" gets its answer then.\n{mid}')


def ask_yielded_text(reason, mid, root):
    """An ask (no -k) whose round gave way to a person who opened the screen ends at once with exit 3: the reason, then what became of the message;
    the last line is its id."""
    reason = reason.rstrip('\n')
    return (f'{reason}\nThe round with this message (id {mid}) was stopped because a person opened the screen. The message is not lost: '
            f'the round runs again by itself once the screen is left, do not send it again. "aos req {root} agent listen {mid}" gets '
            f'its answer then.\n{mid}')


def stopped_text(mid, root):
    """"ask at stop", "chat at stop" in aos-spec/agent: an ask (or the line a chat waits on) still waiting when the agent is stopped: exit 3."""
    return (f'agent stopped. The message (id {mid}) is kept, do not send it again: it will be answered after the agent is started again, '
            f'but not always by itself. "aos req {root} agent ctl retry" runs the waiting rounds (a parked one only that way; a stopped '
            f'one also goes with your next message). Use "aos req {root} agent listen {mid}" to get the answer then.\n{mid}')


def lost_text(mid, root, why):
    """An ask (or a chat's line) still waiting when the agent is stopped while save.json cannot be written: exit 1, no id line."""
    return (f'agent stopped, and the message (id {mid}) may be lost: {root}/agent/save.json cannot be written ({why}), so it was not saved. '
            f'After the agent is started again, look whether it is there ("aos req {root} agent history ls") before sending it again.')
