# oaistep.py: the llm for a weak model talks with it: the messages of a round in plain words, one JSON object held to a schema back, and the reply for the agent.
# What may be asked for is stepguide's; the flags, the key, the POST and its errors are oaicli's.
import json

import oaicli as C
import oailib as O
import stepguide as G

MAX_TOKENS = 400        # when --max-tokens is not given: a weak model that does not stop would hold the server until --timeout
BEFORE = 6              # history entries before this round that are sent too
RESULT_SHOWN = 6000     # characters of one tool result shown to the model

JUDGE = ('A letter came to you. Does its writer want something back from you?\n'
         '"ask": it has a question for you, or asks you to do, check, find, send or confirm something.\n'
         '"news": it only tells what happened or will happen; nobody waits for you.\n'
         'Reply as JSON {"kind": ...}.')
EXAMPLES = (('Which floor is the new office on? Please write back.', 'ask'), ('The new office is on floor 5. The move is finished.', 'news'),
            ('麻煩查一下 seats.txt，跟我說 Kim 坐哪裡。', 'ask'), ('seats.txt 我改好了，Kim 換到窗邊，其他人不變。', 'news'),
            ('Tell me your version number.', 'ask'), ('備份昨晚跑完了，沒有錯誤，下次是週日。', 'news'))


class Model:
    """The upstream for one run of the program: held() asks it for one JSON object; the usage of every call is added up."""

    def __init__(self, a, key):
        self.a, self.key, self.usage = a, key, {}

    def held(self, msgs, schema, name, max_tokens, temperature):
        """One POST held to schema -> the JSON object, or None when what came back is not whole. Raises oaicli.Failed."""
        a = self.a
        body = {'model': a.model, 'messages': msgs, 'max_tokens': max_tokens, 'temperature': temperature,
                'response_format': {'type': 'json_schema', 'json_schema': {'name': name, 'schema': schema}}}
        if a.effort:
            body['reasoning_effort'] = a.effort
        full, msg = C.answer(C.post(a.url, body, self.key, a.timeout, a.url), self.key, a.url)
        for k, v in (O.from_reply(full, msg).get('usage') or {}).items():
            self.usage[k] = self.usage.get(k, 0) + v
        try:
            got = json.loads(msg.get('content') or '')
        except ValueError:
            return None
        return got if isinstance(got, dict) else None

    def wants_answer(self, letter):
        """Whether the letter's writer waits for something; when the model's word cannot be read, True (an answer too many is the smaller harm)."""
        msgs = [{'role': 'system', 'content': JUDGE}]
        for text, kind in EXAMPLES:
            msgs += [{'role': 'user', 'content': text}, {'role': 'assistant', 'content': json.dumps({'kind': kind})}]
        got = self.held(msgs + [{'role': 'user', 'content': letter}], G.shape({'kind': {'enum': ['ask', 'news']}}), 'kind', 20, 0)
        return not got or got.get('kind') != 'news'


def messages(req, r, step):
    """The conversation as a weak model reads it best: tool calls and their results in words, the files at hand and the hint last."""
    h = req.get('history') or []
    start = max(0, len(h) - len(C.this_round(h)) - BEFORE)
    rows = '\n'.join(f'- {n}({", ".join(s["properties"])}): {describe(r, n)}' for n, s in step.offer.items())
    msgs = [{'role': 'system', 'content': f'{req.get("system") or ""}\nEach step, reply with one JSON object {{"tool": ..., "args": {{...}}}}. Tools now:\n{rows}'}]
    names = {c.get('id'): c.get('name') for e in h for c in e.get('calls') or [] if isinstance(c, dict)}

    def add(role, text):
        if msgs[-1]['role'] == role:
            msgs[-1]['content'] += '\n\n' + text
        else:
            msgs.append({'role': role, 'content': text})
    for e in h[start:]:
        t = e.get('text') or ''
        if e.get('role') == 'tool':
            add('user', f'Result of {names.get(e.get("id")) or e.get("name") or "the tool"}:\n{t[:RESULT_SHOWN]}')
        elif e.get('role') == 'assistant':
            for c in e.get('calls') or []:
                add('assistant', json.dumps({'tool': c.get('name'), 'args': c.get('args')}, ensure_ascii=False))
            if not e.get('calls'):
                add('assistant', json.dumps({'tool': G.FINISH, 'args': {'text': t}}, ensure_ascii=False))
        else:
            add('user', t)
    if r.goal:
        add('user', f'The goal: {r.goal}')
    add('user', (f'(Files in your work folder: {", ".join(r.files)})\n' if 'read_file' in step.offer else '') + step.hint)
    return msgs


def describe(r, name):
    """What the model is told a tool does: ours for the shipped ones, else the first sentence of its own description."""
    return G.DESCRIBE.get(name) or ((r.tools.get(name) or {}).get('description') or '').split('. ')[0]


def next_reply(req, model, a):
    """One llm reply {"text", "calls"?} for the round in req. Raises oaicli.Failed."""
    r = G.look(req, G.folder_files())
    step = G.plan(r)
    if step.kind == 'judge':
        step = G.plan(r, model.wants_answer(step.text))
    n = len(req.get('history') or [])
    if step.kind == 'say':
        return {'text': step.text}
    if step.kind == 'call':
        return {'text': '', 'calls': [{'id': f'step{n}', 'name': step.tool, 'args': step.args}]}
    schema = {'anyOf': [G.shape({'tool': {'const': t}, 'args': s}) for t, s in step.offer.items()]}
    failed = bool(r.calls) and not r.calls[-1].ok
    temperature = a.temperature if a.temperature is not None else 0.6 if failed else 0      # the same words again would fail the same way
    got = model.held(messages(req, r, step), schema, 'step', a.max_tokens or MAX_TOKENS, temperature)
    if not got or got.get('tool') not in step.offer or not isinstance(got.get('args'), dict) or not G.fits(got['args'], step.offer[got['tool']]):
        raise C.Failed('the model gave no whole step (cut off at --max-tokens, or the upstream does not keep to a JSON schema)')
    tool, args = got['tool'], got['args']
    if tool == G.FINISH:
        return {'text': str(args.get('text') or '')}
    if tool == G.CHANGE_LINE:
        path = step.fill[tool]['path']
        if G.made_up(args['to'], args['line'], step.fill[tool]['words']):
            return {'text': G.CANNOT.format(f'the change to {path} would have held words nobody gave, so {path} is as it was')}
        return {'text': '', 'calls': [{'id': f'step{n}', 'name': 'write_file', 'args': {'path': path, 'content': G.with_line(path, args['line'], args['to']), 'mode': 'replace'}}]}
    if step.fill.get(tool) == {'mode': 'append'} and args['path'] not in r.made:
        args['content'] = G.only_new(args['path'], args['content'])
        if not args['content'] or G.made_up(args['content'], r.words, r.goal or '', *(c.text for c in r.calls if c.ok)):
            return {'text': G.CANNOT.format(f'the text to add to {args["path"]} was there already or held words nobody gave, so {args["path"]} is as it was')}
    if step.fill.get(tool) == {'mode': 'append'} and not G.ends_line(args['path']):
        args['content'] = '\n' + args['content']
    if tool == 'mail_send' and 're' in step.fill.get(tool, {}):
        args = {'title': G.reply_title(r), **args}
    return {'text': '', 'calls': [{'id': f'step{n}', 'name': tool, 'args': {**args, **step.fill.get(tool, {})}}]}


def main(prog):
    """The entry: a call with tools goes step by step; one with none (compact asking for a summary) is a plain chat call."""
    a, key, req, _, die = C.start(prog)
    model = Model(a, key)
    try:
        if req.get('tools'):
            out = next_reply(req, model, a)
        else:
            body = {'model': a.model, 'messages': O.to_messages(req), 'max_tokens': a.max_tokens or MAX_TOKENS}
            if a.temperature is not None:
                body['temperature'] = a.temperature
            out = O.from_reply(*C.answer(C.post(a.url, body, key, a.timeout, a.url), key, a.url))
    except C.Failed as e:
        die(e.text, e.rc)
    if model.usage:
        out['usage'] = model.usage
    print(C.mask(json.dumps(out, ensure_ascii=False), key))
