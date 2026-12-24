#!/usr/bin/env bash
# p-mail-lang.sh: checks the language rule follows the standard's "lang" and "langs", and mail_translate's senders, language and words.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init mail-lang "$1" "$2"
rm -rf "$W"; mkdir -p "$W"
cat > "$W/t.py" <<'PY'
import io, json, os, sys
H, W = sys.argv[1], sys.argv[2]
for d in ('agent', 'agent/attention', 'agent/butler', 'base', 'llm', 'proc'):
    sys.path.insert(0, os.path.join(H, 'lib', d))
sys.path.insert(0, os.path.join(H, 'lib'))
def crashed(*exc):
    print('FAIL the script ran to its end', flush=True)
    sys.__excepthook__(*exc)
sys.excepthook = crashed
import aos_path
import attention_core as C
import attention_lang as lang
import attention_std as stdlib
import butlerio
import mailtranslate

r = lambda ok, name: print(('PASS ' if ok else 'FAIL ') + name)
def put(path, doc):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(doc if isinstance(doc, str) else json.dumps(doc, ensure_ascii=False))

# A. the standard
class Host:
    sending = False
    def __init__(self, root):
        self.root = root; self.rows = {}; self.parked = set(); self.seen = set(); self.sent = []
    def stopping(self): return True      # the sweep thread ends at once
    def mail_letter(self, n): return self.rows.get(n)
    top = (10**6, 10**6)
    def numbers(self): return self.top
    def mail_unread(self): return []
    def mail_seen(self, n): self.seen.add(n)
    def mail_read(self, n): return n in self.seen
    def talk_round(self, ids): return []
    outcomes, words = {}, []
    ready, groups = False, []
    desk = os.path.join(W, 'fake-desk')
    def up(self): return self.ready
    def talk_rounds(self): return []
    def talk_live(self, ids): return None
    def talk_waiting(self, ids): return []
    def talk_forget(self, ids): pass
    def talk_answer(self, ids, text): return 0, ''
    def talk_outcome(self, ids): return None
    def req(self, *a): return 1, ''
    def mail_send(self, **k): return None, 'no'

class Buf:
    s = ''
    def write(self, x): self.s += x

root = os.path.join(W, 'node'); os.makedirs(root)
A = C.Attention(Host(root))
own = os.path.join(A.folder, 'standard.json')
def call(*argv, **doc):
    o = Buf(); rc = A.call(list(argv), io.BytesIO(json.dumps(doc, ensure_ascii=False).encode()), o); return rc, o.s
def check(**doc):
    return call('check', 'ask', '--from', '/x/a', **doc)
def broken():
    try:
        A.std()
    except stdlib.Broken as e:
        return str(e)
    return ''

put(own, {'lang': {'need': 'en'}})
for name, words in (('check ask', ('check', 'ask')), ('ask', ('ask',))):
    rc, o = call(*words, '--from', '/x/a', title='which one')
    r(rc == 1 and 'standard.json' in o and '"en"' in o and 'known: zh' in o,
      f'{name} with an unknown "need" exits 1 and names the file, "en" and the known ones')
r(list(A.store.all()) == [], 'nothing is queued under an unknown language')
put(own, {'lang': 'zh'})
rc, o = check(title='which one')
r(rc == 1 and 'standard.json' in o and '"lang" is not null or an object' in o, '"lang" as a string is broken, no crash')
put(own, {'lang': {'need': 'zh', 'share': 'x'}})
rc, o = check(title='which one')
r(rc == 1 and 'standard.json' in o and '"share" of "lang"' in o, 'a "share" that is not a number is broken, no crash')

put(own, {'lang': {'need': ''}})
r('known: zh' in broken(), 'an empty "need" is refused, not ignored')
put(own, {'lang': {'nead': 'zh'}})
r('unknown key "nead"' in broken(), 'a misspelled key in "lang" is broken')
put(own, {'lang': {'need': None}})
r(broken() == '', '"need" null asks for no language')

put(own, {'lang': {'need': 'zh'}})
rc, o = check(title='please decide')
r(rc == 2 and 'bad format lang-zh: title is 0% Chinese, needs 60%' in o, 'need zh refuses an English title')
r('\nfix: ' in o and 'Traditional Chinese' in o, 'the fix line says Traditional Chinese')
rc, o = check(title='請決定部署時間', text='測試已經通過。')
r(rc == 3, 'need zh passes a Chinese title and text')

JA = {'name': 'Japanese', 'letters': ['HIRAGANA', 'KATAKANA', 'CJK']}
put(own, {'lang': {'need': 'ja'}, 'langs': {'ja': JA}})
rc, o = check(title='これは質問です')
r(rc == 3, 'need ja passes a Japanese title')
rc, o = check(title='please decide')
r(rc == 2 and 'bad format lang-ja: title is 0% Japanese' in o and 'in Japanese' in o, 'need ja refuses English, rule lang-ja')
r(sorted(A.std()['langs']) == ['ja', 'zh'], 'an added language leaves zh in "langs"')
put(own, {'langs': {'ja': {'name': 'Japanese'}}})
r('"langs" "ja"' in broken(), 'a "langs" entry with no letters is broken')
os.remove(own)
std = A.std()
r(std['lang'] is None and stdlib.lang_entry(std) is None, 'with no own file it loads and asks for no language')

ZH = stdlib.shipped()['langs']['zh']
s = '請看 `code` 與 /a/b done'      # 請 看 與 are Chinese, the code span and the path count nothing, "done" is one word
r(lang.zh_count(s) == (3, 1), 'zh_count: a code span and a path are not counted')
r(lang.zh_count('abc中文def') == (2, 2), 'zh_count cuts at the border of Chinese characters')
r(lang.zh_count('これは') == (0, 3), 'zh_count: each kana is one unit of another language')
r(all(lang.lang_count(x, ZH) == lang.zh_count(x) for x in (s, 'abc中文def', 'これは', '你好，hello 世界。')),
  'lang_count with the shipped zh entry gives the pair of zh_count')
LATIN = {'name': 'English', 'letters': ['LATIN']}
r(lang.lang_count('hello world', LATIN) == (2, 0), 'a LATIN entry counts English words')
r(lang.lang_count('你好 hello', LATIN) == (1, 2), 'a LATIN entry counts Chinese characters as another language')

# B. mail_translate, with aos faked: no request goes anywhere
T = os.path.join(W, 't', 'tree')
U = os.path.join(T, 'kernel', 'procs', 'user')
butler = os.path.join(U, 'kernel', 'procs', 'butler')
worker = os.path.join(T, 'kernel', 'procs', 'worker')
V = os.path.join(T, 'kernel', 'procs', 'other')
for d in (butler, worker, V):
    os.makedirs(d)
put(os.path.join(worker, 'state'), 'exited\n')
box, asked, reply = {}, [], ['']
def fake(r_, words, stdin=b'', timeout=60):
    if words[:3] == ['agent', 'mail', 'ls'] and r_ == butler:
        return 0, ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in box.values())
    if words[:2] == ['agent', 'ask']:
        asked.append(stdin.decode())
        return 0, reply[0] + '\n'
    return 1, 'not faked'
butlerio.aos = fake

ZH_ANSWER, EN_ANSWER = '你好\n\n建置完成了', 'hello, it is done'
last = [6]
def go(sender, frm=U, answer=ZH_ANSWER):
    """One run on a copy with a fresh original number (a kept translation is answered from disk) -> (rc, text, n)."""
    last[0] += 1
    n = last[0]
    box.clear(); del asked[:]; reply[0] = answer
    box[1] = {'n': 1, 'from': frm, 'title': f'#{n} hello', 'text': 'the build is done', 'orig': {'n': n, 'from': sender}}
    rc, text = mailtranslate.run(butler, 1)
    return rc, text, n
def kept(n):
    path = os.path.join(butler, 'translated', f'{n}.md')
    if not os.path.isfile(path):
        return ''
    with open(path, encoding='utf-8') as fh:
        return fh.read()
def done(res):
    rc, text, n = res
    return rc == 0 and len(asked) == 1 and '建置完成了' in kept(n)

res = go(worker)
r(done(res) and res[2] == 7, 'a letter of a sender that has exited is translated')
row = butlerio.read_jsonl(os.path.join(butler, 'translated', 'ledger.jsonl'))
r(len(row) == 1 and row[0]['ok'] is True and row[0]['from'] == worker and row[0]['orig'] == 7, 'the ledger row is ok, on the sender')
r('into Traditional Chinese as written in Taiwan' in ''.join(asked), 'by default the translator is asked for Taiwan Chinese')
r(done(go(os.path.join(T, 'kernel', 'procs', 'gone'))), 'a letter of a sender whose folder is gone is translated')
r(done(go(T)), 'a letter of the tree root is translated')
rc, text, n = go('/elsewhere/x')
r(rc == 1 and 'not in this tree' in text and asked == [], 'a sender outside the tree is refused, the translator not asked')
rc, text, n = go(T + '/kernel/procs/../../../elsewhere')
r(rc == 1 and 'not in this tree' in text and asked == [], 'a path that climbs out of the tree is refused')
conf = os.path.join(butler, 'translate.json')
put(conf, {'from': 'any'})
r(done(go('/elsewhere/x')), '"from": "any" translates a sender outside the tree')
put(conf, {'from': 'all'})
rc, text, n = go('/elsewhere/x')
r(rc == 1 and 'tree, any' in text and asked == [], '"from": "all" is refused and names tree and any')
put(conf, {})

rc, text, n = go(worker, answer=EN_ANSWER)
r(rc == 1 and 'the translation is 0% Chinese' in text and len(asked) == 2 and kept(n) == '',
  'an English answer is asked twice and then fails')

put(conf, {'lang': 'xx'})
rc, text, n = go(worker)
r(rc == 1 and '"xx"' in text and 'known: zh' in text and asked == [], 'translate.json "lang" not known: named, nothing asked')
put(conf, {})
ustd = os.path.join(U, 'attention', 'standard.json')
put(ustd, {'lang': {'need': 'ja'}, 'langs': {'ja': JA}})
rc, text, n = go(worker, answer='こんにちは\n\nビルドは完了しました')
r('into Japanese' in ''.join(asked), 'the user\'s standard says which language the translator is asked for')
r(rc == 0 and len(asked) == 1 and 'ビルドは完了しました' in kept(n), 'a Japanese answer passes')
os.remove(ustd)

put(conf, {'user': V})
r(done(go(worker, frm=V)), 'translate.json "user": a copy made by that node is translated')
rc, text, n = go(worker, frm=U)
r(rc == 1 and 'is not a copy' in text and asked == [], 'translate.json "user": a copy from another node is not a copy')
put(conf, {})

words = os.path.join(butler, 'butler-words.json')
put(words, {'translated_head': '[tr] #{n} from {who}'})
rc, text, n = go(worker)
r(rc == 0 and kept(n).split('\n')[0] == f'[tr] #{n} from tree/worker', 'the butler\'s own head line leads the kept file')
put(words, {'translated_head': '[tr] {nope}'})
rc, text, n = go(worker)
r(rc == 0 and kept(n).split('\n')[0] == f'〔譯〕原信 #{n} ← tree/worker；機器翻的，以原信為準',
  'an own head line with an unknown part gives the shipped one')
put(words, {'mark_high': '{0[x]}{n[x]}'})
r(butlerio.word(butler, 'mark_high', n=1) == '[急]', 'an own word that cannot be filled in gives the shipped one')
os.remove(words)
r(butlerio.word(butler, 'mark_high') == '[急]', 'a word with no own file is the shipped one')
PY
out=$(python3 -I "$W/t.py" "$H" "$W" 2>&1)
printf '%s\n' "$out" | while IFS= read -r l; do :; done
while IFS= read -r l; do
  case "$l" in PASS*) pass=$((pass+1)); echo "$l";; FAIL*) fail=$((fail+1)); echo "$l";; *) echo "  $l";; esac
done <<< "$out"
finish
