"""HTTP client for the campaign: one call at a time, each timed on the client
only (no server clocks, so clock skew cannot distort latency)."""
import time

import httpx


class Client:
    def __init__(self, base_url, *, public=False, http=None, timeout=30.0):
        """public=True sends X-PRATA-Public: 1, as the Worker does, so local
        runs exercise the internet-only rules (login lockout, audit source).
        http: an httpx.Client to use (tests pass the app's TestClient)."""
        self.base_url = base_url.rstrip("/")
        self.public = public
        self.http = http or httpx.Client(timeout=timeout)
        self.last_ms = None
        self.calls = []

    def request(self, method, path, *, token=None, json=None, headers=None, content=None):
        h = dict(headers or {})
        if self.public:
            h.setdefault("X-PRATA-Public", "1")
        if token:
            h.setdefault("Authorization", f"Bearer {token}")
        start = time.perf_counter()
        error = None
        try:
            r = self.http.request(method, self.base_url + path, json=json, headers=h,
                                  content=content)
        except httpx.HTTPError as exc:
            error, r = type(exc).__name__, None
        self.last_ms = (time.perf_counter() - start) * 1000
        self.calls.append({"method": method, "path": path, "ms": self.last_ms,
                           "status": r.status_code if r is not None else None,
                           "error": error})
        if r is None:
            raise ConnectionError(error)
        return r

    def get(self, path, token=None, **kw):
        return self.request("GET", path, token=token, **kw)

    def post(self, path, token=None, json=None, **kw):
        return self.request("POST", path, token=token, json=json, **kw)

    def put(self, path, token=None, json=None, **kw):
        return self.request("PUT", path, token=token, json=json, **kw)

    def delete(self, path, token=None, **kw):
        return self.request("DELETE", path, token=token, **kw)

    def login(self, username, password):
        r = self.post("/auth/token", json={"username": username, "password": password})
        if r.status_code != 200:
            raise PermissionError(f"login {username}: HTTP {r.status_code}")
        return r.json()["access_token"]
