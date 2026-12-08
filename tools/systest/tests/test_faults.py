"""T3: the fault proxy keeps honest counts, and the shipped uploader (Node)
delivers every chunk once through loss."""
import asyncio
import socket

import pytest

from systest import client as client_mod
from systest import datasets, faults
from systest.proxy import FaultProxy
from systest.run import LocalServer


def _port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_proxy_counts_match():
    async def main():
        async def sink(reader, writer):  # reads a request, answers "ok"
            await reader.read(1024)
            writer.write(b"ok")
            await writer.drain()
            writer.close()
        server = await asyncio.start_server(sink, "127.0.0.1", 0)
        target = server.sockets[0].getsockname()[1]
        proxy = FaultProxy(_port(), "127.0.0.1", target, drop=0.5, delay_ms=0, reset=0.0, seed=7)
        await proxy.start()
        answers = 0
        for i in range(40):
            r, w = await asyncio.open_connection("127.0.0.1", proxy.listen_port)
            w.write(b"x" * (10 + i))
            await w.drain()
            data = await r.read(16)
            answers += data == b"ok"
            w.close()
        await proxy.stop()
        server.close()
        return proxy, answers
    proxy, answers = asyncio.run(main())
    c = proxy.counters()
    assert c["connections"] == 40
    assert c["bytes_in"] == c["forwarded_bytes"] + c["dropped_bytes"]
    assert c["dropped"] > 0 and answers == 40 - c["dropped"]


@pytest.fixture
def server(tmp_path):
    s = LocalServer(tmp_path / "faults.db")
    s.seed()
    s.start()
    yield s
    s.stop()


def setup(server):
    c = client_mod.Client(server.url)
    admin = c.login("admin", server.admin_password)
    ds = datasets.build(c, admin, "small", tag="t3")
    return c, admin, ds


def test_zero_loss_baseline(server):
    c, admin, ds = setup(server)
    out = faults.scenario(c, admin, ds, server, loss=0, delay_ms=0, chunks=4,
                          samples_per_chunk=100, label="Z0")
    assert out["stored"] == 4 and out["duplicates"] == 0
    assert out["driver"]["confirmed"] == 4 and out["driver"]["retries"] == 0
    assert out["proxy"]["dropped"] == 0


def test_loss_recovers_without_duplicates(server):
    c, admin, ds = setup(server)
    out = faults.scenario(c, admin, ds, server, loss=0.2, delay_ms=0, chunks=10,
                          samples_per_chunk=100, label="L20", seed=3)
    assert out["proxy"]["dropped"] > 0  # the loss really happened
    assert out["stored"] == 10 and out["duplicates"] == 0
    assert out["driver"]["retries"] >= out["proxy"]["dropped"]  # each drop is retried


def test_back_to_back_scenarios_count_only_their_own_chunks(server):
    """Two scenarios on the same patient: the second must not count the first."""
    c, admin, ds = setup(server)
    for label in ("A", "B"):
        out = faults.scenario(c, admin, ds, server, loss=0, delay_ms=0, chunks=3,
                              samples_per_chunk=50, label=label)
        assert out["stored"] == 3 and out["duplicates"] == 0 and out["pass"] is True
