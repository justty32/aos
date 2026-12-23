#!/usr/bin/env python3
# Unit tests for where spec_zh_call finds the live llm proxy; they call no model and need no running aos.
import os, subprocess, sys, tempfile, unittest
from unittest import mock
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import spec_zh_call as C  # noqa: E402


class LiveProxy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = tmp.name
        env = mock.patch.dict(os.environ, {'HOME': self.home, 'SPEC_ZH_SCRATCH': os.path.join(self.home, 'scratch')})
        env.start()
        self.addCleanup(env.stop)
        for name in ('SPEC_ZH_PROXY', 'SPEC_ZH_FROM', 'AOS_AGENT_SELF', 'AOS_HOME', 'AOS_SRV'):
            os.environ.pop(name, None)
        self.root = os.path.join(self.home, 'aos', 'run', 'root')
        os.makedirs(os.path.join(self.root, 'kernel'))

    def link(self, root=None, target=True):
        """Make <root>/kernel/srv/api-proxy, a relative link to a proc folder (not made when target is false)."""
        kernel = os.path.join(root or self.root, 'kernel')
        if target:
            os.makedirs(os.path.join(kernel, 'procs', 'px'))
        os.makedirs(os.path.join(kernel, 'srv'))
        path = os.path.join(kernel, 'srv', 'api-proxy')
        os.symlink('../procs/px', path)
        return path

    def call(self):
        """-> (the answer, the argv given to the one run)."""
        done = subprocess.CompletedProcess([], 0, stdout='{"text": "ok"}', stderr='')
        with mock.patch.object(C.subprocess, 'run', return_value=done) as run:
            got = C.call_proxy('sol', 'page')
        return got, run.call_args.args[0]

    def refused(self):
        """A call that fails without running anything -> the line."""
        with mock.patch.object(C.subprocess, 'run') as run, self.assertRaises(C.CallFailed) as got:
            C.call_proxy('sol', 'page')
        run.assert_not_called()
        return str(got.exception)

    def assert_line(self, said):
        path = os.path.join(self.root, 'kernel', 'srv', 'api-proxy')
        for part in (path, 'wf/tools/aos-srv check', 'aos req <its kernel> kernel srv <id> api-proxy', 'SPEC_ZH_PROXY'):
            self.assertIn(part, said)
        self.assertNotIn('\n', said)

    def test_link_is_passed_as_it_is(self):
        path = self.link()
        self.assertEqual(C.live_proxy(), path)
        self.assertEqual(self.call()[1][1:3], ['req', path])

    def test_run_itself_is_the_root(self):
        os.rmdir(os.path.join(self.root, 'kernel'))
        os.rmdir(self.root)
        path = self.link(os.path.dirname(self.root))
        self.assertEqual(C.live_proxy(), path)

    def test_missing_link(self):
        self.assert_line(self.refused())

    def test_dangling_link(self):
        self.link(target=False)
        self.assert_line(self.refused())

    def test_aos_srv_renames_the_folder(self):
        self.link()
        other = os.path.join(self.root, 'other', 'place')
        os.makedirs(other)
        os.symlink('../../kernel/procs/px', os.path.join(other, 'api-proxy'))
        os.environ['AOS_SRV'] = 'other/place'
        self.assertEqual(C.live_proxy(), os.path.join(other, 'api-proxy'))

    def test_bad_aos_srv(self):
        self.link()
        os.environ['AOS_SRV'] = '/abs'
        said = self.refused()
        self.assertIn('$AOS_SRV', said)
        self.assertNotIn('\n', said)

    def test_env_proxy_wins(self):
        self.link()
        os.environ['SPEC_ZH_PROXY'] = '/some/proxy'
        got, argv = self.call()
        self.assertEqual(got['text'], 'ok')
        self.assertEqual(argv[1:3], ['req', '/some/proxy'])

    def test_env_proxy_needs_no_link(self):
        os.environ['SPEC_ZH_PROXY'] = '/some/proxy'
        self.assertEqual(self.call()[1][1:3], ['req', '/some/proxy'])


if __name__ == '__main__':
    unittest.main()
