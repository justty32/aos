# agentsave.py: what a running agent keeps across a restart, PROC/agent/save.json: written after each change, read at start.
# A mixin of agent.Agent ("Carry on from the instance" and "Stopped rounds and answers are saved too" in aos-spec/agent).
# What the source gives is read first (apply_source); what is kept here wins over it on a start.
import json
import os
import re

import agentround
import aos_lib as L
from agent_state import yield_note
from agentbase import log, no_lone_surrogate, write_file
from aos_time import utc_iso


def kept_paths(d, f):
    """A copy of the saved dict d with the paths it keeps run through f (L.home_fold to write, L.home_unfold to read;
    "Kept paths" in aos-spec/proc/portable): the llm's program, each tool, each hook's target, cwd_set. Anything of an
    odd shape is left as it is, and d and what it holds are not changed (the agent is using them)."""
    if not isinstance(d, dict):
        return d
    d = dict(d)
    if isinstance(d.get('llm'), list) and d['llm'] and isinstance(d['llm'][0], str):
        d['llm'] = [f(d['llm'][0])] + d['llm'][1:]
    if isinstance(d.get('tools'), dict):
        d['tools'] = {k: f(v) if isinstance(v, str) else [f(v[0])] + v[1:] if isinstance(v, list) and v and isinstance(v[0], str) else v
                      for k, v in d['tools'].items()}      # a tool is a path, or [path, argv...]
    if isinstance(d.get('hooks'), dict):
        d['hooks'] = {ev: {n: dict(h, target=f(h['target'])) if isinstance(h, dict) and isinstance(h.get('target'), str) else h
                           for n, h in hs.items()} if isinstance(hs, dict) else hs for ev, hs in d['hooks'].items()}
    if isinstance(d.get('original'), dict):      # the base of the items: the same paths ("Items and the base" in aos-spec/proc/updatable)
        d['original'] = kept_paths(d['original'], f)
    if isinstance(d.get('cwd_set'), str):
        d['cwd_set'] = f(d['cwd_set'])
    return d


class Unreadable(Exception):
    """save.json is there and cannot be read: the agent does not start, the file is left as it is."""


class SaveMixin:
    """save, restore, and how a stopped round is written into save.json and read back."""

    # ----- kept across a restart (kernel start / wake, "Carry on from the instance" in aos-spec/agent): PROC/agent/save.json -----
    # the body's; Agent.SAVED puts the plugs' in (PLUG 'saved': goal after hooks, mail after usage), the same order as before
    SAVED = ('n', 'llm', 'llm_timeout', 'system', 'history', 'tools', 'descs', 'hooks', 'cwd_set', 'usage', 'original', 'forked')
    forked = None
    save_n = save_done = save_bad = 0      # snapshots taken; the newest written (an older one never overwrites a newer: two threads save); the newest that could not be
    unsaved = None      # None, or (reason, since): save.json is behind memory; since = the first failed try in a row
    unsaved_timers = None      # the same said of the timers' list (a line, from the timer proc), or None
    save_said = None    # what the log was last told: None, or (reason, the agent is ending)
    status_behind = False     # PROC/agent/status or PROC/state could not be written (agent_state.write_status): the next save tries it again

    def group_out(self, g, where):
        """A stopped round for save.json: its history entries by their place in the history (they are the same objects)."""
        at = {id(e): i for i, e in enumerate(self.history)}
        return {'ids': list(g['ids']), 'added': [at[id(e)] for e in g['added'] if id(e) in at],
                'entries': {i: at[id(e)] for i, e in g['entries'].items() if id(e) in at},
                'reason': g.get('reason', ''), 'seq': g.get('seq', 0), 'where': where,
                **({'yielded': yield_note(g)} if yield_note(g) else {}),     # it gave way to a person at the screen
                **({'escaped': True} if g.get('escaped') else {}),     # its hold has no quiet release
                **({'wake': g['wake']} if g.get('wake') and g is self.stalled else {}),     # it goes on by itself then (agentreset)
                **({'cut': g['cut']} if g.get('cut') else {})}      # it was cut off by the time limit (aos-spec/agent/timeout)

    def group_in(self, d):
        h = self.history
        ok = lambda i: isinstance(i, int) and 0 <= i < len(h)
        y = d.get('yielded')
        y = y if isinstance(y, dict) and all(isinstance(y.get(k), (int, float)) for k in ('at', 'ran')) else None
        return {'ids': list(d.get('ids') or []), 'added': [h[i] for i in d.get('added') or [] if ok(i)],
                'entries': {k: h[i] for k, i in (d.get('entries') or {}).items() if ok(i)},
                'reason': d.get('reason', ''), 'seq': d.get('seq', 0),
                **({'yielded': y} if y else {}),
                **({'escaped': True} if d.get('escaped') is True else {}),
                **({'wake': d['wake']} if isinstance(d.get('wake'), (int, float)) and d['wake'] > 0 else {}),
                **({'cut': d['cut']} if isinstance(d.get('cut'), (int, float)) and d['cut'] > 0 else {})}

    def save(self):
        """Write save.json. -> None when this state (or a newer one) is on disk, else why not. Never raises OSError: a running agent
        goes on from memory, says it once in status and log, and tries again at each save ("When the instance cannot be saved" in aos-spec/agent)."""
        if not self.proc:
            return None
        with self.cv:
            self.media_gc()      # "Copied images live in the instance" in aos-spec/agent/image: a picture no message points to goes (under the lock the snapshot is taken in)
            d = {k: getattr(self, k) for k in self.SAVED}
            if self.forked is None:
                d.pop('forked', None)
            # "Stopped rounds and answers are saved too" in aos-spec/agent: the stopped rounds go with the ids; ones put back by ctl retry but not run yet go back
            # where they came from; who was answered what (so listen <id> still works after a restart)
            gs = ([self.group_out(self.stalled, 'stalled')] if self.stalled else []) + \
                 [self.group_out(g, 'parked') for g in self.parked] + \
                 [self.group_out(g, g.get('kind', 'stalled')) for g in self.retryq]
            if self.round is not None:      # the round running now too (kill -9 gives finish() no chance)
                r = self.round
                kind = 'yielded' if r.get('yield') or r.get('kind') == 'yielded' else 'parked' if r.get('kind') == 'parked' else 'stalled'
                gs.append({**self.group_out(r, 'running'), 'kind': kind})
            d.update(groups=gs, inbox=[dict(m) for m in self.inbox], known=sorted(self.known), answers={k: list(v) for k, v in self.answers.items()}, heard=sorted(self.heard))
            d = kept_paths(d, L.home_fold)      # the paths kept as $AOS_HOME/<rest> when under it; memory keeps the real ones
            d = re.sub(r'[\ud800-\udfff]', '\ufffd', json.dumps(d, ensure_ascii=False))      # a lone surrogate as U+FFFD, so it is written
            self.save_n += 1
            n = self.save_n
        path, why = os.path.join(self.proc, 'agent', 'save.json'), None
        with self.save_lock:
            before = self.unsaved and self.unsaved[0]
            if n > self.save_done:      # else a newer snapshot is on disk already: an older one is never written over it
                try:
                    write_file(path, d)
                except OSError as e:
                    why = e.strerror or str(e)
                    self.save_bad = max(self.save_bad, n)
                    self.unsaved = (why, self.unsaved[1] if self.unsaved else utc_iso())
                else:
                    self.save_done = n
                    if n > self.save_bad:      # no newer state is waiting to be written
                        self.unsaved = None
            self.save_log(path)
            changed = before != (self.unsaved and self.unsaved[0])
        if changed or self.status_behind:      # outside save_lock: update_state takes cv
            self.update_state()
        return why

    def save_log(self, path):
        """(with save_lock held) One log line when what is to be said about save.json changes, never one a try."""
        key = None if self.unsaved is None else (self.unsaved[0], self.down)
        if key == self.save_said:
            return
        self.save_said = key
        if key is None:
            log(f'{path} is written again')
        elif self.down:
            log(f'{path} cannot be written ({key[0]}): what changed since {self.unsaved[1]} is lost')
        else:
            log(f'{path} cannot be written ({key[0]}): going on from memory; tried again at each save')

    def unsaved_lines(self):
        """The warning lines of status while save.json, or the timers' list, is behind memory."""
        lines, u = [], self.unsaved
        if u is not None:
            lines.append(f'warning: {os.path.join(self.proc, "agent", "save.json")} cannot be written ({u[0]}): what changed since {u[1]} is in memory '
                         'only, and lost if the agent ends before a save works (tried again at each save)')
        return lines + ([f'warning: {self.unsaved_timers}'] if self.unsaved_timers else [])

    def restore(self):
        """After apply_source: what the agent had when it stopped wins over the source's defaults. False = nothing
        kept (no file) (then it starts from its source: started's "init" is true, "started" in aos-spec/agent/hook)."""
        p = os.path.join(self.proc, 'agent', 'save.json')
        try:
            with open(p, encoding='utf-8') as fh:
                d = no_lone_surrogate(json.load(fh), fh.name)      # one kept from before: U+FFFD, so the agent starts
        except FileNotFoundError:
            return False      # nothing kept
        except (OSError, ValueError, RecursionError) as e:      # "Carrying on after a new install" in aos-spec/proc/updatable: not "nothing kept", never written over
            raise Unreadable(f'{p}: cannot be read ({e}); fix or remove it and start again') from None
        if not isinstance(d, dict):
            raise Unreadable(f'{p}: not a JSON object; fix or remove it and start again')
        d = kept_paths(d, L.home_unfold)      # L.HomeUnset is not caught above: the agent does not start and save.json is left as it is
        with self.cv:
            for k in self.SAVED:
                if k in d:
                    setattr(self, k, d[k])
            self.known = set(d.get('known') or [])
            self.answers = {k: tuple(v) for k, v in (d.get('answers') or {}).items()}
            # A save from before heard marks counts every reply as heard.
            self.heard = set(d['heard']) if 'heard' in d else set(self.answers)
            back = []      # the rounds that gave way ("yielded"): into retryq again, in their order; the one running then goes first
            for gd in d.get('groups') or []:
                g = self.group_in(gd)
                if not g['ids']:
                    continue
                self.seq = max(self.seq, g['seq'])
                running = gd.get('where') == 'running'
                if gd.get('where') == 'yielded' or running and gd.get('kind') == 'yielded':
                    g['kind'], g['reason'] = 'yielded', agentround.CUT_OFF if running else g['reason'] or agentround.GAVE_WAY
                    back.insert(0 if running else len(back), g)
                elif running:
                    # "Cut off" in aos-spec/agent: the round running when it was cut off (kill -9): as if it had stopped normally
                    # at its last save -- it waits for the next message (a parked one run again is parked again)
                    g['reason'] = agentround.CUT_OFF
                    self.keep_group(g, 'parked' if gd.get('kind') == 'parked' else 'stalled')
                    log(f'the round {" ".join(g["ids"])} was running when the agent was cut off: it waits '
                        f'({"parked" if gd.get("kind") == "parked" else "for the next message"})')
                elif gd.get('where') == 'parked':
                    self.parked.append(g)
                else:
                    self.merge_stalled(g)
            if back:      # the loop waits until the plug has looked at the screen (it sets held to None or keeps holding)
                self.retryq[:0] = back
                self.held = {'start': True}
            # "Cut off" in aos-spec/agent/main/restart: the messages taken but not yet in a round when it was cut off go as a normal
            # stop sends them (agentround: one round that did not go through, along with the next message)
            ib = [m for m in d.get('inbox') or [] if isinstance(m, dict) and isinstance(m.get('id'), str) and isinstance(m.get('text'), str)]
            if ib:
                g = {'ids': [], 'added': [], 'entries': {}, 'reason': agentround.CUT_OFF}
                for m in ib:
                    self.take(g, m)
                    g['ids'].append(m['id'])
                if back:      # behind a round that gave way: they run by themselves after it (as at the end of agentround.loop)
                    self.retryq.append(dict(g, kind='yielded'))
                else:
                    self.merge_stalled(g)
        return True
