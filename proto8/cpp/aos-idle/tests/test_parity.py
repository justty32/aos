# aos-idle parity (idle-polling cut 2, 11-25; plan 02 "對等驗證 一"): for each sample stack the gate's answer is the expected one, and
# whenever it says skip (10), the real Python round (aos-eca-turn --on-empty idle / agent-fsm idle.py) run on that same stack exits with
# its "nothing to do" code and changes no file outside a whitelist (the on_clock bookkeeping, the cell's env.json, the gate's own files).
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest

PROTO = Path(__file__).resolve().parents[3]
BIN = PROTO / 'bin'
GATE = BIN / 'aos-idle'
ENV = {k: v for k, v in os.environ.items() if not k.startswith('AOS_')}
ENV['PATH'] = str(BIN) + ':' + ENV['PATH']
WHITE = ('idle_gate.json', 'on_clock_next.json')
WHITE_TAIL = ('/on_clock.json', '/env.json', '/state.json')   # hookeds/<name>/on_clock.json and state.json of a handler cell; <cell>/env.json


def tree(root):
    out = {}
    for folder, dirs, files in os.walk(root):
        for f in files:
            p = Path(folder) / f
            rel = str(p.relative_to(root))
            if rel in WHITE or (rel.startswith(('hookeds/', 'claude/')) and rel.endswith(WHITE_TAIL)):
                continue
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        for d in dirs:
            out[str((Path(folder) / d).relative_to(root)) + '/'] = 'dir'
    return out


class Base(unittest.TestCase):
    KIND = None
    TEMPLATE = None

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='aos-idle-parity-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.defn = self.tmp / 'def'
        shutil.copytree(PROTO / 'templates' / 'agents' / self.TEMPLATE, self.defn, symlinks=True)
        self.stack, self.ws = self.tmp / 'stack', self.tmp / 'ws'
        self.stack.mkdir()
        self.ws.mkdir()
        self.clock = self.tmp / 'clock'
        self.clock.write_text('100\n')
        self.loop(1)
        self.env = dict(ENV, AOS_HOME=str(PROTO), AOS_STACK=str(self.stack), AOS_WS=str(self.ws), AOS_CD=str(self.defn),
                        AOS_CLOCK=str(self.clock), AOS_CLOCK_INTERVAL='1000')
        if self.KIND == 'fsm':
            (self.stack / 'stage.txt').write_text('idle\n')
        self.python()                       # first rounds of a fresh agent: on_clock hooks run once, queue made
        self.python()
        self.assertEqual(self.gate(), 0)    # first round of this loop run: run, and remember what it saw
        self.python()

    def loop(self, pid):
        (self.stack / 'state.json').write_text(json.dumps({'phase': 'waiting', 'pid': pid, 'started_at_ticks': 7, 'boot_id': 'b-1'}))

    def gate(self, *flags):
        p = subprocess.run([str(GATE), self.KIND, '--explain', *flags], env=self.env, capture_output=True, text=True, timeout=10)
        self.assertIn(p.returncode, (0, 10), p.stderr)
        self.why = p.stdout.strip()
        return p.returncode

    def python(self):
        if self.KIND == 'eca':
            argv = [str(BIN / 'aos-eca-turn'), '--on-empty', 'idle', '--on-busy', 'yield', str(self.defn)]
        else:
            argv = ['python3', str(PROTO / 'lib' / 'aos' / 'apps' / 'agent_fsm' / 'idle.py')]
        p = subprocess.run(argv, env=self.env, cwd=self.defn, capture_output=True, text=True, timeout=60)
        return p.returncode, p.stderr

    def skips_and_python_does_nothing(self):
        self.assertEqual(self.gate(), 10, self.why)
        before = tree(self.stack)
        code, err = self.python()
        self.assertEqual(code, 0 if self.KIND == 'eca' else 10, err)
        self.assertEqual(tree(self.stack), before, 'the gate skipped a round in which Python changed the stack')

    def runs(self, why=None):
        code = self.gate()
        self.assertEqual(code, 0, self.why)
        if why:
            self.assertIn(why, self.why)

    def letter(self, box, text='hello'):
        d = self.stack / 'queue' / box / ('%d.l1' % time.time_ns())
        d.mkdir(parents=True)
        (d / 'letter.json').write_text(json.dumps({'body': {'role': 'user', 'content': text}}))
        return d


class Common:
    def test_idle_skips(self):
        self.skips_and_python_does_nothing()
        self.skips_and_python_does_nothing()

    def test_letters_run(self):
        for box in ('new', 'cur'):
            with self.subTest(box=box):
                d = self.letter(box)
                self.runs('letters waiting')
                shutil.rmtree(d)

    def test_dot_names_do_not_count(self):
        (self.stack / 'queue' / 'new' / '.half').mkdir()
        self.skips_and_python_does_nothing()

    def test_queue_folder_missing_runs(self):
        shutil.rmtree(self.stack / 'queue' / 'cur')
        self.runs('queue/cur missing')

    def test_new_loop_run_runs(self):
        self.loop(2)
        self.runs('first round')

    def test_clock_due_runs(self):
        self.clock.write_text('100000\n')
        self.runs('on_clock hook due')

    def test_summary_missing_runs(self):
        (self.stack / 'on_clock_next.json').unlink()
        self.runs('no on_clock summary')

    def test_hook_list_changed_runs(self):
        (self.stack / 'hookeds.json').write_text('{}')      # what self_hook add writes first (the stack's own list)
        self.runs('hook list changed')
        self.python()
        self.skips_and_python_does_nothing()

    def test_history_changed_runs_once(self):
        with open(self.stack / 'history.jsonl', 'a') as f:
            f.write(json.dumps({'role': 'user', 'content': 'x'}) + '\n' + json.dumps({'role': 'assistant', 'content': 'y'}) + '\n')
        self.runs('files changed')
        self.python()
        self.skips_and_python_does_nothing()

    def test_goal_paused_runs_once_then_skips(self):
        (self.stack / 'goal.json').write_text(json.dumps({'objective': 'x', 'status': 'paused', 'updated_by': 'user'}))
        self.runs('files changed')
        self.python()
        self.skips_and_python_does_nothing()

    def test_max_skip_runs(self):
        time.sleep(0.05)
        self.assertEqual(self.gate('--max-skip-ms', '10'), 0)
        self.assertIn('max skip', self.why)
        self.assertEqual(self.gate('--max-skip-ms', '0'), 10)     # 0 = never forced

    def test_dry_run_always_runs_and_logs(self):
        self.env['AOS_IDLE_DRY'] = '1'
        self.assertEqual(self.gate(), 0)
        self.assertIn('would skip: nothing new', (self.stack / 'idle_gate.log').read_text())


class Eca(Base, Common):
    KIND, TEMPLATE = 'eca', 'eca-claude'

    def cool(self, seconds):
        until = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(time.time() + seconds))
        (self.stack / 'cooldown.json').write_text(json.dumps({'failures': 2, 'until': until, 'at': until, 'code': 'CliFailed',
                                                               'reason': 'x', 'dropped': 0}))

    def test_cooling_skips_even_with_letters(self):
        self.cool(600)
        self.letter('new')
        self.skips_and_python_does_nothing()                   # Python takes no letter while cooling either

    def test_cooldown_due_runs_once_then_skips(self):
        self.cool(-5)
        self.runs('files changed')
        self.python()
        self.skips_and_python_does_nothing()

    def test_bad_cooldown_is_no_cooldown(self):
        (self.stack / 'cooldown.json').write_text('{broken')
        self.skips_and_python_does_nothing()                   # Python reads a bad file as no cooldown too
        self.letter('new')
        self.runs('letters waiting')

    def test_retry_file_runs(self):
        (self.stack / 'retry.json').write_text('{}')
        self.runs()


class Fsm(Base, Common):
    KIND, TEMPLATE = 'fsm', 'agent-fsm'

    def test_other_stage_runs(self):
        for stage in ('think', 'wait', 'act', ''):
            with self.subTest(stage=stage):
                (self.stack / 'stage.txt').write_text(stage + '\n')
                self.runs('stage is')
        (self.stack / 'stage.txt').unlink()
        self.runs('stage is unknown')

    def test_compact_file_runs(self):
        (self.stack / 'compact.json').write_text(json.dumps({'phase': 'idle'}))
        self.runs('files changed')

    def test_slash_letters_run(self):
        for text in ('/status', '/clear', '/compact', '/usage', '/exit'):
            with self.subTest(text=text):
                d = self.letter('new', text)
                self.runs('letters waiting')
                shutil.rmtree(d)

    def test_other_idle_stage_name(self):
        (self.stack / 'stage.txt').write_text('rest\n')
        self.assertEqual(self.gate(), 0)                        # not the idle stage by the default name
        self.assertEqual(self.gate('--idle', 'rest'), 10)       # the idle stage under another name, nothing else changed


if __name__ == '__main__':
    unittest.main()
