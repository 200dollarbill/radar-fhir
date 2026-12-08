"""A fault-injecting TCP proxy (spec C2) between the uploader and the server.

Each connection gets one fate, drawn from a seeded generator:
- reset: the connection is aborted at once;
- drop request (half of `drop`): the request is read and thrown away;
- lose response (other half): the request reaches the server, the answer is
  thrown away (the server stored it, the client never hears: the case that
  could make a duplicate);
- pass, with `delay_ms` of added latency once in each direction (before the
  first forwarded segment), like a slower network path.
Counters let the report show what the proxy itself did, so loss caused by the
proxy is never blamed on the system: bytes_in = forwarded_bytes + dropped_bytes
for the client-to-server direction."""
import asyncio
import random
import threading


class FaultProxy:
    def __init__(self, listen_port, target_host, target_port, *, drop=0.0, delay_ms=0,
                 reset=0.0, seed=1):
        self.listen_port, self.target = listen_port, (target_host, target_port)
        self.drop, self.delay, self.reset = drop, delay_ms / 1000, reset
        self.rng = random.Random(seed)
        self.c = {"connections": 0, "bytes_in": 0, "forwarded_bytes": 0, "dropped_bytes": 0,
                  "dropped": 0, "dropped_requests": 0, "lost_responses": 0, "resets": 0,
                  "upstream_failures": 0}
        self.server = None

    def counters(self):
        return dict(self.c)

    async def start(self):
        self.server = await asyncio.start_server(self._handle, "127.0.0.1", self.listen_port)

    async def stop(self):
        if self.server:
            self.server.close()
            await self.server.wait_closed()

    async def _drain_and_drop(self, reader):
        while True:
            try:
                data = await asyncio.wait_for(reader.read(65536), 0.3)
            except asyncio.TimeoutError:
                return
            if not data:
                return
            self.c["bytes_in"] += len(data)
            self.c["dropped_bytes"] += len(data)

    async def _handle(self, creader, cwriter):
        self.c["connections"] += 1
        x = self.rng.random()
        try:
            if x < self.reset:
                self.c["resets"] += 1
                cwriter.transport.abort()
                return
            if x < self.reset + self.drop / 2:
                self.c["dropped"] += 1
                self.c["dropped_requests"] += 1
                await self._drain_and_drop(creader)
                cwriter.close()
                return
            lose = x < self.reset + self.drop
            try:
                sreader, swriter = await asyncio.open_connection(*self.target)
            except OSError:
                self.c["upstream_failures"] += 1
                await self._drain_and_drop(creader)
                cwriter.close()
                return
            if lose:
                self.c["dropped"] += 1
                self.c["lost_responses"] += 1
            await asyncio.gather(self._pump(creader, swriter, upstream=True),
                                 self._pump(sreader, cwriter, upstream=False, discard=lose))
        except (ConnectionError, asyncio.CancelledError):
            pass
        finally:
            cwriter.close()

    async def _pump(self, reader, writer, *, upstream, discard=False):
        first = True
        try:
            while True:
                data = await reader.read(65536)
                if not data:
                    break
                if upstream:
                    self.c["bytes_in"] += len(data)
                if self.delay and first:
                    await asyncio.sleep(self.delay)
                first = False
                if discard:
                    break  # answer lost: close without passing it on
                writer.write(data)
                await writer.drain()
                if upstream:
                    self.c["forwarded_bytes"] += len(data)
        except ConnectionError:
            pass
        finally:
            writer.close()


class ProxyThread:
    """Runs a FaultProxy on its own event loop in a background thread."""

    def __init__(self, proxy):
        self.proxy = proxy
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self.loop.run_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        asyncio.run_coroutine_threadsafe(self.proxy.start(), self.loop).result(5)
        return self.proxy

    def __exit__(self, *exc):
        asyncio.run_coroutine_threadsafe(self.proxy.stop(), self.loop).result(5)
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(5)
