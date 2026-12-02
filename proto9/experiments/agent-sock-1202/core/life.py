"""Serving and stopping: start the socket, the pipes, the worker and the signals; shut down in bounded steps."""
import asyncio
import os
import signal

from core import place_agent, place_proc
from core.text import log

STEP_S = 5.0                              # bound for each waiting step of shutdown
SIGNALS = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)


class Life:
    def __init__(self, agent):
        self.agent = agent
        self.stopping = False
        self.loop = None             # the asyncio loop, while serving
        self.shutdown_task = None
        self.stop_waiters = []       # (call, answer) of stop requests, answered at the end of shutdown
        self.stop_result = None
        self.stopped = None          # future, set when shutdown finished
        self.worker = None
        self.early = {}              # main() notes here a signal that came before serve() took over the signals

    async def serve(self):
        a = self.agent
        self.loop = loop = asyncio.get_running_loop()
        self.stopped = loop.create_future()
        a.loop.start()
        for f in a.fifos:
            f.start(loop)
        await a.server.start(a.sock)
        for sig in SIGNALS:
            try:
                loop.add_signal_handler(sig, self._on_signal, sig)
            except (ValueError, RuntimeError):        # not the main thread (in-process tests)
                pass
        self.worker = asyncio.ensure_future(a.loop.worker())
        await a.bus.emit("start", {})
        if self.early.get("signal"):                 # came between setup and here
            self.begin_stop(self.early["signal"])
        log("serving %s/sock (pid %d, cwd %s, agent dir %s, save dir %s, autosave %s)"
            % (a.dir, os.getpid(), a.cwd, a.agent_dir, a.store.dir,
               a.settings.get("autosave") or "off"))
        await self.stopped

    def _on_signal(self, sig):
        name = signal.Signals(sig).name
        if self.shutdown_task is not None:
            log("%s while stopping; already on the way out" % name)
            return
        self.begin_stop(name)

    def begin_stop(self, reason):
        if self.shutdown_task is None:
            self.shutdown_task = asyncio.ensure_future(self._shutdown(reason))
        return self.shutdown_task

    async def stop_and_answer(self, call, reason, answer):
        """Stop, and answer the call with answer(stop reply) -> exit code. The last line goes out after the
        links and `running` are removed and before the locks are let go."""
        if self.stop_result is not None:              # shutdown already finished: answer at once
            return await call.finish(answer(self.stop_result), timeout=2)
        self.stop_waiters.append((call, answer))
        task = self.begin_stop(reason)
        await asyncio.wait({task}, timeout=STEP_S * 6)
        if not call.finished and self.stop_result is not None:   # came in too late for it
            await call.finish(answer(self.stop_result), timeout=2)

    async def _shutdown(self, reason):
        a, lp = self.agent, self.agent.loop
        self.stopping = True
        reply = {"ok": True, "status": "stopped", "dropped": []}
        try:
            log("shutting down (%s)" % reason)
            try:
                a.server.close()
            except Exception as e:
                log("closing the server: %r" % e)
            place_proc.teardown_proc_dir(a, self.loop)      # the default per-process directory goes entirely
            while lp.queue:
                job = lp.queue.popleft()
                if job.fn is not None:
                    if not job.done.done():
                        job.done.cancel()
                    continue
                reply["dropped"].append(job.id)
                if not job.done.done():
                    job.done.set_result({"ok": False, "status": "stopped", "error": "Stopped", "id": job.id,
                                         "msg": "the agent stopped before this message's turn began"})
            if lp.turn_task is not None and not lp.turn_task.done():
                lp.abort_reason = "stopped"
                lp.turn_task.cancel()
            lp.wake.set()
            if self.worker is not None:
                await asyncio.wait({self.worker}, timeout=STEP_S)
                if not self.worker.done():
                    log("the current turn did not end in %g s; cancelling harder" % STEP_S)
                    self.worker.cancel()
                    await asyncio.wait({self.worker}, timeout=STEP_S)
            await a.bus.emit("stop", {"reason": reason, "reply": reply})
            waiting = [c.writer for c, _ in self.stop_waiters]
            for w in list(a.server.reading):          # connected but never sent a request
                try:
                    w.close()
                except Exception:
                    pass
            others = [t for t, w in a.server.conns.items() if w not in waiting and t is not asyncio.current_task()]
            if others:                                # waiting asks write their "stopped" line and close
                await asyncio.wait(others, timeout=2)
            for t, w in list(a.server.conns.items()):
                if w not in waiting:
                    try:
                        w.close()
                    except Exception:
                        pass
        except BaseException as e:
            log("shutdown step failed: %r; finishing anyway" % e)
        finally:
            place_agent.unpublish(a)                  # running, proc, use; before ctl stop gets its answer
            self.stop_result = reply
            try:
                i = 0
                while i < len(self.stop_waiters):     # also the ones added while this loop runs
                    call, answer = self.stop_waiters[i]
                    i += 1
                    if not call.finished:
                        await call.finish(answer(reply), timeout=2)
            except BaseException:
                pass
            a.close_fds()                             # releases the locks
            if not self.stopped.done():
                self.stopped.set_result(None)
