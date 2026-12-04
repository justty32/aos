# place.py: the running agent's own folder P — where it is, what goes in it, the state file, cleanup — and the q1/q2/q3 switches.
import os, shutil

LIB = os.path.dirname(os.path.realpath(__file__))
CLIENT = os.path.join(LIB, "client.py")
# call = the kernel-first-1204 prototype's dispatcher, used as is (not copied, not changed)
AOS_CALL = os.path.realpath(os.path.join(LIB, "..", "..", "kernel-first-1204", "aos-call"))
CHOICES = {"q1": "ab", "q2": "ab", "q3": "abc"}


def switches(argv):
    """Env AOS_AGENT_Q1/Q2/Q3, then flags --q1=b etc. (flags win; a kernel's exec does not pass the caller's env).
    Returns (dict, the other words). Default 'a' = what the plan recommends."""
    sw = {q: os.environ.get(f"AOS_AGENT_{q.upper()}", "a") for q in CHOICES}
    words = []
    for w in argv:
        if w.startswith("--q") and "=" in w:
            q, v = w[2:].split("=", 1)
            sw[q] = v
        else:
            words.append(w)
    for q, v in sw.items():
        if q not in CHOICES or v not in CHOICES[q]:
            raise SystemExit(f"agent: bad switch {q}={v} (q1: a|b, q2: a|b, q3: a|b|c)")
    return sw, words


def find_self():
    """Return (P, self_placed). A kernel that opened a slot sets AOS_SELF and AOS_NAME_PID = my PID (12-03 rule);
    then P is that slot and .aos/proc is already there. Otherwise (a direct call: part of the caller, no slot)
    I place myself under $AOS_AGENT_RUN, else $XDG_RUNTIME_DIR/aos/proc, else /tmp/aos-UID/proc."""
    pid = os.getpid()
    s = os.environ.get("AOS_SELF")
    if s and os.environ.get("AOS_NAME_PID") == str(pid):
        return s, False
    base = os.environ.get("AOS_AGENT_RUN") or (
        os.path.join(os.environ["XDG_RUNTIME_DIR"], "aos", "proc") if os.environ.get("XDG_RUNTIME_DIR")
        else f"/tmp/aos-{os.getuid()}/proc")
    P = os.path.join(base, str(pid))
    if os.path.lexists(P):
        shutil.rmtree(P)                      # left by a dead one that had the same PID
    os.makedirs(os.path.join(P, ".aos"))
    os.symlink(f"/proc/{pid}", os.path.join(P, ".aos/proc"))
    return P, True


def link(target, path):
    if os.path.lexists(path):
        os.unlink(path)
    os.symlink(target, path)


def place(P, S, sw):
    """Everything but say/ask (those go last: ready = say exists). prompts: q2=a a program, q2=b a folder (msgs.py)."""
    link(os.path.join(S, "llm"), os.path.join(P, "llm"))
    link(os.path.join(S, "tools"), os.path.join(P, "tools"))
    link(os.path.join(S, ".aos/decl"), os.path.join(P, ".aos/decl"))
    if sw["q2"] == "a":
        link(CLIENT, os.path.join(P, "prompts"))
    if sw["q3"] in "ab":                      # q3=c: a live folder cannot be called
        os.makedirs(os.path.join(P, ".aos/.meta"), exist_ok=True)
        link("../../ask", os.path.join(P, ".aos/.meta/call"))


def place_mouth(P, W, self_placed):
    link(CLIENT, os.path.join(P, "ask"))
    link(CLIENT, os.path.join(P, "say"))      # last: from now on others may talk to me
    if self_placed:                           # 12-02/12-03 name: W/.aos/agent/use -> P (small 【擬】 10)
        os.makedirs(os.path.join(W, ".aos/agent"), exist_ok=True)
        link(P, os.path.join(W, ".aos/agent/use"))


def write_state(P, fields):
    tmp = os.path.join(P, f".state.new{os.getpid()}")
    with open(tmp, "w") as f:
        f.write("".join(f"{k}: {v}\n" for k, v in fields.items()))
    os.replace(tmp, os.path.join(P, "state"))


def cleanup(P, W, self_placed):
    """Polite end only (a kill leaves no chance). A slot a kernel opened: the kernel removes it.
    Self-placed: I remove my whole folder and the use link if it still points at me."""
    if not self_placed:
        return
    use = os.path.join(W, ".aos/agent/use")
    try:
        if os.readlink(use) == P:
            os.unlink(use)
    except OSError:
        pass
    shutil.rmtree(P, ignore_errors=True)
