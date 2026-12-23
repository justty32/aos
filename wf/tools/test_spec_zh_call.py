#!/usr/bin/env python3
# Unit tests for where spec_zh_call finds the live llm proxy; they call no model and need no running aos.
import os, subprocess, sys, tempfile, unittest
from unittest import mock
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import spec_zh_call as C  # noqa: E402

NEW = ('llms', 'kernel', 'procs', 'api-proxy')
OLD = ('llm-proxy',)


class LiveProxy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = tmp.name
        env = mock.patch.dict(os.environ, {'HOME': self.home, 'SPEC_ZH_SCRATCH': os.path.join(self.home, 'scratch')})
        env.start()
        self.addCleanup(env.stop)
        for name in ('SPEC_ZH_PROXY', 'SPEC_ZH_FROM', 'AOS_AGENT_SELF', 'AOS_HOME'):
            os.environ.pop(name, None)
        self.root = os.path.join(self.home, 'aos', 'run', 'root')
        os.makedirs(os.path.join(self.root, 'kernel'))

    def make(self, rel, root=None):
        path = os.path.join(root or self.root, 'kernel', 'procs', *rel)
        os.makedirs(path)
        return path

    def test_only_new(self):
        new = self.make(NEW)
        self.assertEqual(C.live_proxy(), new)

    def test_only_old(self):
        old = self.make(OLD)
        self.assertEqual(C.live_proxy(), old)

    def test_both_takes_new(self):
        new = self.make(NEW)
        self.make(OLD)
        self.assertEqual(C.live_proxy(), new)

    def test_neither_names_both(self):
        with self.assertRaises(C.CallFailed) as got:
            C.live_proxy()
        said = str(got.exception)
        procs = os.path.join(self.root, 'kernel', 'procs')
        for part in (os.path.join(procs, *NEW), os.path.join(procs, *OLD), 'SPEC_ZH_PROXY'):
            self.assertIn(part, said)
        self.assertNotIn('\n', said)

    def test_run_itself_is_the_root(self):
        os.rmdir(os.path.join(self.root, 'kernel'))
        os.rmdir(self.root)
        run = os.path.dirname(self.root)
        new = self.make(NEW, run)
        self.assertEqual(C.live_proxy(), new)

    def test_neither_fails_the_call_without_running(self):
        with mock.patch.object(C.subprocess, 'run') as run, self.assertRaises(C.CallFailed):
            C.call_proxy('sol', 'page')
        run.assert_not_called()

    def test_env_proxy_wins(self):
        self.make(NEW)
        os.environ['SPEC_ZH_PROXY'] = '/some/proxy'
        done = subprocess.CompletedProcess([], 0, stdout='{"text": "ok"}', stderr='')
        with mock.patch.object(C.subprocess, 'run', return_value=done) as run:
            self.assertEqual(C.call_proxy('sol', 'page')['text'], 'ok')
        self.assertEqual(run.call_args.args[0][1:3], ['req', '/some/proxy'])


if __name__ == '__main__':
    unittest.main()
