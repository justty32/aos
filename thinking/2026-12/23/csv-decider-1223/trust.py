"""The trust keeper: one folder that holds each worker's balance, version in use and pending question, changed under one lock."""

import contextlib
import fcntl
import json
import os
import pathlib
import sys
import time

sys.dont_write_bytecode = True

POLICY = {"prices": {"first": 0, "task": 1, "model": 1, "tools": 1, "source": 1}, "on_bad_change": "as-usual"}
ON_BAD = ("as-usual", "suspend", "zero")


class TrustError(Exception):
    """code is the exit code of the command table; 3 = a keeper file cannot be read."""

    def __init__(self, code, message, reason="", **facts):
        super().__init__(message)
        # reason and facts let a caller word the same failure in another language
        self.code, self.message, self.reason, self.facts = code, message, reason, facts


def _whole(n):
    return type(n) is int and n >= 0


def _price(policy, keys):
    unknown = [k for k in keys if k not in policy["prices"]]
    if unknown:
        raise TrustError(2, "no price for key: " + ", ".join(unknown), "unknown_key", keys=", ".join(unknown))
    return sum(policy["prices"][k] for k in set(keys))


def _no_first_over(keys, in_use):
    # else a later change could be bought at the price of a first version
    if "first" in keys and in_use is not None:
        raise TrustError(2, f"'first' is only for a first version; {in_use} is in use")


def _adopt(w, run, keys, price):
    # no changed key = newer numbers of the same version: nothing to roll back to, and a question still holds
    pending, kept = w["pending"], None
    if not keys and pending and pending["run"] != run:
        kept = {**pending, "over": run} if pending["over"] == w["in_use"] else pending
    if w["in_use"] is not None and keys:
        w["before"].append(w["in_use"])
    w["balance"] -= price
    w["in_use"], w["pending"] = run, kept


def _other_in_use(in_use, over):
    return TrustError(6, f"another version is in use by now: {in_use} (judged against {over})", "other_in_use",
                      in_use=in_use)


def _name(x):
    return x is None or isinstance(x, str)


def _names(x):
    return isinstance(x, list) and all(isinstance(n, str) for n in x)


def _sound(w):
    """Whether a worker's entry in state.json has every field in its kind."""
    try:
        p = w["pending"]
        return (_whole(w["balance"]) and _whole(w["asks"]) and type(w["suspended"]) is bool
                and _name(w["in_use"]) and _names(w["before"])
                and (p is None or (isinstance(p["run"], str) and _names(p["keys"]) and _name(p["over"])
                                   and type(p["asked_at"]) in (int, float))))
    except (KeyError, TypeError):
        return False


class Keeper:
    def __init__(self, dir, who):
        self.dir, self.who = pathlib.Path(dir).expanduser(), who

    @contextlib.contextmanager
    def _locked(self):
        """Yields (policy, this worker's state, log); state and log are written only if the body does not raise."""
        try:
            self.dir.mkdir(parents=True, exist_ok=True)
            with open(self.dir / "lock", "a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                policy = self._policy()
                state = self._state()
                worker = state["workers"].get(self.who, {
                    "balance": 0, "in_use": None, "before": [], "pending": None, "asks": 0, "suspended": False})
                if not _sound(worker):
                    raise TrustError(3, f"broken {self.dir / 'state.json'}: the entry of {self.who} is damaged", "file")
                lines = []
                yield policy, worker, lines.append
                if lines:
                    state["workers"][self.who] = worker
                    self._write(state, lines)
        except OSError as e:
            raise TrustError(3, f"keeper folder {self.dir}: {e}", "file") from e

    def _write(self, state, lines):
        # opened first: a log that cannot be written must change nothing
        log = open(self.dir / "log.jsonl", "a")
        try:
            self._replace("state.json", state)
        except BaseException:
            log.close()
            raise
        try:
            with log:
                for line in lines:
                    log.write(json.dumps({"at": round(time.time(), 3), "who": self.who, **line}) + "\n")
        except OSError as e:
            # the act is done: calling it a failure would be untrue
            print(f"warning: done, but {self.dir / 'log.jsonl'} could not be written: {e}", file=sys.stderr)

    def _replace(self, name, value):
        tmp = self.dir / (name + ".tmp")
        with open(tmp, "w") as f:
            f.write(json.dumps(value, indent=1) + "\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, self.dir / name)

    def _policy(self):
        path = self.dir / "policy.json"
        if not path.exists():
            self._replace("policy.json", POLICY)
        try:
            policy = json.loads(path.read_text())
            if not all(_whole(n) for n in policy["prices"].values()):
                raise ValueError("prices must be whole numbers, 0 or more")
            if policy["on_bad_change"] not in ON_BAD:
                raise ValueError("on_bad_change must be one of " + ", ".join(ON_BAD))
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            raise TrustError(3, f"broken {path}: {e!r}", "file") from e
        return policy

    def _state(self):
        path = self.dir / "state.json"
        if not path.exists():
            return {"workers": {}}
        try:
            state = json.loads(path.read_text())
            if not isinstance(state["workers"], dict):
                raise ValueError("workers is not an object")
        except (ValueError, KeyError, TypeError) as e:
            raise TrustError(3, f"broken {path}: {e!r}", "file") from e
        return state

    def show(self):
        with self._locked() as (_, w, _log):
            return {"who": self.who, **w}

    def price(self, keys):
        with self._locked() as (policy, _, _log):
            return {"price": _price(policy, keys)}

    def adopt(self, *, run, keys, over):
        with self._locked() as (policy, w, log):
            price = _price(policy, keys)
            if over != w["in_use"]:
                raise _other_in_use(w["in_use"], over)
            if w["suspended"] and keys:
                raise TrustError(5, "changes are suspended after a bad one; a grant lifts it")
            _no_first_over(keys, w["in_use"])
            if price > w["balance"]:
                raise TrustError(4, f"too little trust: this costs {price}, the balance is {w['balance']}")
            _adopt(w, run, keys, price)
            done = {"run": run, "price": price, "balance": w["balance"]}
            log({"act": "adopt", "keys": list(keys), "over": over, **done})
            return {"who": self.who, "in_use": run, **done}

    def ask(self, *, run, keys, over):
        with self._locked() as (policy, w, log):
            price = _price(policy, keys)
            if over != w["in_use"]:
                raise _other_in_use(w["in_use"], over)
            _no_first_over(keys, over)
            w["pending"] = {"run": run, "keys": list(keys), "over": over, "asked_at": round(time.time(), 3)}
            w["asks"] += 1
            log({"act": "ask", "run": run, "keys": list(keys), "over": over, "price": price, "balance": w["balance"]})
            return {"who": self.who, "pending": w["pending"], "price": price, "balance": w["balance"],
                    "asks": w["asks"]}

    def grant(self, n, run=None):
        """Adds n. Only with `run`, and only while that is the pending question, is anything adopted."""
        if not _whole(n):
            raise TrustError(2, "grant takes a whole number, 0 or more", "number")
        with self._locked() as (policy, w, log):
            line, result = {"act": "grant", "n": n}, {"who": self.who, "adopted": None}
            if run is not None:
                pending = w["pending"]
                if not pending or pending["run"] != run:
                    raise TrustError(6, f"the question about {run} is not waiting any more", "not_waiting", run=run)
                if pending["over"] != w["in_use"]:
                    raise _other_in_use(w["in_use"], pending["over"])
                price = _price(policy, pending["keys"])
                if price > w["balance"] + n:
                    raise TrustError(6, f"the price is now {price}, the balance is {w['balance']}", "price_now",
                                     price=price, balance=w["balance"])
            w["balance"] += n
            w["suspended"] = False
            if run is not None:
                _adopt(w, run, pending["keys"], price)
                result["adopted"] = run
                line.update(adopted=run, price=price, answered_after_s=round(time.time() - pending["asked_at"], 3))
            result["balance"] = line["balance"] = w["balance"]
            result["waiting"] = w["pending"] and w["pending"]["run"]
            log(line)
            return result

    def refuse(self, run=None):
        with self._locked() as (_, w, log):
            pending = w["pending"]
            if run is not None and (not pending or pending["run"] != run):
                raise TrustError(1, f"the question about {run} is not waiting any more", "not_waiting", run=run)
            if not pending:
                raise TrustError(1, "nothing is pending", "nothing_pending")
            w["pending"] = None
            log({"act": "refuse", "run": pending["run"], "answered_after_s": round(time.time() - pending["asked_at"], 3)})
            return {"who": self.who, "refused": pending["run"], "in_use": w["in_use"], "balance": w["balance"]}

    def bad(self):
        with self._locked() as (policy, w, log):
            if not w["before"]:
                raise TrustError(1, "there is no version before the one in use", "nothing_before")
            was, w["in_use"] = w["in_use"], w["before"].pop()
            then = policy["on_bad_change"]
            if then == "suspend":
                w["suspended"] = True
            elif then == "zero":
                w["balance"] = 0
            done = {"was": was, "in_use": w["in_use"], "on_bad_change": then,
                    "balance": w["balance"], "suspended": w["suspended"]}
            log({"act": "bad", **done})
            return {"who": self.who, **done}
