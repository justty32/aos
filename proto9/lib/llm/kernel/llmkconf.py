# llmkconf.py: the llm kernel's models and presets and how a call's argv is read: the model list (conf.json), llm models, llm presets.
# "Model list", "preset" in aos-spec/llm/kernel (registering them in a conf.json is ours: "Model list" in its impl):
# X/llm/conf.json first (it may be a link), then llm/conf.json in the source folder; llm call's argv ("llm call"): the
# preset, --model, the flags, --from. A preset's "model" is a name or a list of names in order; which of a list a call
# goes to is llmkpick's ("A preset with a list of models" in the impl).
import json, os

import aos_later
import proclib as P
from llmkbase import FLAGS, LIMIT, MODEL_TIMEOUT, FROM_MAX, KEY_TO_ENV, Bad
from oaicli import key_bad


def cands(p):
    """A preset's models in order: its "model" as a list (one name: a list of one)."""
    return p['model'] if isinstance(p['model'], list) else [p['model']]


def limit_of(conf):
    """The list's "limit": how many may be sent at once (LIMIT when it says none that can be used)."""
    lim = conf.get('limit', LIMIT)
    return lim if isinstance(lim, int) and lim >= 1 else LIMIT


ENV_KEYS = {}      # key_env name -> the key read from this process's env at a part's first start (popped from the env then)


class ConfMixin:
    """The models and presets, and reading a call (a mixin of llmkpart.LLMPart)."""

    # ----- the list of models and presets ("Model list" in aos-spec/llm/kernel/impl: which file is ours) -----
    def conf_path(self):
        """X/llm/conf.json when it is there (a link too, even one to nothing), else llm/conf.json in the source folder."""
        mine = os.path.join(self.dir, 'conf.json')
        return mine if os.path.lexists(mine) else os.path.join(self.src, 'llm', 'conf.json')

    def conf_note(self):
        """For the "up:" log line: which list, when it is not the source folder's."""
        p = getattr(self, 'conf_from', None)
        return f'; list {p}' if p and p != os.path.join(self.src, 'llm', 'conf.json') else ''

    def conf_read(self, path):
        """-> (the list, '') or (None, why it cannot be used, the error's type name)."""
        try:
            with open(path, encoding='utf-8') as fh:
                conf = json.load(fh)
        except FileNotFoundError as e:
            if os.path.islink(path):
                return None, f'{path} is a link to {os.readlink(path)}, which is not there', type(e).__name__
            mine = os.path.join(self.dir, 'conf.json')
            return None, f'no model list: neither {mine} nor {path} is there', type(e).__name__
        except OSError as e:
            return None, f'cannot read {path} ({e.strerror or e})', type(e).__name__
        except ValueError as e:
            return None, f'{path} is not JSON ({e})', type(e).__name__
        if not isinstance(conf, dict):
            return None, f'{path} is not a JSON object', ''
        return conf, '', ''

    def load(self, strict=False):
        """Read the list once (each start of the part). -> '' or why it cannot be used. strict (an agent taking llm on):
        nothing is read in then. Else (a stand-alone L) one log line and no models, and it starts all the same."""
        path = self.conf_path()
        conf, why, kind = self.conf_read(path)
        if why and strict:
            return why
        if why and kind:
            self.log(f'no usable {path} ({kind}); no models')
        conf = conf or {}
        self.limit = limit_of(conf)
        self.take_in(conf, path)
        self.settle(conf)
        return ''

    def take_in(self, conf, path):
        """The list's models and presets read into self.models, self.presets, self.keys (all empty before); what is left
        out gets a log line each. Used by load and by llm reload (llmkreload.Fresh)."""
        self.conf_from = path
        self.conf_dir = os.path.dirname(os.path.realpath(path))      # a relative path in the list is from the folder of the real file ("Model list" in aos-spec/llm/kernel)
        self.skipped = []          # the names of the models left out (for the notices)
        for m in conf.get('models') or []:
            why = self.model_in(m)
            if why:
                self.skipped.append(str(m.get('name') if isinstance(m, dict) else m)[:60])
                self.log(f'model {str(m.get("name") if isinstance(m, dict) else m)[:60]!r} left out: {why}')
        for p in conf.get('presets') or []:
            why = self.preset_in(p)
            if why:
                self.log(f'preset {str(p.get("name") if isinstance(p, dict) else p)[:60]!r} left out: {why}')

    def settle(self, conf):
        """Once the list is the one in use: the env keys it names leave the env, X/llm/models and X/llm/presets written."""
        self.keys_out(conf)
        P.write_file(os.path.join(self.dir, 'models'), self.models_text())       # the same as "llm models"
        P.write_file(os.path.join(self.dir, 'presets'), self.presets_text())     # the same as "llm presets"

    @staticmethod
    def keys_out(conf):
        """The env keys the list names leave the env (a list llm reload refuses too: hooks must not get them)."""
        for m in conf.get('models') or []:     # ours: a key read from L's env leaves it, so the hooks and models L runs
            k = m.get('key_env') if isinstance(m, dict) else None     # do not get it (only a model's own, "Keys for another llm" in aos-spec/llm/kernel/key);
            if isinstance(k, str) and k in os.environ:                # kept in ENV_KEYS for the next start of a part in this process (ext add llm again)
                ENV_KEYS[k] = os.environ.pop(k)

    def from_conf(self, p):
        """A relative path written in the list is from the folder of the real file (a link to it is followed first)."""
        return p if p.startswith('/') else os.path.normpath(os.path.join(self.conf_dir, p))

    def model_in(self, m):
        if not isinstance(m, dict):
            return 'not an object'
        name = m.get('name')
        if not isinstance(name, str) or not name or name.startswith('-') or any(c.isspace() for c in name):
            return 'a name is a word that does not start with "-"'
        if name in self.models:
            return 'the name is taken'
        kind = [k for k in ('llm', 'openai') if k in m]
        if len(kind) != 1:
            return 'give one of "llm" (a root and its argv) or "openai" ({"url", "model"})'
        if kind == ['llm']:
            if not (isinstance(m['llm'], list) and m['llm'] and all(isinstance(x, str) for x in m['llm'])
                    and m['llm'][0]):
                return '"llm" is [a root, its argv...] (a relative root is from the folder of conf.json)'
            t = m['llm'][0]     # "Written in a file" in aos-spec/base/req: a word with $ ($AOS_..., or $HOME/x, which then
            # cannot be called when run) is not joined to the folder (as aos_later.from_file)
            m = dict(m, llm=[t if aos_later.word_kind(t) is not None else self.from_conf(t)] + list(m['llm'][1:]))
        elif not (isinstance(m['openai'], dict) and isinstance(m['openai'].get('url'), str)
                  and isinstance(m['openai'].get('model'), str)):
            return '"openai" is {"url", "model"}'
        flags = m.get('flags', [k for k, _ in FLAGS.values()])
        if not isinstance(flags, list) or any(f not in [k for k, _ in FLAGS.values()] for f in flags):
            return f'"flags" lists some of {", ".join(k for k, _ in FLAGS.values())}'
        for k in ('key_env', 'key_to_env'):     # aos-spec/llm/kernel/key.md: a key is not carried in an AOS_... variable
            if isinstance(m.get(k), str) and m[k].startswith('AOS_'):     # (a replaced word would put it in argv)
                return f'"{k}" is {m[k]}: the variable carrying a key does not start with AOS_ (llm/kernel key.md)'
        media = m.get('media', [])
        if not isinstance(media, list) or any(x != 'image' for x in media):
            return '"media" is a list; the only kind is "image" (["image"] = the model takes pictures)'
        media_out = m.get('media_out', [])
        if not isinstance(media_out, list) or any(x != 'image' for x in media_out):
            return '"media_out" is a list; the only kind is "image" (["image"] = the model gives pictures back)'
        if media_out and kind == ['openai']:
            return '"media_out" needs "llm": [openai-image-gen, ...]: a model L asks itself ("openai") gives no pictures back'
        key = None
        if m.get('key_file') is not None:      # "Keys stay on L's side" in aos-spec/llm/kernel/key: a file outside any root, 0600
            kf = m['key_file']
            if not isinstance(kf, str) or not kf:
                return '"key_file" is a path (a relative one is from the folder of conf.json)'
            kf = self.from_conf(kf)
            try:
                st = os.stat(kf)
            except OSError:
                return 'the file its "key_file" names is not there (not printed: it may be a key put in the wrong place)'
            if st.st_mode & 0o077:
                return f'its key file {kf} is open to others (mode {st.st_mode & 0o777:o}; it must be 600)'
            if os.path.realpath(kf).startswith(os.path.realpath(self.root) + '/'):
                return f'its key file {kf} is under the llm kernel\'s own root (anyone could print it)'
            with open(kf, encoding='utf-8', errors='replace') as fh:
                key = fh.read().strip()
            if key and key_bad(key):      # it would go in a header (or an env): refused here, never printed
                return f'the key in its key file {kf} cannot be sent: {key_bad(key)}'
        elif m.get('key_env') is not None:     # or L's own env
            key = (os.environ.get(str(m['key_env'])) or ENV_KEYS.get(str(m['key_env']), '')).strip() or None
            if key is None:
                return ('the variable its "key_env" names is not set or empty (not printed: it may be a key put in the '
                        'wrong place)')
            if key_bad(key):
                return f'the key in ${m["key_env"]} cannot be sent: {key_bad(key)}'
        self.models[name] = {'name': name, 'about': str(m.get('about', '')).replace('\t', ' ').replace('\n', ' '),
                             'llm': m.get('llm'), 'openai': m.get('openai'), 'flags': flags, 'media': media,
                             'media_out': media_out,
                             'efforts': m.get('efforts'), 'key_to_env': str(m.get('key_to_env') or KEY_TO_ENV),
                             'timeout': m.get('timeout') if isinstance(m.get('timeout'), (int, float)) else MODEL_TIMEOUT}
        if key:
            self.keys[name] = key
        return None

    def preset_in(self, p):
        if not isinstance(p, dict):
            return 'not an object'
        name = p.get('name')
        if not isinstance(name, str) or not name or name.startswith('-') or any(c.isspace() for c in name):
            return 'a preset name does not start with "-" and has no blank or TAB ("preset" in aos-spec/llm/kernel)'
        if name in self.presets:
            return 'the name is taken'
        args = p.get('args') or []
        if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
            return '"args" is a list of strings (argv)'
        try:
            _, mod, fl, frm = self.parse(args)
        except Bad as e:
            return str(e)
        if mod is not None or frm is not None:
            return '--model and --from are not taken in "args" (the model is "model")'
        model = p.get('model')      # a name, or several in order ("A preset with a list of models" in aos-spec/llm/kernel/impl)
        many = isinstance(model, list)
        names = model if many else [model]
        if not names or not all(isinstance(m, str) for m in names):
            return '"model" is a model name, or a list of them in order (not empty)'
        for m in names:
            if m not in self.models:
                return f'model "{m}" is not in the list'
            if many and ',' in m:
                return f'model "{m}" has a ",": a name in a list of models has none (llm presets joins them with ",")'
            try:
                self.check_flags(self.models[m], fl)      # every model listed takes the preset's flags
            except Bad as e:
                return str(e)
        self.presets[name] = {'model': list(names) if many else model, 'args': list(args), 'flags': fl,
                              'about': str(p.get('about', '')).replace('\t', ' ').replace('\n', ' ')}
        return None

    def models_text(self):
        """llm models: one model a line, name TAB the kinds it takes TAB the kinds it gives back TAB about ("-" for none;
        text is always taken and given, not listed)."""
        return ''.join(f'{n}\t{",".join(m["media"]) or "-"}\t{",".join(m["media_out"]) or "-"}\t{m["about"]}\n' for n, m in self.models.items())

    def models_json(self):
        """llm models -j: one JSON a line, {"name", "media", "media_out", "about"} (the keys as in conf.json)."""
        return ''.join(json.dumps({'name': n, 'media': m['media'], 'media_out': m['media_out'], 'about': m['about']},
                                  ensure_ascii=False) + '\n' for n, m in self.models.items())

    def presets_text(self):
        """llm presets: one preset a line, name TAB model TAB flags as argv TAB about (empty if absent).
        A list of models is joined with "," in order."""
        return ''.join(f'{n}\t{",".join(cands(p))}\t{" ".join(p["args"])}\t{p["about"]}\n' for n, p in self.presets.items())

    # ----- llm call: the argv ("llm call flags", "llm call --from" in aos-spec/llm/kernel) -----
    def parse(self, argv):
        """-> (preset or None, --model or None, {flag key: value} in the order given, --from or None); raises Bad."""
        preset = mod = frm = None
        fl = {}
        i = 0
        if argv[:1] == ['--'] and len(argv) > 1:      # "To pass help as an argument instead, put it on stdin or after --" in aos-spec/base/call-help
            preset, i = argv[1], 2
        elif argv and not argv[0].startswith('-'):
            preset, i = argv[0], 1
        while i < len(argv):
            a = argv[i]
            if not a.startswith('--'):
                raise Bad(f'"{a}" is not a flag (the preset, when given, comes first)')
            name, eq, val = a.partition('=')
            if name not in FLAGS and name not in ('--model', '--from'):
                raise Bad(f'unknown flag "{name}"; the flags are --model, {", ".join(FLAGS)}, --from')
            if not eq:
                if i + 1 >= len(argv):
                    raise Bad(f'{name} needs a value')
                val = argv[i + 1]
                i += 1
            i += 1
            if name == '--model':
                mod = val
            elif name == '--from':
                if not val or len(val) > FROM_MAX or any(c.isspace() for c in val):
                    raise Bad(f'--from is a name of 1 to {FROM_MAX} characters, no blanks')
                frm = val
            else:
                key, typ = FLAGS[name]
                try:
                    v = typ(val)
                except ValueError:
                    raise Bad(f'{name} takes {"a number" if typ is float else "a whole number" if typ is int else "a word"}, '
                              f'not "{val}"')
                if typ is str and not v:
                    raise Bad(f'{name} is empty')
                fl.pop(key, None)
                fl[key] = v
        return preset, mod, fl, frm

    def check_flags(self, m, fl):
        """m: a model's record; raises Bad when it does not take one of the flags fl."""
        model = m['name']
        for k, v in fl.items():
            if k not in m['flags']:
                raise Bad(f'model "{model}" does not take --{k.replace("_", "-")} (it takes: '
                          f'{", ".join("--" + f.replace("_", "-") for f in m["flags"]) or "none"})')
            if k == 'effort' and isinstance(m.get('efforts'), list) and v not in m['efforts']:
                raise Bad(f'model "{model}" takes --effort {"|".join(map(str, m["efforts"]))}, not "{v}"')

    def resolve_call(self, argv):
        """-> (preset or None, the models to choose from in order: one, unless a preset lists several and no --model
        is given, the merged flags, --from or '-'); raises Bad. One model: its flags are checked here; several: on the
        one chosen (llmkpick)."""
        preset, mod, fl, frm = self.parse(argv)
        if preset is not None and preset not in self.presets:
            raise Bad(f'unknown preset "{preset}"; presets: {", ".join(self.presets) or "(none)"}')
        if preset is None and mod is None:
            raise Bad('give a preset or --model (there is no default model)')
        models = [mod] if mod is not None else cands(self.presets[preset])
        for model in models:
            if model not in self.models:
                raise Bad(f'unknown model "{model}"; models: {", ".join(self.models) or "(none)"}')
        merged = dict(self.presets[preset]['flags']) if preset is not None else {}
        for k, v in fl.items():
            merged[k] = v
        if len(models) == 1:
            self.check_flags(self.models[models[0]], merged)      # the preset's and the call's together, as that model sees them
        return preset, models, merged, frm or '-'

    def fail_text(self, msg):
        return f'llm kernel {self.root}: {msg}'
