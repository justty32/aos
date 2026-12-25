# agentextkern.py: the kernel part of an agent that carries kernel at X's level (aos-spec/proc/kernel/as-kernel).
# Without it: no X/kernel, its tools ask the kernel over it. KernelExtMixin (a mixin of agent.Agent): taking kernel on
# and off while running ("X ext add|rm kernel"), making it once, serving X/kernel/*.sock, AOS_KERNEL for its tools, and
# its procs put to sleep on a stop and woken on a start. agentext.py calls these from the ext switches and ext_load.
# Also "X readings kernel.use/v1" of an agent: its kernel part's lines and those of each part a plug has that tells some
# (llm), and the sign in X/meta.json that says X answers it.
import os

import agent_plug
import aos_use
import extdom
import kernlib
import kernold
import kernreg
import kernuse
import kernuser
from agentbase import log


class KernelExtMixin:
    """The kernel part of an agent: a mixin of agent.Agent (self.cv, self.proc, self.kernel, self.up_kernel)."""

    def kernel_take_on(self):
        """X ext add kernel (ExtList on_add, before it is registered): make and serve the kernel part now -> '' or why not."""
        if not self.proc:
            return 'a one-shot agent cannot be a kernel'
        made = False
        try:
            made = self.kernel_open()
            if made:
                self.kernel_serve()
                with self.cv:
                    k = self.kernel
                if k is None:       # an "ext rm kernel" took it off in between (it was listed by a second add at the same time)
                    return 'an ext rm kernel took it off at the same time'
                k.log(f'up: {self.proc} (the kernel of agent {self.proc}, taken on while running)')
                k.wake_all()        # as-kernel: taken off and back, the ones it put to sleep wake
        except OSError as e:
            return self.kernel_undo(made, f'its kernel part could not be made ({e})')
        except (kernreg.Unreadable, kernold.RootTaken) as e:      # its registry cannot be read; another kernel holds its root
            return self.kernel_undo(made, f'its kernel part could not be made: {e}')
        log('ext add: kernel (a kernel from now on)')
        return ''

    def kernel_undo(self, made, why):
        """A failed add leaves nothing ("Cannot be added" in aos-spec/base/ext/main-detail: nothing is recorded; no "X kernel ..."
        is answered from then on): the part this add made is taken off again and stopped. -> why."""
        if made:
            with self.cv:
                k, self.kernel = self.kernel, None
                self.use_sign()
            if k is not None:
                try:
                    k.shutdown()
                except OSError:
                    pass
                self.kernel_kept = k      # as an ext rm: its root lock stays held, a second add takes this one back
        return why

    def kernel_take_off(self):
        """X ext rm kernel (ExtList on_rm, before it is unregistered; "Remove" in aos-spec/proc/kernel/as-kernel): taken off
        first under the lock (no X kernel ... starts a proc from then on), then stopped: X/kernel/*.sock go, the procs it runs go
        to sleep (up to 5 s); X/kernel/ stays. When stopping it fails it is put back, serving again. -> '' or why not."""
        with self.cv:
            k, self.kernel = self.kernel, None
            self.use_sign()
        if k is None:
            return ''       # not one (an rm at the same time took it off)
        try:
            n = k.shutdown()
        except OSError as e:
            with self.cv:
                k.closed, self.kernel = False, k
                try:
                    self.kernel_serve()     # once, as every other way in (shutdown emptied its servers)
                except OSError:
                    pass
            return f'its kernel part could not be stopped ({e})'
        self.kernel_kept = k      # taken back on, the same one (its names in memory: the registry may be off)
        log(f'ext rm: kernel (no kernel from now on; {n} put to sleep)')
        return ''

    def kernel_env(self):
        """AOS_KERNEL for its tools: itself when it is a kernel too; else the kernel that manages it (the AOS_KERNEL it was
        started with, "AOS_KERNEL" in aos-spec/proc/kernel), none when it had none. A kernel also gives the user node its
        own kernel/user.json names, as its procs get it (aos-spec/proc/kernel/user.md)."""
        if not self.proc:
            return {}
        if self.kernel is not None:
            return {kernlib.KERNEL_ENV: self.proc, **self.kernel_user_env()}
        return {kernlib.KERNEL_ENV: self.up_kernel} if self.up_kernel else {}

    def kernel_user_env(self):
        """AOS_USER_KERNEL from X/kernel/user.json's "node", read each time. A file written wrong stops no tool: it is
        left out, and the log says so once until the file is right or wrong in another way."""
        node, why = kernuser.own_node(self.proc)
        if why and why != getattr(self, 'user_file_why', ''):
            log(f'warning: {why}; its tools get no user node from it')
        self.user_file_why = why
        return {kernuser.NODE_ENV: node} if node else {}

    def user_node(self):
        """(the user node its tools reach, how it was found), in the order of the tools user_ask and user_notify
        (tool/lib/aos_tool/userask.py); ('', '') when there is none or it is this agent itself."""
        if not self.proc:
            return '', ''
        u = self.kernel_env().get(kernuser.NODE_ENV) or os.environ.get(kernuser.NODE_ENV, '')
        how = kernuser.NODE_ENV
        if not u.startswith('/'):
            u, how, d = '', 'nearest kernel/procs/user', self.proc
            while not u and d != os.path.dirname(d):
                d = os.path.dirname(d)
                p = os.path.join(d, 'kernel', 'procs', 'user')
                u = p if os.path.isdir(p) else ''
        if not u or os.path.realpath(u) == os.path.realpath(self.proc):
            return '', ''
        return u, how

    def user_node_line(self):
        """The line "agent status" adds for user_node(); '' when there is none."""
        u, how = self.user_node()
        return f'user-node {u} ({how})\n' if u else ''

    def kernel_open(self):
        """The kernel part is made only when needed and only once: on a start whose list has kernel (ext_load), or "X ext
        add kernel" while it runs (kernel_take_on, then kernel_serve). Taken off and back on while it runs ("Remove" in
        aos-spec/proc/kernel/as-kernel): the one taken off comes back, its names as they were ("Switch for saving the
        registry list" in aos-spec/proc/kernel/registry: with the registry off they are in its memory only; its
        X/kernel/conf.json is not read again). True = made (or brought back) now."""
        with self.cv:
            if self.kernel is None and self.proc:
                k = getattr(self, 'kernel_kept', None)
                if k is not None:
                    self.kernel_kept, k.closed = None, False
                    self.kernel = k
                else:
                    k = kernlib.Kernel(self.proc)     # makes X/kernel/procs/
                    k.use = kernuse.Use(k)      # "readings" at X
                    self.kernel = k
                return True
        return False

    def kernel_serve(self):
        """X/kernel/.sock, once: the start (ext_serve) and an "X ext add kernel" that came in on X/.sock before it can
        both get here; the second finds it served and leaves it (two binds at once failed with EADDRINUSE)."""
        with self.cv:
            if self.kernel is not None and not self.kernel.servers:
                self.kernel.serve()
            self.use_sign()

    def use_parts(self):
        """The parts besides the kernel's that have lines now: what the plugs at use_part say (llm; taken off and still
        finishing its calls: its lines still)."""
        return [p for p in agent_plug.call(self, self.PLUGS, 'use_part') if p is not None]

    def use_sign(self):
        """X/meta.json says that X answers the live format while it is a kernel or carries such a part (under self.cv, as
        every write of that file)."""
        if self.proc:
            on = self.kernel is not None or any(not p.stopping for p in self.use_parts())
            why = extdom.offer(extdom.meta_path(self.proc, 'X'), aos_use.FORMAT, on, os.path.join(self.proc, 'agent'))
            if why:
                log('warning: ' + why)

    def use_readings(self, k, parts, argv, out):
        """X readings ...: k (the kernel part, or None) and parts as they were when the call came."""
        t = aos_use.timeout(argv)
        res = k.use.now(t) if k is not None else []
        for p in parts:
            res += p.use_lines()
        out.write(''.join(res))
        return 0

    def kernel_wake(self):
        """On a start the procs it started wake before started is sent ("One more step when stopping and starting again"
        in aos-spec/proc/kernel/as-kernel)."""
        if self.kernel is not None:
            self.kernel.log(f'up: {self.proc} (the kernel of agent {self.proc})')
            self.kernel.wake_all()

    def kernel_told_stop(self):
        """SIGTERM (a signal handler): its kernel part counts what ends from now on as put to sleep by this stop."""
        k = self.kernel
        if k is not None:
            k.told_stop()

    def kernel_down(self):
        """On a stop the procs it started go to sleep, they wake when it starts again ("How to carry it" in
        aos-spec/proc/kernel/as-kernel)."""
        if self.kernel is not None:
            try:
                self.kernel.shutdown()
            except OSError as e:      # a full disk: they sleep all the same, the agent goes on stopping
                self.kernel.log(f'stopped, but the registry cannot be written ({e}): the list on disk is the old one')
