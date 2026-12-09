# aoscall-shell.zsh: sourced by the zsh that a bare `aoscall` starts (after the user's own .zshrc) -- "[aos <dir>]" on the prompt, a word zsh does not know goes to `aoscall $PWD ...` when $PWD's aos side has it (else to the user's own command_not_found_handler), Tab offers $PWD's aos entries and what follows them; AOS_CALL_PREFER=target lets $PWD's entries win over real commands of the same name (default: command).
# Needs $_aos_call (the aoscall program) and $_aos_py (python + aoscallsh.py), set by the temporary .zshrc that sources this.
autoload -Uz add-zsh-hook
typeset -g _aos_mode= _aos_pfx='%F{cyan}[aos %2~]%f '
typeset -ga _aos_fns; typeset -gA _aos_savef _aos_savea _aos_wc; typeset -gi _aos_in=0

# A bare aoscall in here does not nest (two prefixes, two handlers, two exits): it says so.
aoscall() {
  if (( $# == 0 )) && [[ -t 0 && -t 1 ]]; then
    print -r -- 'aoscall: already inside (the target is the current folder; exit or Ctrl-D leaves)'; return 0
  fi
  "$_aos_call" "$@"
}

# Wrap whatever command_not_found_handler is there (the user's, Ubuntu's command-not-found); checked at every prompt, so
# one defined later by a plugin is wrapped too.
_aos_wrap_cnf() {
  [[ $functions[command_not_found_handler] == *_aos_py* ]] && return
  (( $+functions[command_not_found_handler] )) && functions -c command_not_found_handler _aos_orig_cnf
  command_not_found_handler() {
    if (( _aos_in )); then print -u2 -r -- "zsh: command not found: $1"; return 127; fi
    _aos_in=1                                   # the handler runs in a subshell: the flag does not leak
    $_aos_py has "$PWD" "$1" </dev/null >/dev/null 2>&1; local h=$? rc
    if (( h == 0 || h == 3 )); then
      "$_aos_call" "$PWD" "$@"; rc=$?
      (( h == 3 && rc )) && print -u2 -r -- "aoscall: \"$1\" is not a command; the line went to the aos target $PWD (exit $rc)"
      return $rc
    fi
    (( $+functions[_aos_orig_cnf] )) && { _aos_orig_cnf "$@"; return }
    print -u2 -r -- "zsh: command not found: $1"; return 127
  }
}

# AOS_CALL_PREFER=target: a function per entry of $PWD (the user's function / alias of that name kept and put back when
# leaving); never over a zsh builtin, a reserved word, a name starting with "_", or cd exit logout builtin command aoscall.
_aos_refresh() {
  setopt localoptions extendedglob      # the name pattern below uses "#"
  local f
  for f in $_aos_fns; do unfunction -- $f 2>/dev/null; done
  for f in ${(k)_aos_savef}; do functions[$f]=$_aos_savef[$f]; done
  for f in ${(k)_aos_savea}; do aliases[$f]=$_aos_savea[$f]; done
  _aos_fns=(); _aos_savef=(); _aos_savea=(); _aos_wc=()
  _aos_mode=${AOS_CALL_PREFER:-command}
  [[ $_aos_mode == target ]] || return 0
  for f in ${(f)"$($_aos_py words "$PWD" </dev/null 2>/dev/null)"}; do
    [[ $f == [A-Za-z0-9][A-Za-z0-9_.+-]# ]] || continue
    (( $+reswords[(r)$f] || $+builtins[$f] )) && continue
    [[ $f == (cd|exit|logout|builtin|command|aoscall) ]] && continue
    (( $+functions[$f] )) && _aos_savef[$f]=$functions[$f]
    (( $+aliases[$f] )) && { _aos_savea[$f]=$aliases[$f]; unalias -- $f }
    functions[$f]="\"\$_aos_call\" \"\$PWD\" ${(q)f} \"\$@\""
    _aos_fns+=($f)
  done
}

# The prefix goes on last at every prompt, so a theme that resets PROMPT in its own precmd does not drop it.
_aos_precmd() {
  [[ $PROMPT == "$_aos_pfx"* ]] || PROMPT=$_aos_pfx$PROMPT
  _aos_wc=()
  [[ ${AOS_CALL_PREFER:-command} == $_aos_mode ]] || _aos_refresh
  _aos_wrap_cnf
}
_aos_last() { precmd_functions=(${precmd_functions:#_aos_precmd} _aos_precmd) }
add-zsh-hook precmd _aos_precmd; add-zsh-hook preexec _aos_last; add-zsh-hook chpwd _aos_refresh

# Completion: the first word gets $PWD's entries on top of the usual; the word after an entry gets what follows it.
(( $+functions[compdef] )) || { autoload -Uz compinit && compinit -D }
_aos_words() { local k="$PWD|$1"
  (( $+_aos_wc[$k] )) || _aos_wc[$k]=$($_aos_py words "$PWD" $1 </dev/null 2>/dev/null)
  reply=(${(f)_aos_wc[$k]}) }
_aos_c_first() { _aos_words; (( $#reply )) && compadd -X 'aos entry' -a reply
  [[ -n $_aos_prev_cmd ]] && $_aos_prev_cmd "$@" }
_aos_c_args() {
  _aos_c_args1 && return 0
  [[ -n $_aos_prev_first ]] && $_aos_prev_first "$@" }
_aos_c_args1() { (( CURRENT == 2 )) || return 1; local w=$words[1]; [[ $w == */* ]] && return 1
  [[ ${AOS_CALL_PREFER:-command} != target ]] && (( $+commands[$w] || $+builtins[$w] || $+functions[$w] || $+aliases[$w] )) && return 1
  _aos_words $w; (( $#reply )) || return 1
  compadd -X 'aos' -a reply; _compskip=all }
_aos_prev_cmd=$_comps[-command-]; _aos_prev_first=$_comps[-first-]
compdef _aos_c_first -command-; compdef _aos_c_args -first-

_aos_refresh; _aos_wrap_cnf
