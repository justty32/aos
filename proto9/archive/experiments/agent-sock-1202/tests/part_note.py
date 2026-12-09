"""note: remember one line of text; it shows in ctl state and goes into the save."""


class Note:
    def __init__(self):
        self.text, self.turns = None, 0

    async def run(self, agent, call):
        _, args = call.options()                     # -h is done by core; -- and unknown options here
        text = " ".join(args) if args else await call.read_stdin()
        if text and text.strip():
            self.text = text.strip()
        call.out("%s\n" % self.text)
        return call.result({"ok": True, "status": "ok", "note": self.text})

    def counted(self, data):
        if data["status"] == "done":
            self.turns += 1


def attach(agent):
    n = Note()
    agent.reg.command("note", n.run, pipe=True, usage="usage: note [TEXT]\nRemember TEXT; print the note.",
                      about="note [TEXT]    remember TEXT (or a line of note.in); prints the note", away="read")
    agent.reg.state("note", lambda: {"text": n.text, "turns_seen": n.turns})
    agent.reg.saved("note", lambda: {"text": n.text}, lambda v: setattr(n, "text", (v or {}).get("text")))
    agent.bus.on("turn_end", n.counted)
    return n
