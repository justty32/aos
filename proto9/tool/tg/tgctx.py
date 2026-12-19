# tgctx.py: one run of tg: the env, the state folder, the bot, who is who (user, butler, the line), and tg's own words to the chat.
import json
import os
import threading

import tgaos as A
import tgbot as T
import tgstate as S


class Ctx:
    """One run of tg: the env, the state folder, the bot, who is who."""

    def __init__(self, env, state_dir, bot=None):
        self.env, self.st, self.bot = env, S.State(state_dir), bot
        self.chat = env.get('AOS_TG_CHAT')
        self.user = (env.get('AOS_TG_FROM') or '').rstrip('/') or None
        self.butler = (env.get('AOS_TG_TO') or '').rstrip('/') or None
        self.wait = float(env.get('AOS_TG_WAIT') or 300)
        self.quiet = env.get('AOS_TG_HELD') == 'quiet'
        self.last_err, self.told = None, set()
        self.stop, self.busy = threading.Event(), threading.Lock()     # set to end serve; held while a step works
        T.load_words()                      # both read once: an edit while serve runs changes nothing
        self.head = read_head()

    def line_up(self, line):
        return bool(line['to']) and A.is_running(line['to'])

    def butler_up(self):
        return bool(self.butler) and A.is_running(self.butler)

    def tell(self, text):
        """The program's own words to the chat (〔tg〕…); logged, never raised."""
        try:
            mid = self.bot.say(self.chat, T.cut(text))
            self.record({'message_id': mid, 'kind': 'tg'})
            return True
        except Exception as e:             # a Telegram error, or the state folder not writable
            self.st.log('tell: %s' % (e if isinstance(e, T.TgError) else type(e).__name__))
            return False

    def record(self, row):
        row = dict(row, at=T.now_ts())
        self.st.append('sent.jsonl', json.dumps(row, ensure_ascii=False), S.SENT_MAX)

    def sent_rows(self):
        return self.st.lines('sent.jsonl')


def read_head():
    """letter-head.txt without its # lines; not readable: a short English head of our own."""
    try:
        with open(os.path.join(T.HERE, 'letter-head.txt'), encoding='utf-8') as f:
            text = ''.join(x for x in f if not x.startswith('#')).strip()
    except (OSError, UnicodeDecodeError):
        text = ''
    return text or '[tg] The user typed this on a phone, in Telegram. Answer by mail to {user}.'
