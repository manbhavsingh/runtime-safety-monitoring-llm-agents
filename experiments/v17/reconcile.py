"""Trusted local read-only recovery for V8/V14 fictional effects.

This is NOT an agent tool, authorization step, or retry mechanism. The host
supplies an independently trusted scope and the exact original proposal.
"""
from contextlib import closing
from dataclasses import dataclass
import hmac
from pathlib import Path
import sqlite3
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/"runtime_guard"))
sys.path.insert(0,str(HERE.parent/"v14"))
from durable_broker import Scope,_argument_tag,_parse_call,_tag
from review_flow import freeze,effect_key

@dataclass(frozen=True)
class Observation:
    status:str
    applied:bool|None
    reason:str

def unknown(reason):
    return Observation("unknown",None,reason)

def reconcile(database,scope,proposal):
    """Historical read; no conclusion of nonexecution and no authorization."""
    try:
        if type(scope) is not Scope:
            return unknown("invalid_scope")
        p=freeze(proposal)
        tool="counter.add"
        encoded,_=_parse_call(tool,{"key":effect_key(p),"delta":1})
        uri=Path(database).resolve().as_uri()+"?mode=ro"
        with closing(sqlite3.connect(uri,uri=True,timeout=2,isolation_level=None)) as conn:
            conn.execute("PRAGMA query_only=ON")
            conn.execute("BEGIN")
            if conn.execute("PRAGMA user_version").fetchone()[0]!=2:
                return unknown("unsupported_database")
            meta=conn.execute("SELECT secret FROM broker_meta WHERE singleton=1").fetchone()
            if meta is None or type(meta[0]) is not bytes or len(meta[0])!=32:
                return unknown("invalid_metadata")
            secret=meta[0]
            request=_tag(secret,"request",p["request_id"])
            row=conn.execute("""
                SELECT g.tool,g.argument_tag,g.status
                FROM completed_requests c LEFT JOIN grants g
                  ON g.token_tag=c.token_tag AND g.principal=c.principal AND g.task=c.task
                WHERE c.principal=? AND c.task=? AND c.request_tag=?
                """,(scope.principal,scope.task,request)).fetchone()
            if row is None:
                return unknown("no_commit_record")
            if row[2]!="consumed" or type(row[1]) is not str:
                return unknown("inconsistent_commit_record")
            expectation=_argument_tag(secret,tool,encoded)
            if row[0]!=tool or not hmac.compare_digest(row[1],expectation):
                return Observation("conflict",None,"request_id_used_for_other_effect")
            return Observation("committed",True,"exact_commit_record")
    except (ValueError,TypeError,OSError,sqlite3.Error,RuntimeError,RecursionError,OverflowError):
        return unknown("reconciliation_unavailable")
