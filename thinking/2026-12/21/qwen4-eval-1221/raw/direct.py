# direct.py: one chat call straight to the llama.cpp server, prints timings, reasoning size, content.
import json, sys, time, urllib.request
URL = 'http://192.168.1.189:8080/v1/chat/completions'
def call(messages, **kw):
    body = {'model': 'site-assistant', 'messages': messages}
    body.update(kw)
    t = time.time()
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    r = json.load(urllib.request.urlopen(req, timeout=900))
    dt = time.time() - t
    m = r['choices'][0]['message']
    return {'wall': round(dt, 1), 'finish': r['choices'][0].get('finish_reason'), 'usage': r.get('usage'),
            'timings': r.get('timings'), 'reasoning_chars': len(m.get('reasoning_content') or ''),
            'content': m.get('content'), 'reasoning': m.get('reasoning_content'), 'tool_calls': m.get('tool_calls')}
if __name__ == '__main__':
    spec = json.load(sys.stdin)
    out = call(spec.pop('messages'), **spec)
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
