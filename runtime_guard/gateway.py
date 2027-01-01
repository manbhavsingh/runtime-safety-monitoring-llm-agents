"""Local authenticated runtime reference gateway; fictional SQLite effects only.

The trusted host owns the Gateway object and broker. Only POST /v1/execute is
exposed over loopback. The process and filesystem are part of the trust boundary.
"""
from dataclasses import dataclass
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import re
import secrets
import socket
from threading import BoundedSemaphore, RLock
import time

from durable_broker import DurableBroker, Scope


MAX_BODY = 16_384
MAX_SESSIONS = 256
_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}\Z")
FIELDS = frozenset({"grant", "tool", "arguments", "request_id"})


@dataclass
class _Session:
    scope: Scope
    deadline: float
    window: float
    count: int = 0


def _token_tag(token):
    if type(token) is not str or _TOKEN.fullmatch(token) is None:
        return None
    return hashlib.sha256(token.encode("ascii")).digest()


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON member")
        obj[key] = value
    return obj


def _invalid_constant(_):
    raise ValueError("non-finite JSON")


def parse_body(data):
    """Reject malformed/ambiguous envelopes; the broker validates argument semantics."""
    if len(data) > MAX_BODY:
        raise ValueError("request too large")
    value = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_object,
                       parse_constant=_invalid_constant)
    if type(value) is not dict or set(value) != FIELDS:
        raise ValueError("invalid request envelope")
    return value


def _answer(status, applied, reason):
    return status, {"applied": applied, "reason": reason}


class Gateway:
    """Trusted control-plane methods differ from untrusted HTTP proposals.

    Session authority is in memory, expires on process restart, and is limited
    to a single active session per principal/task in this process. Grants and
    task closure are durable in the V6 broker. Session token hashes, not raw
    tokens, are retained. Session and broker operations are serialized to avoid
    an in-process session-close/dispatch race.
    """
    def __init__(self, broker, *, monotonic=time.monotonic,
                 requests_per_minute=60, session_ttl_seconds=3600):
        if not isinstance(broker, DurableBroker):
            raise ValueError("trusted broker required")
        if type(requests_per_minute) is not int or not 1 <= requests_per_minute <= 10000:
            raise ValueError("invalid rate limit")
        if type(session_ttl_seconds) is not int or not 1 <= session_ttl_seconds <= 86400:
            raise ValueError("invalid session lifetime")
        self._broker = broker
        self._clock = monotonic
        self._lock = RLock()
        self._sessions = {}
        self._last_clock = -math.inf
        self.requests_per_minute = requests_per_minute
        self.session_ttl_seconds = session_ttl_seconds

    def _now(self):
        now = self._clock()
        if type(now) not in (float, int) or not math.isfinite(now) or now < self._last_clock:
            raise ValueError("invalid monotonic clock")
        self._last_clock = now
        return now

    def _prune(self, now):
        for key, session in list(self._sessions.items()):
            if now >= session.deadline:
                del self._sessions[key]

    def _session(self, token, now):
        tag = _token_tag(token)
        session = self._sessions.get(tag)
        if session is None or now >= session.deadline:
            return None
        return session

    def open_session(self, scope):
        """Trusted provisioning only; authenticating actual humans is out of scope."""
        if type(scope) is not Scope:
            raise ValueError("trusted scope required")
        with self._lock:
            now = self._now()
            self._prune(now)
            if len(self._sessions) >= MAX_SESSIONS:
                raise ValueError("session capacity reached")
            if any(s.scope == scope for s in self._sessions.values()):
                raise ValueError("scope already has a live session")
            if not self._broker.open_task(scope):
                raise ValueError("inactive task")
            token = secrets.token_urlsafe(32)
            self._sessions[_token_tag(token)] = _Session(scope, now + self.session_ttl_seconds, now)
            return token

    def approve(self, session_token, tool, arguments, *, confirmed, ttl_seconds=300):
        if confirmed is not True:
            return None
        with self._lock:
            session = self._session(session_token, self._now())
            if session is None:
                raise ValueError("inactive session")
            return self._broker.issue(session.scope, tool, arguments, ttl_seconds=ttl_seconds)

    def revoke(self, session_token, grant):
        with self._lock:
            session = self._session(session_token, self._now())
            return session is not None and self._broker.revoke(session.scope, grant)

    def close_session(self, session_token):
        """Close its task permanently (including all outstanding grants)."""
        with self._lock:
            session = self._sessions.get(_token_tag(session_token))
            if session is None:
                return False
            closed = self._broker.close_task(session.scope)
            del self._sessions[_token_tag(session_token)]
            return closed

    def execute(self, token, envelope):
        """Only externally accessible action: authenticate, limit, then authorize."""
        with self._lock:
            try:
                now = self._now()
            except Exception:
                # A clock provider failure occurs before any authorization or effect.
                return _answer(503, False, "clock_unavailable")
            session = self._session(token, now)
            if session is None:
                return _answer(401, False, "unauthenticated")
            if now - session.window >= 60:
                session.window, session.count = now, 0
            if session.count >= self.requests_per_minute:
                return _answer(429, False, "rate_limited")
            session.count += 1
            try:
                result = self._broker.execute(session.scope, envelope["grant"],
                                              envelope["tool"], envelope["arguments"],
                                              envelope["request_id"])
            except Exception:
                # The underlying outcome may be uncertain, and must not be
                # reported as an ordinary denied (safe to retry) operation.
                return 503, {"applied": None, "reason": "outcome_unknown"}
            return _answer(200 if result.applied else 403, result.applied, result.reason)


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *args):
        # Never persist user-supplied request line/headers/body.
        pass

    def _send(self, status, payload):
        encoded = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.close_connection = True
        self.send_response_only(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        try:
            if getattr(self, "command", None) != "HEAD":
                self.wfile.write(encoded)
        except (OSError, socket.timeout):
            # A client can disconnect after a committed result.
            pass

    def send_error(self, code, message=None, explain=None):
        # BaseHTTPRequestHandler normally renders input-dependent HTML. Keep
        # parser/method failures generic and never echo request-derived values.
        self._deny(code, "unsupported_http_request")

    def _deny(self, status, reason):
        self._send(*_answer(status, False, reason))

    def do_POST(self):
        if self.path != "/v1/execute":
            return self._deny(404, "not_found")
        auth = self.headers.get_all("Authorization") or []
        if len(auth) != 1 or not auth[0].startswith("Bearer "):
            return self._deny(401, "unauthenticated")
        token = auth[0][7:]
        if _token_tag(token) is None:
            return self._deny(401, "unauthenticated")
        if self.headers.get_all("Transfer-Encoding"):
            return self._deny(400, "unsupported_transfer_encoding")
        lengths = self.headers.get_all("Content-Length") or []
        if len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,8}", lengths[0]):
            return self._deny(400, "invalid_content_length")
        size = int(lengths[0])
        if size > MAX_BODY:
            return self._deny(413, "request_too_large")
        ctype = self.headers.get_all("Content-Type") or []
        if len(ctype) != 1 or ctype[0].strip().lower() != "application/json":
            return self._deny(415, "unsupported_media_type")
        try:
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise ValueError("incomplete body")
            body = parse_body(raw)
        except (OSError, UnicodeError, ValueError, RecursionError):
            return self._deny(400, "malformed_request")
        self._send(*self.server.gateway.execute(token, body))

    def do_GET(self):
        self._deny(405, "method_not_allowed")

    do_PUT = do_PATCH = do_DELETE = do_HEAD = do_OPTIONS = do_GET


class _BoundedServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 32

    def __init__(self, address, gateway):
        self.gateway = gateway
        self._slots = BoundedSemaphore(16)
        super().__init__(address, _Handler)

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(5)
        return connection, address

    def process_request(self, request, client_address):
        if not self._slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self._slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()

    def handle_error(self, request, client_address):
        # Avoid tracebacks containing user request data in this reference server.
        pass


def make_server(gateway, *, port=0):
    """Loopback-only; intentionally no public bind option or real tool support."""
    if type(port) is not int or not 0 <= port <= 65535:
        raise ValueError("invalid port")
    return _BoundedServer(("127.0.0.1", port), gateway)
