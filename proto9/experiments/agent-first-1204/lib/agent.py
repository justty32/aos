#!/usr/bin/env python3
# agent.py: the agent entry (S/.aos/.meta/call links here) — runs the user's 11-06 `func agent(llm, prompts, tools)` loop.
"""Usage: call S [--q1=a|b] [--q2=a|b] [--q3=a|b|c] [--use-link[=0|1]] [TEXT...]
  S is the agent's source folder (e.g. alice/); argv[0] = S/.aos/.meta/call tells which.
  Starts one agent and runs until it is killed (SIGTERM: tidy up and exit 143; SIGKILL: nothing).
  q3=b and TEXT given: one round only - take TEXT, print the final answer, exit (0 answer, 1 no answer).
  Switches also come from env AOS_AGENT_Q1/Q2/Q3; default a (what the plan recommends).
  Started directly (not by a kernel), P is $AOS_AGENT_RUN/<PID> (else $XDG_RUNTIME_DIR/aos/proc/<PID>, else
  /tmp/aos-UID/proc/<PID>) and nothing is written in the cwd. --use-link (or env AOS_AGENT_USE_LINK=1) brings
  back the old cwd/.aos/agent/use -> P link, removed again on a polite end.
  --cwd-rec=self|all|off --cwd-key=pct|dash|hash --cwd-path=real|logical (or env AOS_AGENT_CWD_REC/KEY/PATH):
  the "kept on the aos side, found by cwd" record, see cwdreg.py; found again with aos-here.
  Log lines go to stderr: "agent[PID] <CLOCK_MONOTONIC seconds> <event>".
Comments "11-06:" quote the user's pseudo code (wf/user/advice/20261106.md); "L<n>" are the line numbers of
the loop in proto8/thinking/2026-12/04/agent介面pseudo-1204.md section 3.
"""
import sys
sys.dont_write_bytecode = True
import json, os, signal, subprocess, threading, time
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import cwdreg, inbox as mouth, msgs, place  # noqa: E402

TAIL = "/.aos/.meta/call"
PID = os.getpid()
child = None                                  # the tool or llm I am waiting for right now (part of me)


def log(msg):
    print(f"agent[{PID}] {time.monotonic():.3f} {msg}", file=sys.stderr, flush=True)


def call(argv, data=None):
    """call = start another proc with my own kernel and env, cwd = the work area; it counts as part of me (12-04)."""
    global child
    child = subprocess.Popen([place.AOS_CALL] + argv, stdin=subprocess.PIPE if data is not None else subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    out, err = child.communicate(data)
    code, child = child.returncode, None
    return out, err, code


def do_tool(tools, c):
    """tools[c.name](c.args) -> text, code. Missing tool = 127 (small 【擬】 6). ARGS go as one argument."""
    path = os.path.join(tools, c["name"])
    if not c["name"] or "/" in c["name"] or c["name"].startswith(".") or not os.path.lexists(path):
        return "no such tool", 127
    out, err, code = call([path, c["args"]])
    return (out + err).strip(), code


def tool_msg(c, out, code):
    return {"role": "tool", "text": out if code == 0 else f"error: {c['name']} exited {code}: {out}"}


def ask_model(llm, prompts, tools):
    """llm(prompts, tools) -> reply, code. Not 0 = this round has no answer (small 【擬】 5)."""
    arg, data = prompts.llm_arg()
    out, err, code = call([llm, arg, tools], data)
    if code == 0:
        try:
            r = json.loads(out)
            return {"role": "assistant", "text": r.get("text", ""), "calls": r.get("calls") or []}, 0
        except (ValueError, AttributeError):
            code, err = 1, "the reply is not JSON"
    return {"role": "assistant", "calls": [],
            "text": f"(no answer: the model failed, exit {code}: {err.strip()})"}, code


class Agent:
    def __init__(self, P, S, sw, inbox, prompts):
        self.P, self.sw, self.inbox, self.prompts = P, sw, inbox, prompts
        self.name = os.environ.get("AOS_NAME") if os.environ.get("AOS_NAME_PID") == str(PID) else None
        self.name = self.name or os.path.basename(S)
        self.last, self.done, self.stage, self.lock = None, False, "idle", threading.Lock()

    def state(self, stage=None):              # L10/L20/L31: state belongs to aos proc; I fill stage and queue
        with self.lock:                       # also called by the mouth thread when someone speaks (queue)
            self.stage = stage or self.stage
            self._state(self.stage)

    def _state(self, stage):
        fields = {"aos_name": self.name, "aos_pid": PID, "stage": stage, "queue": len(self.inbox),
                  "switches": " ".join(f"{q}={v}" for q, v in self.sw.items())}
        if fields != self.last:
            place.write_state(self.P, fields)
            self.last = fields

    def agent(self, llm, prompts, tools):     # 11-06: func agent(llm, prompts, tools):            (L1)
        inbox = self.inbox                    # L7's self.inbox: filled by say/ask (inbox.py)
        calls, batch, fresh = [], [], False   # L3-L5: tools not done yet; who waits this round; unseen?
        while not self.done:                  # 11-06: while 1:                                    (L6)
            item = inbox.first()              # L7
            if calls:                         # 11-06: if has_tool_call:                           (L8)
                c = calls.pop(0)              # L9
                self.state(f"tool {c['name']}")                             # L10
                log(f"do_tool {c['name']} {c['args']!r}")
                out, code = do_tool(tools, c)                               # 11-06: do_tool      (L11)
                log(f"tool {c['name']} exited {code}: {out!r}")
                prompts.add(tool_msg(c, out, code))                         # L12
                fresh = True                  # L13. 11-06 "& break": back to the top, one thing per turn
            elif item and (self.sw["q1"] == "a" or not batch):
                # 11-06: elif has_prompt:  (L14). q1=a: exactly the user's order (tools first, then new words).
                # q1=b (queue, agent-sock-1202 style): the extra condition "and #batch == 0" from pseudo 4.7.
                inbox.take()                                                # L16
                self.state()                                                # queue went down
                prompts.add({"role": "user", "text": item.text})            # 11-06: add_prompt   (L15)
                batch.append(item)                                          # L17
                fresh = True                                                # L18
                log(f"add_prompt id={item.id}: {item.text!r} (round now has {len(batch)})")
            elif fresh:                       # not in 11-06; the branch fable added: ask the model  (L19)
                self.state("thinking")                                      # L20
                log(f"ask llm ({len(prompts.all())} messages, prompts in {prompts.how})")
                reply, code = ask_model(llm, prompts, tools)                # L21-L22
                prompts.add(reply)                                          # L23
                calls = list(reply["calls"])                                # L24
                fresh = False                                               # L25
                log(f"llm exited {code}: " + (f"calls {[c['name'] for c in calls]}" if calls else repr(reply["text"])))
                if not calls:                 # 10-27: return result.final_msg                     (L26)
                    for it in batch:          # L27: everyone whose words are in this round gets it
                        it.answer(code == 0, reply["text"])
                    log(f"answer given to {[it.id for it in batch]}")
                    batch = []                                              # L28
            else:                                                           # nothing to do  (L30)
                self.state("idle")                                          # L31
                inbox.wait(1.0)                                             # L32


def main():
    argv0 = os.path.abspath(sys.argv[0])
    if not argv0.endswith(TAIL):
        raise SystemExit("agent: start me by calling my source folder (argv[0] must end in /.aos/.meta/call)")
    S = argv0[:-len(TAIL)]                    # argv[0] says which source folder I am (12-04)
    cs, argv = cwdreg.settings(sys.argv[1:])
    sw, words = place.switches(argv)
    if words and sw["q3"] != "b":
        raise SystemExit(f"agent: takes no words when q3={sw['q3']} (to talk to a running one use its say/ask)")
    W = os.getcwd()                           # the work area; tools run here
    P, self_placed = place.find_self()
    use_link = self_placed and sw["use_link"] == "1"
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    rec = None
    try:
        prompts = msgs.KINDS[sw["q2"]](P)
        for m in msgs.load_dir(os.path.join(S, "prompts")):               # small 【擬】 8: S/prompts = first ones
            prompts.add(m)
        place.place(P, S, sw)
        inbox = mouth.Inbox()
        a = Agent(P, S, sw, inbox, prompts)
        a.state("idle")
        mouth.serve(P, inbox, prompts, log, a.state)
        place.place_mouth(P, W, use_link)  # ready = say exists (small 【擬】 11)
        log(f"ready: P={P} S={S} {a.last['switches']} self_placed={self_placed}")
        if cs["rec"] == "all" or cs["rec"] == "self" and self_placed:   # kept on the aos side, by cwd (12-04)
            signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGTERM})    # a SIGTERM mid-way left a half record
            rec, why = cwdreg.record(P, cs)
            signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGTERM})  # (found by the tests); it lands here
            log(f"cwd record: {rec}" if rec else f"cwd record failed: {why}")
        result = {}
        if words:                             # q3=b: one round, like 10-27 one_round
            def sink(ok, text):
                result.update(ok=ok, text=text)
                a.done = True
            inbox.put(mouth.Item(f"{time.time_ns()}-{PID}", " ".join(words), sink))
        a.agent(os.path.join(P, "llm"), prompts, os.path.join(P, "tools"))
        print(result["text"])
        sys.exit(0 if result["ok"] else 1)
    finally:
        if child is not None:                 # small 【擬】 13: a polite end takes my child with me
            child.kill()
        if rec:
            cwdreg.drop(rec)
        place.cleanup(P, W, self_placed, use_link)


main()
