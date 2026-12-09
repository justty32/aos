"""The queue and the worker: one thing at a time, in order. A turn: ask the model, run the tools it asks for,
again, until it answers without tools (core/turn.py). Between steps there is a gate (pause/resume).
Internal work (exclusive) waits its place in the queue and runs while no turn runs."""
import asyncio
import collections

from core.errors import TurnFailed
from core.text import log, now, short
from core import turn

STEP_S = 5.0                              # how long cancel waits for the turn to end
KEEP_RESULTS = 200                        # results of ended turns kept for result(id)


class Job:
    def __init__(self, tid, text, who, fn=None, stage=None, cancellable=False):
        self.id, self.text, self.who, self.fn, self.stage = tid, text, who, fn, stage
        self.cancellable, self.task = cancellable, None
        self.done = asyncio.get_running_loop().create_future()   # the result dict (a turn) or fn's value
        self.watchers = []

    def watch(self, fn):
        """fn(event) for this turn's progress: {"event": "started"|"tool", "id", ...}."""
        self.watchers.append(fn)

    def notify(self, obj):
        for fn in list(self.watchers):
            try:
                fn(dict(obj, id=self.id))
            except Exception as e:
                log("job %s watcher: %r" % (self.id, e))


class Loop:
    def __init__(self, agent):
        self.agent = agent
        self.queue = collections.deque()
        self.current = None          # the turn in progress (a Job)
        self.internal = None         # the internal work in progress (a Job)
        self.wake = self._opened = None
        self.stage, self.tool, self.since = "idle", None, now()
        self.next_id, self.failed_turns = 1, 0
        self.rounds = None           # model calls the turn in progress has made so far
        self.turn_task, self.abort_reason = None, None
        self.paused = False
        self.usage = None            # what the model reported last ("usage" of its reply), or None
        self.results = collections.OrderedDict()

    def start(self):
        self.wake, self._opened = asyncio.Event(), asyncio.Event()
        if not self.paused:
            self._opened.set()

    # ---- for parts
    def enqueue(self, text, who, watch=None):
        """Queue a message. -> (job, position): position 0 = next (or now)."""
        job = Job(self.next_id, text, who)
        if watch:
            job.watch(watch)
        self.next_id += 1
        self.queue.append(job)
        self.wake.set()
        self.agent.bus.emit_soon("queued", {"id": job.id, "text": text, "who": who})
        return job, len(self.queue) - 1 + (self.current is not None or self.internal is not None)

    def job(self, tid):
        """The queued or running turn with this id, or None."""
        return next((j for j in self.jobs() if j.id == tid), None)

    def jobs(self):
        return ([self.current] if self.current else []) + [j for j in self.queue if j.fn is None]

    def busy(self):
        return self.current is not None or self.internal is not None or bool(self.queue)

    def result(self, tid):
        """An ended turn: {"ok", "status", "id", "answer"|"msg"}; older ones from the conversation
        ({"status": "ended", "answer"}); None if it never ended (or is not known)."""
        if tid in self.results:
            return self.results[tid]
        if any(r["turn"] == tid for r in self.agent.conv.records):
            return {"ok": True, "status": "ended", "id": tid, "answer": self.agent.conv.answer_of(tid)}
        return None

    async def exclusive(self, fn, stage, cancellable=False):
        """Run `await fn()` when its place in the queue comes, while no turn runs. -> fn's value.
        cancellable: ctl cancel stops it while it runs (fn gets CancelledError; the caller too)."""
        job = Job(None, None, "internal", fn=fn, stage=stage, cancellable=cancellable)
        self.queue.append(job)
        self.wake.set()
        return await job.done

    def pause(self):
        """Close the gate: the step in progress ends, the next waits. -> False if already paused."""
        if self.paused:
            return False
        self.paused = True
        if self._opened is not None:
            self._opened.clear()
        self.agent.bus.emit_soon("paused", {})
        return True

    def resume(self):
        if not self.paused:
            return False
        self.paused = False
        if self._opened is not None:
            self._opened.set()
            self.wake.set()
        self.agent.bus.emit_soon("resumed", {})
        return True

    async def gate(self):
        """Between steps: wait while paused (the stage shows paused meanwhile)."""
        if not self.paused:
            return
        stage, tool = self.stage, self.tool
        self.set_stage("paused")
        await self._opened.wait()
        self.set_stage(stage, tool)

    async def cancel(self):
        """Abort the turn in progress (the queue goes on)."""
        job = self.current
        work = self.internal
        if job is None and work is not None and work.cancellable and work.task and not work.task.done():
            work.task.cancel()
            await asyncio.wait({work.task}, timeout=STEP_S)
            return {"ok": True, "status": "cancelled", "cancelled": None, "internal": work.stage,
                    "text": "cancelled %s" % work.stage}
        if job is None or self.turn_task is None or self.turn_task.done():
            return {"ok": True, "status": "idle", "cancelled": None, "text": "no turn in progress; nothing cancelled"}
        self.abort_reason = "cancelled"
        self.turn_task.cancel()
        try:
            res = await asyncio.wait_for(asyncio.shield(job.done), STEP_S)
        except TimeoutError:
            return {"ok": True, "status": "cancelling", "cancelled": job.id,
                    "text": "turn %d is being cancelled" % job.id}
        return {"ok": True, "status": "cancelled", "cancelled": job.id, "turn_status": res.get("status"),
                "text": "cancelled turn %d" % job.id if res.get("status") == "cancelled"
                else "turn %d ended (%s) before the cancel took effect" % (job.id, res.get("status"))}

    # ---- for core
    def set_stage(self, stage, tool=None):
        self.stage, self.tool, self.since = stage, tool, now()

    def stopping(self):
        return self.agent.life.stopping

    async def _next(self):
        while True:
            if self.stopping():
                return None
            if self.queue and not self.paused:
                return self.queue.popleft()
            self.wake.clear()
            await self.wake.wait()

    async def worker(self):
        while True:
            job = await self._next()
            if job is None:
                return
            if job.fn is not None:
                await self._internal(job)
                continue
            result = await self._turn(job)
            try:
                await self.agent.bus.emit("turn_end", {"id": job.id, "status": result["status"],
                                                       "answer": result.get("answer")})
            finally:
                self.results[job.id] = result
                while len(self.results) > KEEP_RESULTS:
                    self.results.popitem(last=False)
                if not job.done.done():
                    job.done.set_result(result)
            if not self.queue:
                await self.agent.bus.emit("idle", {"id": job.id, "status": result["status"]})

    async def _internal(self, job):
        self.internal = job
        self.set_stage(job.stage or "internal")
        job.task = asyncio.ensure_future(job.fn())
        try:
            value = await job.task
            if not job.done.done():
                job.done.set_result(value)
        except asyncio.CancelledError:
            if not job.done.done():
                job.done.cancel()
            if asyncio.current_task().cancelling():   # the worker itself: pass it on
                job.task.cancel()
                raise
        except Exception as e:
            if not job.done.done():
                job.done.set_exception(e)
        finally:
            self.internal = None
            self.set_stage("idle")

    async def _turn(self, job):
        """Run one turn -> its result dict. Raises CancelledError only when the worker itself is cancelled."""
        self.current = job
        self.abort_reason = None
        self.rounds = 0
        job.notify({"event": "started"})
        self.agent.conv.record(job.id, {"role": "user", "content": job.text})
        self.turn_task = asyncio.ensure_future(turn.run_turn(self.agent, job))
        try:
            answer = await self.turn_task
            self._keep()
            return {"ok": True, "status": "done", "id": job.id, "answer": answer}
        except asyncio.CancelledError:
            me = asyncio.current_task()
            status = self.abort_reason or "stopped"
            result = self._fail(job, status, "the turn was %s before it finished" % status)
            if me.cancelling():                   # the worker itself is being cancelled: pass it on
                self.turn_task.cancel()
                if not job.done.done():
                    job.done.set_result(result)
                raise
            return result
        except TurnFailed as e:
            return self._fail(job, e.status, str(e))
        except Exception as e:                    # a bug: fail this turn, keep serving
            return self._fail(job, "internal_error", "%s: %s" % (type(e).__name__, e))
        finally:
            self.agent.conv.cur = []
            self.current, self.turn_task, self.rounds = None, None, None
            self.set_stage("idle")

    def _fail(self, job, status, msg):
        log("turn %d %s: %s" % (job.id, status, msg))
        self.failed_turns += 1
        self._keep(note="[agentd] Turn %d ended without an answer: %s: %s. The messages above in this turn "
                        "are what happened before that." % (job.id, status, short(msg, 300)))
        return {"ok": False, "status": status, "error": "TurnFailed", "id": job.id, "msg": msg}

    def _keep(self, note=None):
        if self.agent.conv.keep(note):
            self.agent.store.mark_dirty()
