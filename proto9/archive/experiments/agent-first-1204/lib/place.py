# place.py: the running agent's own folder P — where it is, what goes in it, the state file, cleanup — and the q1/q2/q3 switches.
import os, shutil

LIB = os.path.dirname(os.path.realpath(__file__))
CLIENT = os.path.join(LIB, "client.py")
# call = the kernel-first-1204 prototype's dispatcher, used as is (not copied, not changed)
AOS_CALL = os.path.realpath(os.path.join(LIB, "..", "..", "kernel-first-1204", "aos-call"))
CHOICES = {"q1": "ab", "q2": "ab", "q3": "abc"}
MADE = []                                     # folders in the work area that --use-link made (innermost first)


def switches(argv):
    """Env AOS_AGENT_Q1/Q2/Q3 and AOS_AGENT_USE_LINK, then flags --q1=b etc. and --use-link[=0|1] (flags win;
    a kernel's exec does not pass the caller's env). Returns (dict, the other words).
    Default q*=a (what the plan recommends) and use_link=0 (leave nothing in the work area)."""
    sw = {q: os.environ.get(f"AOS_AGENT_{q.upper()}", "a") for q in CHOICES}
    sw["use_link"] = os.environ.get("AOS_AGENT_USE_LINK") or "0"
    words = []
    for w in argv:
        if w.startswith("--q") and "=" in w:
            q, v = w[2:].split("=", 1)
            sw[q] = v
        elif w == "--use-link" or w.startswith("--use-link="):
            sw["use_link"] = w.split("=", 1)[1] if "=" in w else "1"
        else:
            words.append(w)
    for q, v in sw.items():
        if not (v in CHOICES[q] if q in CHOICES else q == "use_link" and v in ("0", "1")):
            raise SystemExit(f"agent: bad switch {q}={v} (q1: a|b, q2: a|b, q3: a|b|c, use_link: 0|1)")
    return sw, words


def run_dir():
    """Where self-placed agents put their P: $AOS_AGENT_RUN, else $XDG_RUNTIME_DIR/aos/proc, else /tmp/aos-UID/proc."""
    return os.environ.get("AOS_AGENT_RUN") or (
        os.path.join(os.environ["XDG_RUNTIME_DIR"], "aos", "proc") if os.environ.get("XDG_RUNTIME_DIR")
        else f"/tmp/aos-{os.getuid()}/proc")


def find_self():
    """Return (P, self_placed). A kernel that opened a slot sets AOS_SELF and AOS_NAME_PID = my PID (12-03 rule);
    then P is that slot and .aos/proc is already there. Otherwise (a direct call: part of the caller, no slot)
    I place myself under $AOS_AGENT_RUN, else $XDG_RUNTIME_DIR/aos/proc, else /tmp/aos-UID/proc."""
    pid = os.getpid()
    s = os.environ.get("AOS_SELF")
    if s and os.environ.get("AOS_NAME_PID") == str(pid):
        return s, False
    P = os.path.join(run_dir(), str(pid))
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


def place_mouth(P, W, use_link):
    """use_link: only when self-placed and the switch is on. By default nothing is left in the work area W
    (user 12-04 on the old link: "不應該這樣吧，不對吧"); whoever started me finds P by my PID."""
    link(CLIENT, os.path.join(P, "ask"))
    link(CLIENT, os.path.join(P, "say"))      # last: from now on others may talk to me
    if use_link:                              # the 12-02/12-03 way, kept behind a switch: W/.aos/agent/use -> P
        for d in (".aos", ".aos/agent"):
            if not os.path.isdir(os.path.join(W, d)):
                os.mkdir(os.path.join(W, d))
                MADE.insert(0, os.path.join(W, d))
        link(P, os.path.join(W, ".aos/agent/use"))


def write_state(P, fields):
    tmp = os.path.join(P, f".state.new{os.getpid()}")
    with open(tmp, "w") as f:
        f.write("".join(f"{k}: {v}\n" for k, v in fields.items()))
    os.replace(tmp, os.path.join(P, "state"))


def cleanup(P, W, self_placed, use_link):
    """Polite end only (a kill leaves no chance). A slot a kernel opened: the kernel removes it.
    Self-placed: I remove my whole folder, and (switch on) the use link if it still points at me,
    then the W/.aos/agent folders I made, if they are empty now."""
    if not self_placed:
        return
    if use_link:
        use = os.path.join(W, ".aos/agent/use")
        try:
            if os.readlink(use) == P:
                os.unlink(use)
        except OSError:
            pass
        for d in MADE:
            try:
                os.rmdir(d)
            except OSError:
                break
    shutil.rmtree(P, ignore_errors=True)
