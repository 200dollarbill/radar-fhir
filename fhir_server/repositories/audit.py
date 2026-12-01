"""The audit log (spec D9): who did what, when, and whether it came through
the Worker. Never holds a password, hash or token."""
import builtins
import json
from datetime import datetime, timezone

SECRET_KEYS = {"password", "password_hash", "token", "access_token"}


def record(conn, *, actor_id, actor, role, action, target="", detail=None,
           public=False) -> None:
    detail = detail or {}
    leaked = SECRET_KEYS & set(detail)
    if leaked:
        raise ValueError(f"audit detail must not hold {sorted(leaked)}")
    conn.execute(
        "INSERT INTO audit_log (at, actor_id, actor, role, action, target,"
        " detail, public) VALUES (?,?,?,?,?,?,?,?)",
        (datetime.now(timezone.utc).isoformat(timespec="seconds"), actor_id,
         actor, role, action, target or "", json.dumps(detail),
         1 if public else 0))
    conn.commit()


def list(conn, *, limit=50, before_id=None, actor=None, action=None):
    """Newest first. Page with before_id = the last id of the previous page."""
    where, args = [], []
    for column, value in (("id <", before_id), ("actor =", actor),
                          ("action =", action)):
        if value is not None:
            where.append(f"{column} ?")
            args.append(value)
    sql = "SELECT * FROM audit_log"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY id DESC LIMIT ?"
    rows = conn.execute(sql, (*args, int(limit))).fetchall()
    out = builtins.list()
    for r in rows:
        row = dict(r)
        row["detail"] = json.loads(row["detail"] or "{}")
        row["public"] = bool(row["public"])
        out.append(row)
    return out
