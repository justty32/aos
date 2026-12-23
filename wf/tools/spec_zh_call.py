# Calls a model to translate one page: sol/sol-high via the live llm proxy, haiku/sonnet via the Claude Code CLI, or (--via) the fsm agent spec-translator.
"""The call runs outside the repo (so no CLAUDE.md is loaded), with AOS_* variables removed and a separate config dir."""
import importlib.util
import json
import os
import subprocess

import spec_zh_agent as zagent

HERE = os.path.dirname(os.path.realpath(__file__))
SYSTEM = os.path.join(HERE, 'spec_zh_system.md')
TIMEOUT = 300
PROXY_MODELS = {'sol': 'low', 'sol-high': 'high'}   # model name -> default effort; the others go to the claude CLI
EFFORT = None   # set by the --effort flag
VIA = None      # set by the --via flag: the root of the fsm agent spec-translator, which then gets every page


def load_srv():
    """-> proto9/lib/base/aos_srv.py of the repo this file stands in, loaded by path."""
    path = os.path.join(HERE, '..', '..', 'proto9', 'lib', 'base', 'aos_srv.py')
    spec = importlib.util.spec_from_file_location('aos_srv', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


aos_srv = load_srv()


class CallFailed(Exception):
    """One try failed; the message is the reason."""


def add_usage(a, b):
    """-> the sum, or None if either value is unknown."""
    return None if a is None or b is None else a + b


def format_cost(cost):
    return 'cost unknown' if cost is None else f'${cost:.4f}'


def format_tokens(got):
    def count(n):
        return 'unknown' if n is None else str(n)

    inp = count(got['in'])
    if got['in'] is not None or got['cache'] is not None:
        inp += f'+{count(got["cache"])}c'
    return f'in {inp} out {count(got["out"])}'


def scratch_dir():
    """-> the scratch folder, created."""
    path = os.environ.get('SPEC_ZH_SCRATCH') or os.path.expanduser('~/aos/scratch/spec-zh-tool/')
    os.makedirs(path, exist_ok=True)
    return path


def make_env():
    """-> a copy of the environment without AOS_* variables, pointing the CLI at the alternate config dir."""
    env = {k: v for k, v in os.environ.items() if not k.startswith('AOS_')}
    env['CLAUDE_CONFIG_DIR'] = os.environ.get('SPEC_ZH_CLAUDE_CONFIG_DIR') or os.path.expanduser('~/.claude-alt')
    return env


def make_argv(model):
    """-> the argv of the claude call."""
    return ['claude', '-p', '--model', model, '--tools', '', '--strict-mcp-config', '--disable-slash-commands',
            '--no-session-persistence', '--system-prompt-file', SYSTEM, '--output-format', 'json']


def run_root():
    """-> the live tree root on either machine."""
    run = os.path.expanduser('~/aos/run')
    root = os.path.join(run, 'root')
    return root if os.path.isdir(os.path.join(root, 'kernel')) else run


def live_proxy():
    """-> the live tree's fixed link to the llm proxy (the link's own path; kernel/srv unless $AOS_SRV); raises CallFailed if no folder."""
    try:
        link = aos_srv.link(run_root(), 'api-proxy')
    except ValueError as e:
        raise CallFailed(f'no live llm proxy: {e}') from None
    if os.path.isdir(link):
        return link
    raise CallFailed(f"no live llm proxy at {link}: it is down (see `wf/tools/aos-srv check`) or has no role yet"
                     ' (`aos req <its kernel> kernel srv <id> api-proxy`); or set SPEC_ZH_PROXY to name another')


def call_proxy(model, message):
    """-> the answer dict of one `llm call` on the live llm proxy (cost unknown); raises CallFailed."""
    aos = os.path.join(os.environ.get('AOS_HOME') or os.path.expanduser('~/aos/home'), 'bin', 'aos')
    proxy = os.environ.get('SPEC_ZH_PROXY')      # otherwise the live tree's fixed link
    frm = os.environ.get('SPEC_ZH_FROM') or os.environ.get('AOS_AGENT_SELF')      # otherwise repo-aos's main under the live tree
    if not proxy or not frm:
        procs = os.path.join(run_root(), 'kernel', 'procs')
        proxy = proxy or live_proxy()
        frm = frm or os.path.join(procs, 'repo-aos', 'kernel', 'procs', 'main')
    argv = [aos, 'req', proxy, 'llm', 'call', '--model', model.split('-')[0],
            '--effort', EFFORT or PROXY_MODELS[model], '--from', frm]
    with open(SYSTEM, encoding='utf-8') as f:
        body = json.dumps({'system': f.read(), 'history': [{'role': 'user', 'text': message}]})
    try:
        p = subprocess.run(argv, input=body, capture_output=True, text=True, timeout=TIMEOUT, cwd=scratch_dir())
    except subprocess.TimeoutExpired:
        raise CallFailed(f'timeout after {TIMEOUT} s') from None
    except OSError as e:
        raise CallFailed(f'cannot run aos req: {e.strerror}') from e
    if p.returncode != 0:
        raise CallFailed(f'llm call exit {p.returncode}: {(p.stderr or p.stdout).strip()[:200]}')
    try:
        data = json.loads(p.stdout)
        usage = data.get('usage') or {}
        return {'text': data['text'], 'cost': None, 'in': usage.get('in'),
                'cache': usage.get('cache_read', usage.get('cached')), 'out': usage.get('out')}
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise CallFailed(f'cannot read the JSON answer: {e}') from e


def call(model, message):
    """-> {'text', 'cost', 'in', 'cache', 'out'} for one answer; None means unknown usage. Raises CallFailed."""
    if VIA:
        with open(SYSTEM, encoding='utf-8') as f:
            return zagent.call(VIA, f.read(), message, TIMEOUT, CallFailed)
    if model in PROXY_MODELS:
        return call_proxy(model, message)
    try:
        p = subprocess.run(make_argv(model), input=message, capture_output=True, text=True, timeout=TIMEOUT,
                           cwd=scratch_dir(), env=make_env())
    except subprocess.TimeoutExpired:
        raise CallFailed(f'timeout after {TIMEOUT} s') from None
    except OSError as e:
        raise CallFailed(f'cannot run claude: {e.strerror}') from e
    if p.returncode != 0:
        raise CallFailed(f'claude exit {p.returncode}: {(p.stderr or p.stdout).strip()[:200]}')
    try:
        data = json.loads(p.stdout)
        usage = data.get('usage') or {}
        got = {'text': data['result'], 'cost': float(data.get('total_cost_usd') or 0),
               'in': usage.get('input_tokens', 0),
               'cache': usage.get('cache_creation_input_tokens', 0) + usage.get('cache_read_input_tokens', 0),
               'out': usage.get('output_tokens', 0)}
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise CallFailed(f'cannot read the JSON answer: {e}') from e
    if data.get('is_error'):
        raise CallFailed(f'claude answered is_error: {str(got["text"])[:200]}')
    return got
