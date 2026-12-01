"""Failed logins per username, for the lockout (spec D7)."""


def add_failure(conn, username, at) -> None:
    conn.execute("INSERT INTO login_failures VALUES (?,?)",
                 (username, at.isoformat()))
    conn.commit()


def recent_failures(conn, username, since) -> int:
    # ISO strings in one timezone (UTC) compare in time order
    return conn.execute(
        "SELECT count(*) FROM login_failures WHERE username=? AND at>=?",
        (username, since.isoformat())).fetchone()[0]


def clear(conn, username) -> None:
    conn.execute("DELETE FROM login_failures WHERE username=?", (username,))
    conn.commit()
