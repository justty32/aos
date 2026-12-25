# llmkreload.py: llm reload -- the llm kernel reading its model list (models, presets, keys) again while it runs, all or nothing.
# "Reload" in the impl (aos-spec/llm/kernel/impl/reload.md). A mixin of llmkpart.LLMPart (self.cv, self.reload_lk,
# self.limits, self.log, self.fail_text, self.is_stopping; the list and its two files are llmkconf's). The new list is
# read in beside the one in use (Fresh) and swapped in whole: self.models, self.presets and self.keys are replaced,
# never changed, so a call keeps the records and keys it took on its way in (llmkpart.call). "limit" is not taken.
import aos_lib as L
import proclib as P
import llmkwords as W
from aos_limit import Broken
from llmkbase import button_args
from llmkconf import ConfMixin, limit_of


class Fresh(ConfMixin):
    """A list being read in, apart from the one in use: models, presets and keys of its own; what it leaves out is
    collected in lines, not logged."""

    def __init__(self, part):
        self.dir, self.src, self.root = part.dir, part.src, part.root
        self.models, self.presets, self.keys = {}, {}, {}
        self.skipped, self.lines = [], []

    def log(self, msg):
        self.lines.append(msg)


class ReloadMixin:
    """llm reload (a mixin of llmkpart.LLMPart)."""

    def h_reload(self, argv, out):
        """llm reload [--from <name>]: 0 and what changed; 1 and why, the list in use staying; 2 a wrong call."""
        words, frm = button_args(argv, 'reload')
        if words:
            raise L.UsageError('llm reload: takes no words but --from <name> (nothing done)')
        who = W.who_log(frm, self.root)
        with self.reload_lk:      # one at a time, the two files included
            if self.is_stopping():
                return self.reload_no(out, who, ['stopping'])
            path = self.conf_path()
            fresh, conf, why = self.read_fresh(path)
            if why:
                return self.reload_no(out, who, why)
            with self.cv:         # no call comes in between the check and the swap
                if self.is_stopping():
                    why = ['stopping']
                else:
                    why = self.limits_hold(fresh)
                if not why:
                    said = self.what_changed(fresh)
                    self.models, self.presets, self.keys = fresh.models, fresh.presets, fresh.keys
                    self.conf_from, self.conf_dir, self.skipped = fresh.conf_from, fresh.conf_dir, fresh.skipped
                    self.limits.models = set(fresh.models)
            if why:
                return self.reload_no(out, who, why)
            said = [f'read {path}: {len(fresh.models)} models, {len(fresh.presets)} presets'] + (said or ['no change'])
            if limit_of(conf) != self.limit:
                said.append(f'"limit" in the list is {limit_of(conf)}; {self.limit} stays in use until the next start')
            try:
                self.settle(conf)
            except (OSError, ValueError) as e:      # ValueError: text that is no UTF-8; the new list is in use all the same
                said.append(f'llm/models or llm/presets could not be written ({getattr(e, 'strerror', None) or type(e).__name__})')
        self.log(f'reload by {who}: ' + '; '.join(said))
        out.write('\n'.join(said) + '\n')
        return 0

    def read_fresh(self, path):
        """-> (the list read in, the file as JSON, []) or (None, None, every reason it cannot be taken)."""
        try:
            conf, why, _ = self.conf_read(path)
            if why:
                return None, None, [why]
            wrong = [f'"{k}" in {path} is not a list' for k in ('models', 'presets')
                     if k in conf and not isinstance(conf[k], list)]
            if wrong:
                return None, None, wrong
            fresh = Fresh(self)
            try:
                fresh.take_in(conf, path)
            finally:
                self.keys_out(conf)      # also when it is refused
        except Exception as e:      # not to be met at a start either; only its type: its words might hold a key
            return None, None, [f'{path} could not be read in ({type(e).__name__})']
        return (None, None, fresh.lines) if fresh.lines else (fresh, conf, [])

    def limits_hold(self, fresh):
        """(under self.cv) -> [] or why the limit table forbids the swap: a row's "model" that is in use now and that
        the new list lacks would leave a broken table, which lets nothing through. A table broken already: not checked."""
        try:
            rows = self.limits.table()
        except Broken:
            return []
        lost = sorted({r['model'] for r in rows if 'model' in r and r['model'] not in fresh.models})
        if not lost:
            return []
        return [f'limits.json names {", ".join(lost)} in a row\'s "model", and the new list lacks it; change that row first']

    def what_changed(self, fresh):
        """(under self.cv, before the swap) -> the lines saying how fresh differs from the list in use ([]: it does not).
        A model whose key alone changed counts as changed; no key is ever part of a line."""
        lines = []
        for head, old, new, oks, nks in (('', self.models, fresh.models, self.keys, fresh.keys),
                                         ('presets ', self.presets, fresh.presets, {}, {})):
            for word, names in (('added', [n for n in new if n not in old]), ('gone', [n for n in old if n not in new]),
                                ('changed', [n for n in new if n in old and (new[n] != old[n] or nks.get(n) != oks.get(n))])):
                if names:
                    lines.append(f'{head}{word}: {", ".join(names)}')
        return lines

    def reload_no(self, out, who, why):
        """A refused reload: nothing changed, every reason on stdout and in one log line."""
        self.log(f'reload by {who}: refused: ' + '; '.join(' '.join(w.split()) for w in why))
        if why == ['stopping']:
            return P.reply(out, 1, self.fail_text('stopping'))
        return P.reply(out, 1, self.fail_text('reload: nothing changed:\n' + '\n'.join(why)))
