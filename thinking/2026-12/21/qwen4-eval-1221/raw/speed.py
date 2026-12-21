# speed.py: a few direct calls for speed numbers; writes raw/speed-*.json and prints a summary line each.
import json, sys
sys.path.insert(0, sys.argv[1])
from direct import call
long_in = open(sys.argv[2]).read()
tests = {
 'puzzle-default': dict(messages=[{'role':'user','content':("A farmer has 17 sheep. All but 9 run away. Then he buys twice as many as he has left, and sells 5. How many sheep does "
                                                            "he have? Show the answer as a number only.")}]),
 'puzzle-low': dict(messages=[{'role':'user','content':("A farmer has 17 sheep. All but 9 run away. Then he buys twice as many as he has left, and sells 5. How many sheep does "
                                                        "he have? Show the answer as a number only.")}], reasoning_effort='low'),
 'long-out': dict(messages=[{'role':'user','content':'Write a 700-word plain-English explanation of how Unix pipes work, for a junior programmer. No headings.'}]),
 'long-in-8k': dict(messages=[{'role':'user','content':long_in + '\n\nIn three sentences: what is this file about?'}]),
}
for name, spec in tests.items():
    msgs = spec.pop('messages')
    r = call(msgs, **spec)
    json.dump(r, open(f'raw/speed-{name}.json','w'), ensure_ascii=False, indent=1)
    t = r['timings'] or {}
    print(name, 'wall', r['wall'], 'finish', r['finish'], 'prompt_n', t.get('prompt_n'), 'pp/s', round(t.get('prompt_per_second',0)),
          'out', t.get('predicted_n'), 'tg/s', round(t.get('predicted_per_second',0),1), 'reason_chars', r['reasoning_chars'],
          'content_chars', len(r['content'] or ''), flush=True)
