import json
from urllib.parse import parse_qsl

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from ..auth import jwt as auth_jwt
from ..auth import policy
from ..auth.passwords import hash_password, verify_password
from ..repositories import accounts, audit, logins
from ..validation.issues import Issue
from ..validation.outcome import to_outcome

router = APIRouter(prefix="/auth", tags=["auth"])

_dummy = []


def _dummy_hash():
    """A hash to check unknown usernames against, so a wrong username takes as
    long as a wrong password (the timing must not reveal who exists)."""
    if not _dummy:
        _dummy.append(hash_password("prata-no-such-account"))
    return _dummy[0]


@router.post("/token")
async def token(request: Request):
    body = await _read_body(request)
    if not isinstance(body, dict):
        body = {}
    conn = request.app.state.conn
    username = str(body.get("username") or "")
    # Only logins through the Worker count towards a lockout, so nobody on the
    # internet can lock the owner out of their own laptop (spec D7).
    public = bool(request.headers.get("X-PRATA-Public"))
    acct = accounts.get_by_username(conn, username)

    def log(action):
        audit.record(conn, actor_id=acct["id"] if acct else None,
                     actor=username[:64], role=acct["role"] if acct else "",
                     action=action, public=public)

    if public and logins.recent_failures(
            conn, username, policy.now() - policy.WINDOW) >= policy.MAX_FAILURES:
        log("login_locked")
        return _refused()
    stored = acct["password_hash"] if acct else _dummy_hash()
    if not verify_password(str(body.get("password") or ""), stored) or not acct:
        if public:
            logins.add_failure(conn, username, policy.now())
        log("login_failed")
        return _refused()
    logins.clear(conn, username)
    log("login")
    principal = auth_jwt.Principal(kind=acct["role"], account_id=acct["id"],
                                   role=acct["role"], ref=acct["subject_ref"])
    settings = request.app.state.settings
    return {"access_token": auth_jwt.create_token(settings, principal),
            "token_type": "Bearer",
            "expires_in": settings.jwt_ttl_seconds}


def _refused():
    # One answer for a wrong password, an unknown user and a locked user, so
    # the answer never tells which usernames exist or are locked.
    return JSONResponse(status_code=401,
                        content=to_outcome([Issue(
                            code="security",
                            details_text="Nama pengguna atau kata sandi salah",
                            rule_number=20007)]),
                        media_type="application/fhir+json")


async def _read_body(request: Request):
    ct = request.headers.get("content-type", "")
    raw = await request.body()
    if "application/x-www-form-urlencoded" in ct:
        return dict(parse_qsl(raw.decode()))
    try:
        return json.loads(raw) if raw else {}
    except (ValueError, UnicodeDecodeError):
        return {}
