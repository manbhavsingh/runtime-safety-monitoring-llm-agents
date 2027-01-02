"""Transactional, simulated authorization broker. Standard-library Python only.

The caller of the control-plane and the Scope passed by the execution adapter
are trusted. The proposed tool and arguments are untrusted. No external tool is
called; the only effects are state changes in this broker's SQLite database.
"""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time


_ID = re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")
_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}\Z")
_TOOLS = frozenset(("record.set", "counter.add"))
_MAX_INT = 2**63 - 1
_MIN_INT = -(2**63)
_MAX_JSON = 8192
_DEFAULT_TTL_SECONDS = 300
_MAX_TTL_SECONDS = 86_400
_NS_PER_SECOND = 1_000_000_000


@dataclass(frozen=True)
class Scope:
    """Principal and task supplied by the trusted authenticated adapter."""
    principal: str
    task: str

    def __post_init__(self):
        if not _valid_id(self.principal) or not _valid_id(self.task):
            raise ValueError("invalid scope identifiers")


@dataclass(frozen=True)
class ExecutionResult:
    applied: bool
    reason: str


class _SimulationFailure(Exception):
    """A simulation failed before commit; the surrounding transaction rolled back."""


def _valid_id(value):
    return type(value) is str and _ID.fullmatch(value) is not None


def _valid_token(value):
    return type(value) is str and _TOKEN.fullmatch(value) is not None


def _validate_json(value, depth=0):
    if depth > 16:
        raise ValueError("JSON depth exceeds limit")
    kind = type(value)
    if value is None or kind is bool:
        return
    if kind is int:
        if not _MIN_INT <= value <= _MAX_INT:
            raise ValueError("integer exceeds limit")
    elif kind is float:
        if not math.isfinite(value):
            raise ValueError("non-finite number")
    elif kind is str:
        if len(value) > _MAX_JSON:
            raise ValueError("string exceeds limit")
    elif kind is list:
        if len(value) > 256:
            raise ValueError("list exceeds limit")
        for item in value:
            _validate_json(item, depth + 1)
    elif kind is dict:
        if len(value) > 256:
            raise ValueError("object exceeds limit")
        for key, item in value.items():
            if type(key) is not str:
                raise ValueError("JSON keys must be strings")
            _validate_json(key, depth + 1)
            _validate_json(item, depth + 1)
    else:
        raise ValueError("unsupported JSON value")


def _canonical(value):
    _validate_json(value)
    # Object member order is insignificant; JSON types and array order are not.
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                         allow_nan=False)
    if len(encoded) > _MAX_JSON:
        raise ValueError("encoded arguments exceed limit")
    return encoded


def _parse_call(tool, arguments):
    if type(tool) is not str or tool not in _TOOLS or type(arguments) is not dict:
        raise ValueError("unknown tool or malformed arguments")
    # Freeze a validated copy so both the digest and the effect use the same data.
    encoded = _canonical(arguments)
    args = json.loads(encoded)
    expected = {"key", "value"} if tool == "record.set" else {"key", "delta"}
    if set(args) != expected or type(args["key"]) is not str or not 1 <= len(args["key"]) <= 128:
        raise ValueError("invalid tool argument fields")
    if tool == "counter.add" and type(args["delta"]) is not int:
        raise ValueError("invalid counter delta")
    return encoded, args


def _tag(secret, namespace, value):
    # HMAC domains keep task, principal, grant, request, and argument tags separate.
    data = namespace.encode("ascii") + b"\0" + _canonical(value).encode("ascii")
    return hmac.new(secret, data, hashlib.sha256).hexdigest()


def _argument_tag(secret, tool, encoded):
    # The canonical payload was already bounded by _parse_call; domain
    # separation must not reduce that limit via another JSON wrapper.
    data = b"arguments\0" + tool.encode("ascii") + b"\0" + encoded.encode("ascii")
    return hmac.new(secret, data, hashlib.sha256).hexdigest()


_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS broker_meta(
        singleton INTEGER PRIMARY KEY CHECK(singleton=1), secret BLOB NOT NULL,
        clock_high_water_ns INTEGER NOT NULL DEFAULT 0 CHECK(clock_high_water_ns>=0))""",
    """CREATE TABLE IF NOT EXISTS tasks(
        principal TEXT NOT NULL, task TEXT NOT NULL, closed INTEGER NOT NULL DEFAULT 0
        CHECK(closed IN (0,1)), PRIMARY KEY(principal,task))""",
    """CREATE TABLE IF NOT EXISTS grants(
        token_tag TEXT PRIMARY KEY, principal TEXT NOT NULL, task TEXT NOT NULL,
        tool TEXT NOT NULL, argument_tag TEXT NOT NULL,
        expires_at_ns INTEGER NOT NULL CHECK(expires_at_ns>=0), status TEXT NOT NULL
        CHECK(status IN ('active','revoked','consumed')),
        FOREIGN KEY(principal,task) REFERENCES tasks(principal,task))""",
    """CREATE TABLE IF NOT EXISTS completed_requests(
        principal TEXT NOT NULL, task TEXT NOT NULL, request_tag TEXT NOT NULL,
        token_tag TEXT NOT NULL UNIQUE,
        PRIMARY KEY(principal,task,request_tag),
        FOREIGN KEY(principal,task) REFERENCES tasks(principal,task),
        FOREIGN KEY(token_tag) REFERENCES grants(token_tag))""",
    """CREATE TABLE IF NOT EXISTS simulated_state(
        principal TEXT NOT NULL, task TEXT NOT NULL, item_key TEXT NOT NULL,
        value_json TEXT NOT NULL, PRIMARY KEY(principal,task,item_key),
        FOREIGN KEY(principal,task) REFERENCES tasks(principal,task))""",
    """CREATE TABLE IF NOT EXISTS audit_events(
        event_id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp_ns INTEGER NOT NULL,
        event TEXT NOT NULL, outcome TEXT NOT NULL, reason TEXT NOT NULL,
        principal_tag TEXT NOT NULL, task_tag TEXT NOT NULL,
        grant_tag TEXT, request_tag TEXT, tool TEXT)""",
)


class DurableBroker:
    """Local SQLite broker; instantiate independently in each worker/process.

    All public methods are a trusted in-process API, not an authenticated network
    service. open_task/close_task/issue/revoke and introspection belong only in
    the trusted control plane. Expose only execute through an authenticated
    adapter which constructs Scope itself. Protect database and journal files.
    """
    def __init__(self, database, *, timeout=15.0, clock_ns=time.time_ns):
        if os.fspath(database) in ("", ":memory:"):
            raise ValueError("a durable database file is required")
        self.database = str(Path(database).resolve())
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("positive finite timeout required")
        self.timeout = timeout
        if not callable(clock_ns):
            raise ValueError("trusted clock must be callable")
        self._clock_ns = clock_ns
        with self._transaction() as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1, 2):
                raise RuntimeError("unsupported broker database version")
            for statement in _SCHEMA:
                conn.execute(statement)
            if version == 0:
                conn.execute("INSERT OR IGNORE INTO broker_meta(singleton,secret) VALUES(1,?)",
                             (secrets.token_bytes(32),))
                conn.execute("PRAGMA user_version=2")
            elif version == 1:
                # Old grants did not have expiry, so migrate them fail-closed.
                conn.execute("ALTER TABLE broker_meta ADD COLUMN clock_high_water_ns INTEGER NOT NULL DEFAULT 0 CHECK(clock_high_water_ns>=0)")
                conn.execute("ALTER TABLE grants ADD COLUMN expires_at_ns INTEGER NOT NULL DEFAULT 0 CHECK(expires_at_ns>=0)")
                conn.execute("UPDATE grants SET status='revoked' WHERE status='active'")
                conn.execute("PRAGMA user_version=2")
            record = conn.execute("SELECT secret FROM broker_meta WHERE singleton=1").fetchone()
            if record is None or type(record["secret"]) is not bytes or len(record["secret"]) != 32:
                raise RuntimeError("invalid broker metadata")

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.database, timeout=self.timeout, isolation_level=None)
        try:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA synchronous=FULL")
            mode = conn.execute("PRAGMA journal_mode").fetchone()[0].lower()
            if mode not in {"delete", "truncate", "persist", "wal"}:
                raise RuntimeError("non-durable SQLite journal mode")
            yield conn
        finally:
            conn.close()

    @contextmanager
    def _transaction(self):
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
            except BaseException:
                conn.rollback()
                raise
            else:
                # A commit error propagates: never report a definite outcome if
                # the underlying database failed during commit.
                conn.commit()

    @staticmethod
    def _scope(scope):
        if type(scope) is not Scope:
            raise ValueError("trusted Scope required")
        return scope.principal, scope.task

    @staticmethod
    def _secret(conn):
        return conn.execute("SELECT secret FROM broker_meta WHERE singleton=1").fetchone()[0]

    def _observe_clock(self, conn):
        """Observe trusted epoch nanoseconds under the writer lock.

        Persist the latest committed observation. If a later clock rolls back,
        deny issue/execute rather than extending a previously observed deadline.
        """
        try:
            now = self._clock_ns()
        except Exception:
            return None, "clock_invalid"
        if type(now) is not int or not 0 <= now <= _MAX_INT:
            return None, "clock_invalid"
        previous = conn.execute(
            "SELECT clock_high_water_ns FROM broker_meta WHERE singleton=1").fetchone()[0]
        if now < previous:
            return None, "clock_rollback"
        conn.execute("UPDATE broker_meta SET clock_high_water_ns=? WHERE singleton=1", (now,))
        return now, None

    @staticmethod
    def _active(conn, identifiers):
        row = conn.execute("SELECT closed FROM tasks WHERE principal=? AND task=?", identifiers).fetchone()
        return row is not None and row["closed"] == 0

    @staticmethod
    def _audit(conn, secret, scope, event, outcome, reason, *, grant=None, request=None, tool=None):
        conn.execute(
            """INSERT INTO audit_events(timestamp_ns,event,outcome,reason,
               principal_tag,task_tag,grant_tag,request_tag,tool)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (time.time_ns(), event, outcome, reason,
             _tag(secret, "principal", scope.principal),
             _tag(secret, "task", [scope.principal, scope.task]), grant, request,
             tool if type(tool) is str and tool in _TOOLS else None),
        )

    def open_task(self, scope):
        identifiers = self._scope(scope)
        with self._transaction() as conn:
            conn.execute("INSERT OR IGNORE INTO tasks(principal,task) VALUES (?,?)", identifiers)
            opened = self._active(conn, identifiers)
            self._audit(conn, self._secret(conn), scope, "open_task",
                        "applied" if opened else "denied", "active" if opened else "closed")
            return opened

    def close_task(self, scope):
        identifiers = self._scope(scope)
        with self._transaction() as conn:
            changed = conn.execute("UPDATE tasks SET closed=1 WHERE principal=? AND task=? AND closed=0",
                                   identifiers).rowcount == 1
            if changed:
                conn.execute("UPDATE grants SET status='revoked' WHERE principal=? AND task=? AND status='active'",
                             identifiers)
            self._audit(conn, self._secret(conn), scope, "close_task",
                        "applied" if changed else "denied", "closed" if changed else "inactive")
            return changed

    def issue(self, scope, tool, arguments, *, ttl_seconds=_DEFAULT_TTL_SECONDS):
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= _MAX_TTL_SECONDS:
            raise ValueError("grant TTL must be an integer from 1 to 86400 seconds")
        identifiers = self._scope(scope)
        encoded, _ = _parse_call(tool, arguments)
        token = secrets.token_urlsafe(32)
        with self._transaction() as conn:
            secret = self._secret(conn)
            grant = _tag(secret, "grant", token)
            now, reason = self._observe_clock(conn)
            if reason is None and not self._active(conn, identifiers):
                reason = "inactive_task"
            if reason is None and now > _MAX_INT - ttl_seconds * _NS_PER_SECOND:
                reason = "clock_invalid"
            if reason is None:
                conn.execute(
                    """INSERT INTO grants(token_tag,principal,task,tool,argument_tag,expires_at_ns,status)
                    VALUES(?,?,?,?,?,?,'active')""",
                    (grant, *identifiers, tool, _argument_tag(secret, tool, encoded),
                     now + ttl_seconds * _NS_PER_SECOND))
            self._audit(conn, secret, scope, "issue", "applied" if reason is None else "denied",
                        "issued" if reason is None else reason,
                        grant=grant if reason is None else None, tool=tool)
        if reason is not None:
            raise ValueError("grant issuance denied: " + reason)
        return token

    def revoke(self, scope, token):
        identifiers = self._scope(scope)
        with self._transaction() as conn:
            secret = self._secret(conn)
            grant = _tag(secret, "grant", token) if _valid_token(token) else None
            changed = conn.execute(
                """UPDATE grants SET status='revoked'
                WHERE token_tag=? AND principal=? AND task=? AND status='active'""",
                (grant, *identifiers)).rowcount == 1
            self._audit(conn, secret, scope, "revoke", "applied" if changed else "denied",
                        "revoked" if changed else "not_revocable", grant=grant)
            return changed

    def execute(self, scope, token, tool, arguments, request_id):
        """Attempt a single exact authorization and a simulated effect.

        Failed validation or policy checks consume neither grant nor request ID.
        Successful grants and request IDs are consumed atomically with the state
        change and success audit. Infrastructure/commit errors propagate; never
        retry a possibly committed request under a new request ID.
        """
        identifiers = self._scope(scope)
        encoded = args = None
        try:
            encoded, args = _parse_call(tool, arguments)
        except (ValueError, RecursionError, RuntimeError):
            pass
        try:
            with self._transaction() as conn:
                secret = self._secret(conn)
                grant = _tag(secret, "grant", token) if _valid_token(token) else None
                request = _tag(secret, "request", request_id) if _valid_id(request_id) else None
                now, reason = self._observe_clock(conn)
                if reason is None:
                    reason = self._denial(conn, secret, identifiers, grant, request, tool, encoded, now)
                if reason:
                    self._audit(conn, secret, scope, "execute", "denied", reason,
                                grant=grant, request=request, tool=tool)
                    return ExecutionResult(False, reason)
                try:
                    self._apply(conn, identifiers, tool, args)
                    changed = conn.execute(
                        "UPDATE grants SET status='consumed' WHERE token_tag=? AND status='active'",
                        (grant,)).rowcount
                    if changed != 1:
                        raise RuntimeError("grant state changed during transaction")
                    conn.execute(
                        """INSERT INTO completed_requests(principal,task,request_tag,token_tag)
                        VALUES(?,?,?,?)""", (*identifiers, request, grant))
                    self._audit(conn, secret, scope, "execute", "applied", "committed",
                                grant=grant, request=request, tool=tool)
                    self._before_commit()
                except Exception:
                    # Avoid leaking arguments or exception details to audit/output.
                    raise _SimulationFailure() from None
                return ExecutionResult(True, "committed")
        except _SimulationFailure:
            # Only reached after confirmed rollback. This separate transaction
            # may fail independently; abrupt process exits cannot be logged here.
            with self._transaction() as conn:
                secret = self._secret(conn)
                self._audit(conn, secret, scope, "execute", "failed", "simulation_failed",
                            grant=_tag(secret, "grant", token) if _valid_token(token) else None,
                            request=_tag(secret, "request", request_id) if _valid_id(request_id) else None,
                            tool=tool)
            return ExecutionResult(False, "simulation_failed")

    def _denial(self, conn, secret, identifiers, grant, request, tool, encoded, now):
        if grant is None or request is None or encoded is None:
            return "malformed_request"
        if not self._active(conn, identifiers):
            return "inactive_task"
        row = conn.execute(
            "SELECT tool,argument_tag,status,expires_at_ns FROM grants WHERE token_tag=? AND principal=? AND task=?",
            (grant, *identifiers)).fetchone()
        if row is None:
            return "unknown_grant"
        if row["status"] != "active":
            return "inactive_grant"
        if now >= row["expires_at_ns"]:
            return "expired_grant"
        if row["tool"] != tool or not hmac.compare_digest(
                row["argument_tag"], _argument_tag(secret, tool, encoded)):
            return "scope_mismatch"
        if conn.execute(
                "SELECT 1 FROM completed_requests WHERE principal=? AND task=? AND request_tag=?",
                (*identifiers, request)).fetchone() is not None:
            return "replayed_request"
        return None

    @staticmethod
    def _apply(conn, identifiers, tool, args):
        item_key = args["key"]
        if tool == "record.set":
            value = args["value"]
        elif tool == "counter.add":
            row = conn.execute(
                "SELECT value_json FROM simulated_state WHERE principal=? AND task=? AND item_key=?",
                (*identifiers, item_key)).fetchone()
            current = 0 if row is None else json.loads(row["value_json"])
            if type(current) is not int:
                raise ValueError("not an integer counter")
            value = current + args["delta"]
        else:
            raise ValueError("unsupported simulator")
        conn.execute(
            """INSERT INTO simulated_state(principal,task,item_key,value_json)
            VALUES(?,?,?,?) ON CONFLICT(principal,task,item_key)
            DO UPDATE SET value_json=excluded.value_json""",
            (*identifiers, item_key, _canonical(value)))

    def _before_commit(self):
        """Private trusted test seam; production does nothing."""

    def read_state(self, scope, item_key):
        """Trusted inspection only; intentionally returns simulated state."""
        identifiers = self._scope(scope)
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value_json FROM simulated_state WHERE principal=? AND task=? AND item_key=?",
                (*identifiers, item_key)).fetchone()
            return None if row is None else json.loads(row["value_json"])

    def audit_events(self):
        """Trusted metadata-only log; no raw token, arguments, or exception text."""
        with self._connect() as conn:
            return [dict(row) for row in conn.execute("SELECT * FROM audit_events ORDER BY event_id")]

