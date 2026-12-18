# aos-shell.zsh: sourced by the zsh a bare `aos` starts (after the user's .zshrc) -- the "[aos <dir>]" prompt; ls rm mv mkdir touch stat exec go to `aos` when a metatable applies; req, call.
# Needs $_aos_bin (the aos program), set by the temporary .zshrc that sources this.
autoload -Uz add-zsh-hook
typeset -gA _aos_orig        # the user's alias of a covered word, kept to be run when no metatable applies
typeset -g _aos_p1='%F{cyan}[aos %2~]%f ' _aos_p2='%F{cyan}[aos* %2~]%f '

# A bare aos in here does not nest (two prefixes, two exits): it says so.
aos() {
  if (( $# == 0 )) && [[ -t 0 && -t 1 ]]; then
    print -r -- 'aos: already inside (exit or Ctrl-D leaves)'; return 0
  fi
  "$_aos_bin" "$@"
}

req() { "$_aos_bin" req "$@" }
call() { "$_aos_bin" call "$@" }      # "Overridden words" in aos-spec/base/cmd/shell: aos call, chooses req or exec once (neither, exit 2, when both answer)

# _aos_do WORD ARGS...: aos when a metatable applies to these arguments, else what the word was before.
# Only the command line uses this (through the aliases below): functions and plugins of the user keep their own words.
_aos_do() {
  local w=$1; shift
  if "$_aos_bin" which "$w" "$@" >/dev/null 2>&1; then
    "$_aos_bin" "$w" "$@"
  elif (( $+_aos_orig[$w] )); then
    setopt localoptions noaliases       # the alias text names the word again: do not expand it a second time
    eval "${_aos_orig[$w]} \"\$@\""
  elif [[ $w == exec ]]; then
    builtin exec "$@"
  else
    "$w" "$@"                           # the user's function of that name if there is one, else the program
  fi
}

() {
  local w
  for w in ls rm mv mkdir touch stat exec; do
    (( $+aliases[$w] )) && _aos_orig[$w]=$aliases[$w]
    alias $w="_aos_do $w"
  done
}

# The prefix goes on last at every prompt, so a theme that resets PROMPT in its own precmd does not drop it.
_aos_precmd() {
  local p=$_aos_p1
  "$_aos_bin" which --any . </dev/null >/dev/null 2>&1 && p=$_aos_p2
  PROMPT=${PROMPT#$_aos_p1}; PROMPT=${PROMPT#$_aos_p2}
  PROMPT=$p$PROMPT
}
_aos_last() { precmd_functions=(${precmd_functions:#_aos_precmd} _aos_precmd) }
add-zsh-hook precmd _aos_precmd; add-zsh-hook preexec _aos_last
