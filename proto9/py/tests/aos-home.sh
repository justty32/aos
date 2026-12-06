# aos-home.sh: source with a folder: makes it a scratch AOS_HOME for interface files (tool -> proto9/py, iface -> proto9/iface, bin/aos-directive) and exports AOS_HOME.
# usage: . proto9/py/tests/aos-home.sh <folder>     aos-directive: proto8/bin next to this repo, else the one on PATH
if [ -n "${ZSH_VERSION:-}" ]; then eval '_self=${(%):-%x}'; else _self=${BASH_SOURCE[0]:-$0}; fi
_h=$1; _py=$(cd "$(dirname "$_self")/.." && pwd)
_d=$(cd "$_py/../../proto8/bin" 2>/dev/null && pwd)/aos-directive
[ -x "$_d" ] || _d=$(command -v aos-directive)
[ -n "$_h" ] && [ -x "$_d" ] || { echo "aos-home.sh: need a folder, and aos-directive (proto8/bin or PATH)" >&2; return 2; }
mkdir -p "$_h/bin" && ln -sfn "$_py" "$_h/tool" && ln -sfn "$_py/../iface" "$_h/iface" && ln -sfn "$_d" "$_h/bin/aos-directive" || return 2
export AOS_HOME=$(cd "$_h" && pwd)
unset _h _py _d _self
