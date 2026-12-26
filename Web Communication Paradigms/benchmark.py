"""Reproducible, real localhost protocol experiment; Python async clients (not browser DevTools).
TCP proxy counts bytes traversing each application's TCP stream in both directions,
including HTTP requests/headers, SSE format/chunks and WebSocket frames/upgrade.
TCP/IP headers and TLS are not included. Dashboard static files/control requests are excluded.
"""
import argparse
import asyncio
import csv
import json
import platform
import statistics
import time
from pathlib import Path
import aiohttp
from aiohttp import web
from server import make_app

OUT = Path(__file__).resolve().parent / "results"
METHODS = ("REST Polling", "SSE", "WebSocket")
class Meter:
    def __init__(self, upstream_port):
        self.upstream_port = upstream_port
        self.up = self.down = self.connections = 0
        self.server = None
        self.handlers = set()

    async def start(self):
        self.server = await asyncio.start_server(self.handle, "127.0.0.1", 0)
        return self.server.sockets[0].getsockname()[1]

    async def handle(self, client_reader, client_writer):
        task = asyncio.current_task()
        self.handlers.add(task)
        self.connections += 1
        upstream_writer = None
        try:
            upstream_reader, upstream_writer = await asyncio.open_connection("127.0.0.1", self.upstream_port)
            async def relay(reader, writer, direction):
                while chunk := await reader.read(65536):
                    if direction == "up": self.up += len(chunk)
                    else: self.down += len(chunk)
                    writer.write(chunk)
                    await writer.drain()
            pipes = [asyncio.create_task(relay(client_reader, upstream_writer, "up")),
                     asyncio.create_task(relay(upstream_reader, client_writer, "down"))]
            _, pending = await asyncio.wait(pipes, return_when=asyncio.FIRST_COMPLETED)
            for pipe in pending: pipe.cancel()
            await asyncio.gather(*pipes, return_exceptions=True)
        finally:
            for writer in (client_writer, upstream_writer):
                if writer:
                    writer.close()
                    await asyncio.gather(writer.wait_closed(), return_exceptions=True)
            self.handlers.discard(task)

    async def close(self):
        self.server.close()
        await self.server.wait_closed()
        if self.handlers:
            await asyncio.wait_for(asyncio.gather(*list(self.handlers), return_exceptions=True), timeout=5)

class Observations:
    def __init__(self, name):
        self.name = name
        self.rows = []
        self.seen = set()
        self.payload_bytes = 0
        self.requests = 0

    def record(self, raw, received_ms):
        data = json.loads(raw)
        self.payload_bytes += len(raw.encode())
        seq = data["id"]
        row = {"method":self.name, "event_id":seq,
               "generated_ms":data["generated_ms"], "received_ms":received_ms,
               "latency_ms":max(0, received_ms-data["generated_ms"]),
               "duplicate":seq in self.seen, "json_bytes":len(raw.encode())}
        self.rows.append(row)
        self.seen.add(seq)

def timestamp():
    return time.time_ns()/1_000_000

async def run(count, event_interval, poll_interval):
    runner = web.AppRunner(make_app(benchmark_mode=True))
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    upstream = site._server.sockets[0].getsockname()[1]
    meters = [Meter(upstream) for _ in METHODS]
    ports = [await meter.start() for meter in meters]
    obs = [Observations(name) for name in METHODS]
    sessions = [aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None), auto_decompress=False)
                for _ in METHODS]
    try:
        sse_resp = await sessions[1].get(f"http://127.0.0.1:{ports[1]}/events")
        sse_resp.raise_for_status()
        assert await sse_resp.content.readline() == b": connected\n"
        assert await sse_resp.content.readline() == b"\n"
        obs[1].requests = 1
        socket = await sessions[2].ws_connect(f"http://127.0.0.1:{ports[2]}/ws")
        obs[2].requests = 1

        async def sse_read():
            while len(obs[1].seen) < count:
                line = await sse_resp.content.readline()
                if not line: raise RuntimeError("Premature SSE close")
                if line.startswith(b"data: "):
                    raw = line[6:].decode().rstrip("\r\n")
                    # Receipt at event delimiter, matching event dispatch.
                    assert await sse_resp.content.readline() == b"\n"
                    obs[1].record(raw, timestamp())

        async def ws_read():
            while len(obs[2].seen) < count:
                raw = await socket.receive_str()
                obs[2].record(raw, timestamp())

        # Start push readers before the identical source begins. Control path is not metered.
        tasks = [asyncio.create_task(sse_read()), asyncio.create_task(ws_read())]
        async with aiohttp.ClientSession() as control:
            async with control.post(f"http://127.0.0.1:{upstream}/benchmark/start",
                                    json={"count":count,"interval":event_interval}) as result:
                result.raise_for_status()
                config = await result.json()
        loop = asyncio.get_running_loop()
        origin = loop.time()

        async def polling():
            # First fetch one second after the start signal, then every poll_interval.
            target = origin + event_interval
            while True:
                await asyncio.sleep(max(0,target-loop.time()))
                obs[0].requests += 1
                async with sessions[0].get(f"http://127.0.0.1:{ports[0]}/api/latest") as response:
                    response.raise_for_status()
                    if response.status == 200:
                        raw = await response.text()
                        obs[0].record(raw, timestamp())
                if count in obs[0].seen:
                    break
                if loop.time() > origin + count * event_interval + poll_interval * 4:
                    raise RuntimeError("Polling did not receive final reading")
                target += poll_interval
        await asyncio.wait_for(asyncio.gather(polling(), *tasks),
                               timeout=count*event_interval + poll_interval*6 + 10)
        elapsed = loop.time()-origin
        await socket.close()
        sse_resp.close()
    finally:
        for session in sessions: await session.close()
        for meter in meters: await meter.close()
        await runner.cleanup()
    results=[]
    for record, meter in zip(obs,meters):
        ages=[row["latency_ms"] for row in record.rows if not row["duplicate"]]
        ages_sorted=sorted(ages)
        p95 = ages_sorted[max(0,int(__import__("math").ceil(.95*len(ages)))-1)]
        results.append({"method":record.name, "source_events":count,"received_unique":len(record.seen),
            "missed":count-len(record.seen), "avg_latency_ms":round(statistics.mean(ages),3),
            "p95_latency_ms":round(p95,3),"max_latency_ms":round(max(ages),3),
            "http_requests_or_upgrade":record.requests,"tcp_connections":meter.connections,
            "client_to_server_bytes":meter.up,"server_to_client_bytes":meter.down,
            "total_protocol_bytes":meter.up+meter.down,"json_payload_bytes":record.payload_bytes,
            "bytes_per_received_update":round((meter.up+meter.down)/len(record.seen),2)})
    return results, [row for record in obs for row in record.rows], {
        "events":count,"event_interval_s":event_interval,"poll_interval_s":poll_interval,
        "first_poll_offset_s":event_interval,"source_delay_s":0.5,
        "elapsed_s":round(elapsed,3),"python":platform.python_version(),"aiohttp":aiohttp.__version__,
        "platform":platform.platform(),"clock":"Server and clients on same host, epoch ms",
        "measurement":"Actual bidirectional application/TCP-stream bytes via forwarding proxy, excluding TCP/IP headers, TLS and control/static traffic.",
        "client":"aiohttp protocol clients. Browser dashboard is a separate demonstration."
    }

def save(results, events, meta):
    OUT.mkdir(exist_ok=True)
    for path,rows in ((OUT/"comparison.csv",results),(OUT/"events.csv",events)):
        with path.open("w",newline="",encoding="utf-8") as file:
            writer=csv.DictWriter(file,fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    (OUT/"experiment.json").write_text(json.dumps({"configuration":meta,"results":results},indent=2),encoding="utf-8")
    print(json.dumps({"configuration":meta,"results":results},indent=2))

if __name__=="__main__":
    arg=argparse.ArgumentParser()
    arg.add_argument("--count",type=int,default=60)
    arg.add_argument("--event-interval",type=float,default=1)
    arg.add_argument("--poll-interval",type=float,default=2)
    args=arg.parse_args()
    save(*asyncio.run(run(args.count,args.event_interval,args.poll_interval)))
