# ecausage.py: what ecaquota.py needs for aos-eca-usage (aos-spec/agent/eca/eca-usage): the panel's reading and the screen calls it needs (ecascreen).
# Measure the account's used quota by typing /usage into an idle eca screen and reading its panel: the pure pieces
# (read the usage windows out of the panel's text; is Claude Code's input box empty; did "/usage" show in it as typed;
# is a turn running) and the screen calls it needs (ecascreen). The input-box reading is a copy of proto8's
# screen_slash.py (Claude Code 2.1.325), so this stands on its own. Also: does the screen wait on Claude Code's "trust this
# folder" question (waits_on_trust; eca-llm asks it when the CLI has told no inbox yet).
import re

import ecascreen as S

COMMAND = '/usage'
BUSY_MARK = 'esc to interrupt'      # Claude Code's spinner line while a turn runs ("... · esc to interrupt)")
RULE, INPUT_MARK = '─', '❯'
FOOTER_MAX = 3            # non-empty lines allowed under the box (the mode / hint footer); more = not the live input box
ESC_TOKEN = re.compile(r'\x1b\[([0-9:;]*)m|\x1b(?:\[[0-9:;<=>?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|.)|([^\x1b]+)')
USED = re.compile(r'(\d{1,3}(?:\.\d+)?)\s*%\s*used\b', re.I)
RESETS = 'Resets'
# the marks and dialogs below: from the text of Claude Code 2.1.358, not seen on a real screen
PENDING = ('Loading usage data…', 'Refreshing usage…')      # the panel still waits for the server's answer
PARTIAL = ("Couldn't refresh usage data", "Couldn't load usage data", 'Partial usage data', 'Showing last-known usage',
           'Per-model breakdown unavailable')      # the panel says a window may be missing or old


# ----- the panel (Claude Code 2.1.346: Settings > Usage) -----
def parse_usage(text):
    """The usage windows in the text of a /usage panel (capture-pane -p, no escapes): every bar line with "N% used",
    its title the nearest non-blank line above it (not itself a bar line), its reset the next non-blank line below it
    when that starts with "Resets" (what follows "Resets", up to " · "; else None). As many windows as there are, in
    screen order; titles kept as they are written. left_pct is what is left of 100, never below 0.
    -> [{"title", "used_pct", "left_pct", "resets"}] ([] when none)."""
    lines = [ln.rstrip() for ln in text.replace('\xa0', ' ').splitlines()]
    out = []
    for i, ln in enumerate(lines):
        m = USED.search(ln)
        if not m:
            continue
        j = i - 1
        while j >= 0 and not lines[j].strip():
            j -= 1
        if j < 0 or USED.search(lines[j]):
            continue
        k = i + 1
        while k < len(lines) and not lines[k].strip():
            k += 1
        resets = None
        if k < len(lines) and lines[k].strip().startswith(RESETS):
            resets = lines[k].strip()[len(RESETS):].split(' · ')[0].strip() or None
        v = float(m.group(1))
        left = round(max(0.0, 100.0 - v), 4)
        out.append({'title': lines[j].strip(), 'used_pct': int(v) if v.is_integer() else v, 'left_pct': int(left) if left.is_integer() else left, 'resets': resets})
    return out


# ----- the screen before and after typing (capture-pane -p -e: with escapes, so the dim placeholder can be told) -----
def _dim_after(params, dim):
    """SGR parameters -> dim state; the colour parameters of 38/48/58 (;5;N or ;2;R;G;B) are skipped, not read as 2."""
    parts = params.replace(':', ';').split(';') if params else ['0']
    i = 0
    while i < len(parts):
        p = parts[i]
        if p in ('38', '48', '58'):
            kind = parts[i + 1] if i + 1 < len(parts) else ''
            i += 5 if kind == '2' else 3 if kind == '5' else 2
            continue
        if p in ('', '0', '22'):
            dim = False
        elif p == '2':
            dim = True
        i += 1
    return dim


def plain(line, dim_too=True):
    """One capture-pane -e line without escapes; dim_too=False also drops the dim (SGR 2) runs."""
    out, dim = [], False
    for m in ESC_TOKEN.finditer(line):
        if m.group(2) is not None:
            if dim_too or not dim:
                out.append(m.group(2))
        elif m.group(1) is not None:
            dim = _dim_after(m.group(1), dim)
    return ''.join(out)


def input_state(screen):
    """'empty', 'typed' or 'unknown' for Claude Code's input box: the lines between the last two full-width rules, the
    first starting with the prompt mark; empty = nothing after it but its dim placeholder."""
    lines = screen.split('\n')
    rules = [i for i, ln in enumerate(lines) if len(plain(ln).strip()) >= 10 and set(plain(ln).strip()) == {RULE}]
    if len(rules) < 2 or rules[-1] - rules[-2] < 2:
        return 'unknown'
    if len([ln for ln in lines[rules[-1] + 1:] if plain(ln).strip()]) > FOOTER_MAX:
        return 'unknown'          # an old box further up (a dialog or panel below it)
    box = lines[rules[-2] + 1:rules[-1]]
    if not plain(box[0]).startswith(INPUT_MARK):
        return 'unknown'
    if len(box) > 1:
        return 'typed'            # a second line (Shift+Enter, or long text wrapped)
    typed = plain(box[0], dim_too=False).replace(INPUT_MARK, '', 1)
    return 'typed' if typed.replace('\xa0', ' ').strip() else 'empty'


def busy_shown(screen):
    """A turn is running: the spinner line's "esc to interrupt" is on the screen."""
    return BUSY_MARK in plain(screen).lower()


def typed_shown(screen, command=COMMAND):
    """The input box (between the last two rules) is one line: the prompt mark, command and nothing else (the dim parts left out). Not asked how many lines
    are below it: the list of commands may be."""
    lines = screen.split('\n')
    rules = [i for i, ln in enumerate(lines) if len(plain(ln).strip()) >= 10 and set(plain(ln).strip()) == {RULE}]
    if len(rules) < 2 or rules[-1] - rules[-2] != 2:
        return False
    t = plain(lines[rules[-2] + 1], dim_too=False).replace('\xa0', ' ').strip()
    return t.startswith(INPUT_MARK) and t[len(INPUT_MARK):].strip() == command


# ----- the screen (ecascreen.py: tmux -L <screen name>) -----
def capture(root, escapes):
    """The screen's visible text: with escapes (for the input box), or with wrapped lines joined (for the panel)."""
    return S.text(root, escapes)


def keys(root, *k, literal=False):
    return S.keys(root, *k, literal=literal)


TRUST_PHRASES = ('trust this folder', 'trust this repository', 'trust the files in this folder')   # 2.1.358 / older Claude Code dialog titles
TRUST_CAPTURE_S = 4


# Claude Code's other questions: (the phrases that must all be there, what to call it)
DIALOGS = (
    (('Select login method',), 'login question'),
    (('Choose the text style that looks best',), 'first-run theme question'),
    (('running in Bypass Permissions mode', 'Yes, I accept'), 'Bypass Permissions warning'),
    (('New MCP server found in this project',), "question about this project's MCP servers"),
    (('new MCP servers found in this project',), "question about this project's MCP servers"),
    (('Allow external CLAUDE.md file imports?',), 'question about external CLAUDE.md imports'),
    (('Do you want to use this API key?',), 'question about an API key in the environment'),
)


def _flat(text):
    """Text for matching a phrase: no escapes, lower case, whitespace joined."""
    return ' '.join(plain(text).lower().split())


def trust_question_shown(text):
    """Claude Code's "trust this folder" dialog is in the screen text (case-insensitive; all known titles)."""
    low = _flat(text)
    return any(p in low for p in TRUST_PHRASES)


def dialog_shown(text):
    """What to call the question of DIALOGS in the screen text, or None (trust: trust_question_shown, asked first)."""
    low = _flat(text)
    return next((name for phrases, name in DIALOGS if all(p.lower() in low for p in phrases)), None)


def pending_shown(text):
    """The panel says it is loading or refreshing."""
    low = _flat(text)
    return any(p.lower() in low for p in PENDING)


def partial_shown(text):
    """The first phrase of PARTIAL on the text, or None."""
    low = _flat(text)
    return next((p for p in PARTIAL if p.lower() in low), None)


def waits_on_trust(root):
    """The screen's CLI waits on the once-per-folder trust question. Never raises: a capture that fails is False."""
    try:
        rc, text = S.text(root, False, timeout=TRUST_CAPTURE_S)
        return rc == 0 and trust_question_shown(text)
    except Exception:
        return False
