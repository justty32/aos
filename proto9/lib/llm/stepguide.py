# stepguide.py: what a weak model may do next in one round of an agent, decided by code alone (no model, no network): used by oaistep.py.
# look() reads the round from the llm's stdin; plan() gives the next step: code does it itself (a letter is opened, a goal whose file is
# made is marked done), or the model picks from a few tools with few arguments, each held to what makes sense now (a file that is there,
# the file the words name). Words are matched in English and Chinese; what the words do not settle is left open for the model.
import os, re
from dataclasses import dataclass, field

import oaicli

MAX_CALLS = 14          # tool calls in one round; then it is stopped
MAX_FAILS = 3           # a tool that failed this often in the round is not offered again
MAX_LINES = 60          # a file longer than this is not changed (the model picks the line from a list)
MAX_LOOK = 4            # files the model may open when the words name none
MAX_FILES = 60          # names of the work folder's files given to the model
FINISH = 'finish'       # not a tool: the model ends the round with words
CHANGE_LINE = 'change_line'      # not a tool: the model picks one line of a file and says what it becomes; code writes the file
BY_CODE = ('mail_ls', 'mail_show', 'list_dir', 'index_view', 'json_ls', 'json_get')      # reading and mail: code does it, or read_file does

LETTER = re.compile(r'^\[mail\] .*', re.M)
NUMBER = re.compile(r'#(\d+) from ')
FILE = re.compile(r'(?<![A-Za-z0-9_./$-])(?:/|\./)?(?:[A-Za-z0-9_-][A-Za-z0-9_.-]*/)*'
                  r'[A-Za-z0-9_-][A-Za-z0-9_.-]*\.[A-Za-z][A-Za-z0-9]{0,4}(?![A-Za-z0-9_/-])')      # a name with an extension, next to Chinese too
AGENT = re.compile(r'(?<![\w.])/[\w./-]*/procs/[\w-]+')
GOAL = re.compile(r'\bgoal\b|目標', re.I)
WRITE = re.compile(r'\b(write(?! (me |us )?back| to me| me\b)|save|create|make|put|store|add|append|record|note down|copy|update|change|replace|set|fill|start an?|list .* (in|into|to))\b'
                   r'|寫(?!著|的|了)|存(成|到|進|入|檔|一)|建立|新增|新建|開一個|開個|加(上|入|到|進|一)|補(上|到|進|一)|改(成|為)|更新|記(到|在|進|錄)|放(到|進)|做(成|一份)|產生', re.I)
ADD = re.compile(r'(?:^|[.,;:]\s*|\b(?:please|then|and|you|to)\s+)(?:add|append)\b|加(上|入|到|進|一)|補(上|到|進|一)|新增', re.I)
CHANGE = re.compile(r'(?:^|[.,;:]\s*|\b(?:please|then|and|you|to)\s+)(?:change|set|update|replace|correct|fix)\b'
                    r'|\bby (changing|setting|replacing)\b|(改|換|更新|調|設|修正)(成|為|到)', re.I)
NOT_OURS = re.compile(r'(?:^|[.,;:]\s*|\b(?:please|then|and|you|to)\s+)(?:delete|remove|rename|move|take out)\b|刪(除|掉|了)|移除|拿掉|改名|搬(到|去)|移(到|去)', re.I)
READ = re.compile(r'\b(read|open|look|check|see|show|need|find)\b|讀|看|查|找', re.I)
ONLY_READ = re.compile(r'^\W*(please |then |go and |請|去|先|把)*(read|open|look|check|see|find|讀|看|查|找)', re.I)      # a goal that asks for nothing but reading
QUESTION = re.compile(r'[?？]|嗎|\b(what|which|who|when|where|how|why|tell me)\b', re.I)      # never taken as an order to change a file
A_FILE = re.compile(r'\b(file|document|note)\b|檔|文件|筆記', re.I)
SEND = re.compile(r'\b(send|mail|letter|write to|tell)\b|寄|信|通知', re.I)
TIME = re.compile(r'\b(time|date|today|now|clock|hour)\b|時間|幾點|今天|日期|現在|星期幾', re.I)
ASKS = re.compile(r'[?？]|\b(write|send|get|mail)( it)?( to)?( me)? back\b|\blet me know\b|\btell me\b|\bsend me\b|\b(could|can|would) you\b'
                  r'|\b(please|then) (answer|reply|write|send|check|find|look|confirm)\b|回(信|覆|我)(?!了)|(告訴|跟)我(說|講)?|麻煩(你|您)?(看|查|幫|回|確)|幫我|嗎', re.I)
TELLS = re.compile(r'\b(just so you know|heads.up|fyi|for (your )?information)\b|(跟|和|向)(你|您|大家|各位)(說|講|報告)一(聲|下)|通知(你|您|大家|一聲)', re.I)
NO_ANSWER = re.compile(r'\bno (reply|answer|response)\b|\bno need to (reply|answer|respond|write back)|\bfor your information only\b'
                       r'|(不用|不必|不需要?|無需|毋須|免)(再)?(回|答)', re.I)

CANNOT = 'Not done: {}. With this llm I can read files, make new ones, add text to one and change one line of one.'
DESCRIBE = {CHANGE_LINE: 'change one line of the file: the line as it is now, and the whole line as it must be',
            'read_file': 'read a file', 'write_file': 'write the text into the file', 'now': 'the time now',
            'mail_send': 'send a letter', 'goal_done': 'say the goal is reached', FINISH: 'end with your answer, in words'}
TEXT = {'type': 'string', 'minLength': 1}


def shape(props):
    """A JSON schema of an object with exactly these properties."""
    return {'type': 'object', 'properties': props, 'required': list(props), 'additionalProperties': False}


def fits(args, s):
    """Whether the arguments have every property of the shape s, and one of its values where it lists them: checked again here, since an
    upstream that does not keep to the schema could name any file."""
    return all(k in args and ('enum' not in v or args[k] in v['enum']) and (v.get('type') != 'string' or isinstance(args[k], str))
               for k, v in s['properties'].items() if k in s['required'])


@dataclass
class Done:
    """One tool call of the round and its result."""
    name: str
    args: dict
    ok: bool
    text: str


@dataclass
class Round:
    """What look() found: the user's words, the tools there are, the calls so far, the letters told, the goal, the folder's files."""
    words: str
    tools: dict
    calls: list
    letters: list = field(default_factory=list)
    goal: str = None
    files: list = field(default_factory=list)
    may_change: bool = True      # a file that is there may be changed: not for a letter that only the model takes for an order
    made: list = field(default_factory=list)      # the files this agent wrote, as far as its history goes: it may write them again

    def ok(self, name):
        return [c for c in self.calls if c.ok and c.name == name]

    def fails(self, name):
        return sum(1 for c in self.calls if not c.ok and c.name == name)


@dataclass
class Step:
    """The next step. kind: 'call' (code calls tool with args), 'say' (code ends the round with text), 'judge' (first ask the model whether the
    letter text wants an answer, then plan again), 'pick' (the model picks one of offer {tool: schema of its arguments}; hint is
    told to it last; fill {tool: arguments code adds})."""
    kind: str
    tool: str = ''
    args: dict = field(default_factory=dict)
    text: str = ''
    offer: dict = field(default_factory=dict)
    fill: dict = field(default_factory=dict)
    hint: str = ''


def folder_files(cwd='.'):
    """The plain files at the top of the folder, sorted, hidden ones left out; [] when it cannot be read."""
    try:
        return sorted(f for f in os.listdir(cwd) if os.path.isfile(os.path.join(cwd, f)) and not f.startswith('.'))[:MAX_FILES]
    except OSError:
        return []


def file_lines(path):
    """The lines of a text file that may be changed, or None: it cannot be read, or is longer than MAX_LINES."""
    try:
        with open(path, encoding='utf-8') as fh:
            lines = fh.read().split('\n')
    except (OSError, UnicodeDecodeError):
        return None
    return lines if len(lines) <= MAX_LINES else None


def words_in(text):
    """The words and numbers of a text, lower case; a Chinese character counts as a word."""
    return set(re.findall(r'[a-z0-9_]+|[\u3400-\u9fff]', text.lower()))


def made_up(to, *given):
    """Whether the text holds a word that none of the given ones hold: a weak model's own invention, not to be written into a file someone else made."""
    return bool(words_in(to) - words_in('\n'.join(given)))


def with_line(path, line, to):
    """The file's text with its first line that reads line (blanks at both ends apart) made to, the blanks in front and a comma at the end kept."""
    lines = file_lines(path)
    i = next(i for i, x in enumerate(lines) if x.strip() == line)
    old, to = lines[i], to.strip()
    to += ',' if line.endswith(',') and not to.endswith(',') else ''
    lines[i] = old[:len(old) - len(old.lstrip())] + to
    return '\n'.join(lines)


def only_new(path, text):
    """The text to add without the lines the file has already: a weak model likes to repeat the file first."""
    try:
        with open(path, encoding='utf-8') as fh:
            old = {x.strip() for x in fh.read().split('\n')}
    except (OSError, UnicodeDecodeError):
        old = set()
    return '\n'.join(x for x in text.split('\n') if x.strip() not in old or not x.strip()).strip('\n')


def ends_line(path):
    """Whether the file ends with a line break (or is empty), so that text added to it starts a line of its own."""
    try:
        with open(path, 'rb') as fh:
            return fh.read()[-1:] in (b'', b'\n')
    except OSError:
        return True


def done_calls(entries):
    """The tool calls answered in these history entries, in order -> [Done]."""
    asked = {c.get('id'): c for e in entries for c in e.get('calls') or [] if isinstance(c, dict)}
    out = []
    for e in entries:
        if e.get('role') == 'tool':
            c, text = asked.get(e.get('id')) or {}, e.get('text') or ''
            args = c.get('args') if isinstance(c.get('args'), dict) else {}
            ok = e['ok'] if isinstance(e.get('ok'), bool) else not text.startswith(('error', 'invalid arguments', 'blocked'))
            out.append(Done(str(c.get('name') or e.get('name') or ''), args, ok, text))
    return out


def look(req, files):
    """The llm's stdin and the files of the work folder -> Round."""
    rnd = oaicli.this_round(req.get('history') or [])
    words = '\n'.join(e.get('text') or '' for e in rnd if e.get('role') == 'user')
    tools = {t.get('name'): t for t in req.get('tools') or [] if t.get('name')}
    r = Round(words, tools, done_calls(rnd), files=files)
    r.made = [c.args.get('path') for c in done_calls(req.get('history') or []) if c.ok and c.name == 'write_file']
    if 'mail_show' in tools and 'mail_send' in tools:
        r.letters = list(dict.fromkeys(int(n) for line in LETTER.findall(words) for n in NUMBER.findall(line)))
    if 'goal_done' in tools and not r.letters and GOAL.search(words):
        said = re.findall(r'^goal: (.*?)(?: \(reminder \d+\))?$', words, re.M | re.S)
        r.goal = said[-1] if said else (tools['goal_done'].get('description') or '').partition('The goal: ')[2]
        r.calls = done_calls(req.get('history') or [])      # work on a goal goes over several rounds
        again = max((i for i, c in enumerate(r.calls) if c.name == 'goal_done'), default=-1)
        if again >= 0:       # called before: marked done in an earlier round (another goal), or sent back: the work starts again after it
            r.calls = r.calls[again:] if r.calls[again] in done_calls(rnd) else r.calls[again + 1:]
    return r


def letter_body(text):
    """mail_show's print -> (title, body)."""
    head, _, body = ('\n' + text).partition('\ntext: ')
    m = re.search(r'^title: (.*)$', head, re.M)
    return (m[1] if m else ''), (body or text).strip()


def asks(body):
    """Whether a letter wants something back, as far as its words say it outright: True, False, or None (the model judges)."""
    if NO_ANSWER.search(body):
        return False
    if ASKS.search(body):
        return True
    return False if TELLS.search(body) else None


def reply_title(r):
    """The title of the answer to the letter in hand."""
    title = letter_body(r.ok('mail_show')[-1].text)[0]
    return title if title.lower().startswith('re:') else f'Re: {title}'


def named_files(words):
    """The file names in the words, in order, as written there."""
    return list(dict.fromkeys(f.removeprefix('./') for f in FILE.findall(words)))


def plan(r, wants=None):
    """The next step of the round r. wants: the model's judgement of the letter in hand (None: not asked yet)."""
    if len(r.calls) >= MAX_CALLS:
        return Step('say', text=f'Stopped after {len(r.calls)} tool calls without an answer.')
    words, letter = r.words, None
    if r.letters:
        shown = r.ok('mail_show')
        read = [c.args.get('n') for c in shown]
        left = [n for n in r.letters if n not in read and sum(c.args.get('n') == n for c in r.calls) < 2]
        following = Step('call', 'mail_show', {'n': left[0], 'keep': True}) if left else None
        if not shown:
            return following or Step('say', text='No letter could be opened.')
        letter = shown[-1].args.get('n')
        title, words = letter_body(shown[-1].text)
        after = r.calls[max(i for i, c in enumerate(r.calls) if c is shown[-1]) + 1:]
        if any(c.ok and c.name == 'mail_send' for c in after):
            return following or Step('say', text='Answered the letter.')
        said = asks(words)
        wants = wants if said is None else said
        if wants is None:
            return Step('judge', text=f'{title}\n{words}')
        if not wants:
            return following or Step('say', text='Read the letter; it asks for nothing.')
        r = Round(words, r.tools, after, files=r.files, made=r.made, may_change=said is True)
    elif r.goal is not None:
        if r.calls and r.calls[-1].name == 'goal_done' and r.calls[-1].ok:
            return Step('say', text='The goal is marked done.')
        words = r.goal or words
    return offer(r, words, letter)


def offer(r, words, letter):
    """The tools the model may pick from now, for these words (the user's, a letter's or a goal's)."""
    named = named_files(words)
    there = [f for f in named if f in r.files or os.path.isfile(f)]
    read = [c.args.get('path') for c in r.ok('read_file')]
    wrote = [c.args.get('path') for c in r.ok('write_file')]
    verb = WRITE.search(words)
    new = [f for f in named if f not in there or f in r.made]
    target = new if verb or r.goal is not None else []
    question = bool(QUESTION.search(words))
    adding = bool(ADD.search(words)) and not question and r.may_change
    if adding and there and not [f for f in new if f not in there]:      # the only way a file that someone else made is changed
        target = there[-1:]
    to_read = [f for f in there if f not in read and f not in wrote and not (f in r.made and f in target and not adding)]
    to_write = [f for f in target if f not in wrote]
    may = {}
    if 'read_file' in r.tools and to_read:
        return Step('call', 'read_file', {'path': to_read[0]}) if r.fails('read_file') < MAX_FAILS else Step('say', text=f'{to_read[0]} could not be read.')
    others = [f for f in r.files if f not in read and f not in wrote]
    if 'read_file' in r.tools and others and not wrote and (not read or not there and len(read) < MAX_LOOK):
        may['read_file'] = shape({'path': {'enum': others}})
    if 'write_file' in r.tools:
        if to_write:
            may['write_file'] = shape({'path': {'enum': to_write[:1]}, 'content': TEXT})
        elif verb and not named and not wrote and A_FILE.search(words) and not question:      # a file whose name is up to the model
            may['write_file'] = shape({'path': TEXT, 'content': TEXT})
        elif new and not target and not wrote and not question and not READ.search(words):      # no verb we know, but no question either
            may['write_file'] = shape({'path': {'enum': new[:1]}, 'content': TEXT})
    old = any(os.path.isfile(f) for f in to_write[:1])      # one we add to, or one we made before (a goal_done sent back, say)
    fill = {'write_file': {'mode': 'append' if adding else 'replace'}} if old else {}
    sent = r.ok('mail_send')
    if 'mail_send' in r.tools and letter is None and not sent and SEND.search(words):
        to = sorted(set(AGENT.findall(words)))
        if to:
            may['mail_send'] = shape({'to': {'enum': to}, 'title': TEXT, 'text': TEXT})
    if 'now' in r.tools and TIME.search(words) and not r.ok('now') and not wrote and not there:
        may['now'] = shape({})
    for name, tool in r.tools.items():      # a tool we do not know: its required arguments, as its own schema has them
        if name not in DESCRIBE and name not in BY_CODE and not r.ok(name):
            s = tool.get('inputSchema') or {}
            may[name] = shape({k: v for k, v in (s.get('properties') or {}).items() if k in (s.get('required') or [])})
    may = {n: s for n, s in may.items() if r.fails(n) < MAX_FAILS}
    order = not question and there and not target and not wrote and r.may_change      # an order about a file that is there
    if order and 'write_file' in r.tools and CHANGE.search(words):
        lines = file_lines(there[-1])
        if lines is None or not any(x.strip() for x in lines):
            return Step('say', text=CANNOT.format(f'{there[-1]} has no lines I can change, or more than {MAX_LINES}'))
        return Step('pick', offer={CHANGE_LINE: shape({'line': {'enum': list(dict.fromkeys(x.strip() for x in lines if x.strip()))}, 'to': TEXT})},
                    fill={CHANGE_LINE: {'path': there[-1], 'words': words}}, hint=f'Now change {there[-1]}: pick the line that must change, and write that whole line as it must be.')
    if order and NOT_OURS.search(words):
        return Step('say', text=CANNOT.format('no tool of mine deletes, renames or moves'))
    must = 'write_file' in may and bool(to_write)      # the words name a file to make: nothing else ends the round before it is made
    if must:
        may = {n: s for n, s in may.items() if n in ('write_file', 'read_file')}
        return Step('pick', offer=may, fill=fill, hint=f'Now add to {to_write[0]}: only the new text, not what is there already.' if fill.get('write_file') == {'mode': 'append'} else
                    f'Now write {to_write[0]}: only the text that belongs in it, nothing about what you do.')
    if letter is not None:
        may['mail_send'] = shape({'text': TEXT})
        return Step('pick', offer=may, fill={'mail_send': {'re': letter}}, hint='Now answer the letter in one or two sentences: the exact name, number or words it asks for, not where they are.')
    looked = read and not may and ONLY_READ.search(words) and not (verb or CHANGE.search(words) or NOT_OURS.search(words))
    if r.goal is not None and 'goal_done' in r.tools and (wrote or sent or looked):
        return Step('call', 'goal_done')
    if r.goal is not None and there and not may and not (wrote or sent):      # the words order something no rule here knows: never marked done
        return Step('say', text=CANNOT.format(f'I cannot tell from the goal what to write into {there[-1]}'))
    if r.goal is None or not may:
        if not ('mail_send' in may and not read):
            may[FINISH] = shape({'text': TEXT})
    return Step('pick', offer=may, fill=fill, hint='Now answer in one or two sentences, with the exact names and numbers.' if list(may) == [FINISH] and not (wrote or sent)
                else 'Say in a few words that it is done.' if wrote or sent else 'Pick the next step.')
