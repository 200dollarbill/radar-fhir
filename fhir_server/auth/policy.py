"""Password rule (spec D8) and login lockout settings (spec D7)."""
import re
from datetime import datetime, timedelta, timezone

MIN_LENGTH = 10
MAX_FAILURES = 5
WINDOW = timedelta(minutes=15)
USERNAME = re.compile(r"[A-Za-z0-9._-]{3,32}")


def now() -> datetime:
    """The clock the lockout reads; tests move it."""
    return datetime.now(timezone.utc)


def check_password(username: str, password: str) -> str | None:
    """None if the password is acceptable, else the reason (Indonesian)."""
    if len(password) < MIN_LENGTH:
        return f"Kata sandi minimal {MIN_LENGTH} karakter."
    if password == username:
        return "Kata sandi tidak boleh sama dengan nama pengguna (username)."
    return None
