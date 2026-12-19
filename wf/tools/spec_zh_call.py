# Calls the Claude Code CLI on a small model to translate one page: builds the env, argv and cwd, runs it, parses the JSON answer.
"""The call runs outside the repo (so no CLAUDE.md is loaded), with AOS_* variables removed and a separate config dir."""
import json
import os
import subprocess

HERE = os.path.dirname(os.path.realpath(__file__))
SYSTEM = os.path.join(HERE, 'spec_zh_system.md')
TIMEOUT = 300


class CallFailed(Exception):
    """One try failed; the message is the reason."""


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


def call(model, message):
    """-> {'text', 'cost', 'in', 'cache', 'out'} for one answer; raises CallFailed with the reason."""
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
