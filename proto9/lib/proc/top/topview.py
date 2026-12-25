# topview.py: aos-top --live's views of the records of use (topuse.py), by resource, agent or kernel, and the views saved under a name.
"""A mixin of toplive.View. A line is a dict: key (what the cursor keeps to), indent, cells (texts for FIELDS), used and max (for the bar), bold."""
import curses
import os
import time

import topuse
from topfmt import age, fit, load, size

FIELDS = (('used', 'USED', 5, True), ('max', 'MAX', 5, True), ('state', 'STATE', 7, False), ('for', 'FOR', 5, True), ('note', 'NOTE', 10, False))


def amount(n, unit):
    if n is None:
        return '-'
    return size(n, 1024) if unit == 'B' else size(n) if unit == 'tok' or n >= 10000 else f'{n:g}'


class Records:
    def short(self, who):
        """A proc by its id, with the ids above it while another has the same end; a name that is no proc of this tree as it was given."""
        if who == self.kernel:
            return os.path.basename(who)
        if who not in self.names:
            return who if len(who) < 20 else '..' + who[-18:]
        parts = self.names[who].split('/')
        for n in range(1, len(parts) + 1):
            end = '/'.join(parts[-n:])
            if sum(('/' + x).endswith('/' + end) for x in self.names.values()) == 1:
                return end
        return self.names[who]

    def visible(self, who):
        """Is who in the subtrees to see? A name that is no proc of this tree always is."""
        rel = self.names.get(who)
        if rel is None:
            return True
        if self.under:
            return any(u in rel.split('/') or (rel + '/').startswith(u + '/') for u in self.under)
        return not any((rel + '/').startswith(h + '/') for h in self.hidden)

    def record_lines(self):
        """The lines of the view, filtered by the ticks, the text and Busy only."""
        rows = {r['path']: r for r in self.rows}
        real = {os.path.realpath(p): p for p in rows}
        self.names = {p: self.rel(r) for p, r in rows.items()}
        records = [{**r, 'who': real.get(os.path.realpath(r['who']), r['who']) if r['who'].startswith('/') else r['who']} for r in self.records if r['src'] in self.uses]
        with_now = {r['who'] for r in records if r['src'] in topuse.NOW}
        records = [r for r in records if self.visible(r['who'])]
        text = self.text.lower()
        # a kernel that was not heard is first in each view: what it would have told is missing below
        out = [{'key': r['path'], 'path': os.path.dirname(os.path.dirname(os.path.dirname(r['path']))), 'name': '!', 'sum': r['hole'], 'part': None, 'hole': True}
               for r in self.rows if r.get('hole') and self.visible(r['path']) and text in r['hole'].lower()]
        if self.by == 'agent':      # an agent that is busy is there even when no source knows what it uses
            order = [p for p, r in rows.items() if 'agent' in r['kinds'] and (r['busy'] or p in with_now)]
            by_who = dict(topuse.group(records, 'agent'))
            groups = [(p, by_who.get(p, [])) for p in order if self.visible(p) and (rows[p]['busy'] or not self.busy_only)]
        else:
            groups = topuse.group(records, self.by)
            if self.by == 'kernel':
                order = list(rows)
                groups = sorted((g for g in groups if g[0] in rows), key=lambda g: order.index(g[0]))
        for head, items in groups:
            if self.by == 'resource':
                most = head['max'] if head['max'] is not None else head['warn']
                total = '' if head['used'] is None else amount(head['used'], head['unit']) + (f' of {amount(most, head["unit"])}' if most is not None else '')
                line = {'key': head['what'], 'name': head['what'], 'sum': ', '.join(x for x in (total, head['state'], head['note']) if x),
                        'part': head['used'] / most if most and head['used'] is not None else None}
                items = sorted(items, key=lambda r: (r['state'] == 'waiting', -(r['used'] or 0) if r['src'] in ('day', 'box') else r['since'] or 0))
                named = [{'key': (head['what'], r['who'], n), 'path': r['who'], 'name': self.short(r['who']), **self.cells(r, r['what'] if r['src'] == 'tool' else '-')} for n, r in enumerate(items)]
            else:
                row = rows.get(head)
                line = {'key': head, 'path': head, 'name': self.short(head), 'sum': '', 'part': None}
                if row:
                    use = row['all'] if self.by == 'kernel' else row
                    doing = f"{'busy' if row['busy'] else row.get('agent')} {self.cell(row, 'for')}"
                    if self.by == 'kernel':
                        doing = f"{use['busy']} of {use['agents']}{'+' * ('agents' in use['short'])} busy"
                    line.update(sum='{}, CPU {}, {}'.format(doing, *load(use)), busy=row['busy'])
                named = [{'key': (head, r['what'], n), 'path': head, 'name': r['what'], **self.cells(r, r['note'])} for n, r in enumerate(items)]
            if text:
                named = [x for x in named if text in ' '.join((x['name'], str(x['path']), *x['cells'].values())).lower()]
                if not named and text not in line['name'].lower():
                    continue
            out += [line, *named]
        return out

    def cells(self, r, tool):
        """The texts of a record for FIELDS. One that has no number says there what is used (tool), over both places."""
        most = r['max'] if r['max'] is not None else r['warn']
        cells = {'state': r['state'] if self.by != 'kernel' else f"by {r['n']}", 'for': age(time.time() - r['since']) if r['since'] else '-', 'note': r['note'] if self.by != 'kernel' else ''}
        if r['used'] is None:
            return {'cells': {**cells, 'tool': tool if self.by == 'resource' else ''}, 'part': None}
        cells.update(used=amount(r['used'], r['unit']), max='-' if most is None else amount(most, r['unit']))
        return {'cells': cells, 'part': r['used'] / most if most else None}

    def draw_records(self, y, rows, cols):
        """The table from line y on; -> what the cursor's line is about, for the line below the table."""
        lines = self.record_lines()
        fields = list(FIELDS)
        while len(fields) > 2 and 14 + sum(f[2] + 1 for f in fields) > cols:
            fields.pop()
        most = max([15] + [len(x['name']) + 2 for x in lines if 'cells' in x])
        room = cols - sum(f[2] + 1 for f in fields)
        name = max(4, min(most, room))
        more = room - name if fields[-1][0] == 'note' else 0
        self.put(y, 0, fit({'resource': 'RESOURCE / who', 'agent': 'AGENT / what', 'kernel': 'KERNEL / what'}[self.by], name), curses.color_pair(6))
        x = name + 1
        for key, title, width, right in fields:
            self.put(y, x, fit(title, width + (more if key == 'note' else 0), right), curses.color_pair(6))
            x += width + 1
        body = max(1, rows - y - 3)
        keys = [str(x['key']) for x in lines]
        at = keys.index(self.at) if self.at in keys else min(self.index, max(0, len(keys) - 1))
        self.index, self.at, self.body, self.shown = at, keys[at] if keys else None, body, lines
        self.first = max(0, min(max(min(self.first, at), at - body + 1), len(keys) - body))
        for n, line in enumerate(lines[self.first:self.first + body], self.first):
            row = y + 1 + n - self.first
            here = curses.color_pair(7) if n == at else 0
            part = line['part']
            tint = curses.color_pair(3 if part and part >= 1 else 4 if part and part >= .8 else 1)
            if here:
                self.put(row, 0, '', here)
            if 'sum' in line:      # a heading: its name, then the whole of it
                bar = '' if part is None else '[' + ('|' * round(min(1, part) * 10)).ljust(10) + '] '
                self.put(row, 0, line['name'], here or curses.A_BOLD | curses.color_pair(3 if line.get('hole') else 1 if self.by == 'agent' and line.get('busy') else 5))
                x = 2 if line.get('hole') else max(name + 1, len(line['name']) + 2)
                self.put(row, x, bar, here or tint)
                self.put(row, x + len(bar), line['sum'], here or curses.A_BOLD)
                continue
            self.put(row, 2, line['name'], here, name - 2)
            x = name + 1
            if 'tool' in line['cells']:
                self.put(row, x, line['cells']['tool'], here or curses.color_pair(1), 11)
            for key, _, width, right in fields:
                text = line['cells'].get(key, '')
                attr = here or (tint if key == 'used' and part is not None else curses.color_pair(4) if text == 'waiting' else curses.A_DIM if text == '-' else 0)
                if text:
                    self.put(row, x, fit(text, width + (more if key == 'note' else 0), right), attr, width + more)
                x += width + 1
        if not lines:
            self.put(y + 1, 2, 'Nothing now.' if self.got else '', curses.A_DIM)
        here = lines[at] if lines else {}
        return ' '.join(str(x) for x in (here.get('path') or here.get('name'), here.get('cells', {}).get('note')) if x)
