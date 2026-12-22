#!/usr/bin/env python3
# aos_shell: the interactive mode of a bare `aos` on a terminal: enter() execs a child zsh that then sources aos-shell.zsh.
# The child reads the user's own zsh setup first (through a temporary ZDOTDIR that removes itself).
import os, shlex, shutil, sys, tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
AOS = os.path.join(HERE, 'aos')
SHELL_ZSH = os.path.join(HERE, 'aos-shell.zsh')


def _zshenv(tmp, orig, global_compinit):
    """The temporary .zshenv: put the user's ZDOTDIR back, read their .zshenv, remember what it left, point ZDOTDIR at us
    again (or zsh would read their .zshrc and skip ours)."""
    lines = [f'typeset -g _aos_tmp={shlex.quote(tmp)}',
             'unset ZDOTDIR' if orig is None else f'export ZDOTDIR={shlex.quote(orig)}']
    lines += [
        '[[ -r ${ZDOTDIR:-$HOME}/.zshenv ]] && source ${ZDOTDIR:-$HOME}/.zshenv',
        'if (( ${+ZDOTDIR} )); then typeset -g _aos_real=$ZDOTDIR; [[ ${(t)ZDOTDIR} == *export* ]] && typeset -g _aos_realx=1; fi',
        'ZDOTDIR=$_aos_tmp',
    ]
    if global_compinit:     # Ubuntu's /etc/zsh/zshrc runs compinit before our .zshrc: its dump would land in the temp folder
        lines.append('[[ -z ${skip_global_compinit-} ]] && { typeset -g _aos_gci=1; skip_global_compinit=1 }')
    return '\n'.join(lines) + '\n'


def _zshrc():
    return '\n'.join([
        'if (( ${+_aos_real} )); then ZDOTDIR=$_aos_real; (( ${+_aos_realx} )) && export ZDOTDIR; else unset ZDOTDIR; fi',
        'command rm -rf -- $_aos_tmp',      # gone before anything of the user's runs (even an "exec tmux" in their .zshrc)
        '(( ${+_aos_gci} )) && { unset skip_global_compinit _aos_gci; autoload -Uz compinit && compinit }',
        '[[ -r ${ZDOTDIR:-$HOME}/.zshrc ]] && source ${ZDOTDIR:-$HOME}/.zshrc',
        f'typeset -g _aos_bin={shlex.quote(AOS)}',
        f'source {shlex.quote(SHELL_ZSH)}',
        'unset _aos_tmp _aos_real _aos_realx',
    ]) + '\n'


def enter():
    """A bare aos on a terminal: exec `zsh -i` with a temporary ZDOTDIR. Never returns (exit 127 without zsh)."""
    zsh = shutil.which('zsh')
    if not zsh:
        sys.stderr.write('aos: zsh not found (the interactive mode needs zsh; "aos SUBCOMMAND ..." works without it)\n')
        sys.exit(127)
    try:
        gci = 'skip_global_compinit' in open('/etc/zsh/zshrc', encoding='utf-8', errors='replace').read()
    except OSError:
        gci = False
    tmp = tempfile.mkdtemp(prefix='aos-zsh-')
    try:
        with open(os.path.join(tmp, '.zshenv'), 'w', encoding='utf-8') as f:
            f.write(_zshenv(tmp, os.environ.get('ZDOTDIR'), gci))
        with open(os.path.join(tmp, '.zshrc'), 'w', encoding='utf-8') as f:
            f.write(_zshrc())
        env = dict(os.environ, ZDOTDIR=tmp)
        sys.stdout.flush()
        os.execve(zsh, ['zsh', '-i'], env)
    except OSError as e:
        shutil.rmtree(tmp, ignore_errors=True)
        sys.stderr.write(f'aos: cannot start zsh: {e}\n')
        sys.exit(126)


# ----- what can come next -----
