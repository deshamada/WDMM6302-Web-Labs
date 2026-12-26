"""One synthetic temperature feed, served by REST polling, SSE and WebSocket."""
import asyncio
import json
import math
import time
from pathlib import Path
from aiohttp import web, WSMsgType

BASE = Path(__file__).resolve().parent

class Feed:
    def __init__(self):
        self.latest = None
        self.sse = set()
        self.ws = set()
        self.task = None

    async def publish(self, count=None, interval=1.0, delay=0.5):
        await asyncio.sleep(delay)
        seq = 0
        while count is None or seq < count:
            seq += 1
            event = {"id": seq, "temperature": round(24 + 2 * math.sin(seq / 7), 2),
                     "generated_ms": time.time_ns() / 1_000_000}
            self.latest = event
            # Same compact JSON for each transport.
            payload = json.dumps(event, separators=(",", ":"))
            for stream in list(self.sse):
                try:
                    await stream.write(f"id: {seq}\ndata: {payload}\n\n".encode())
                except (ConnectionError, RuntimeError):
                    self.sse.discard(stream)
            for socket in list(self.ws):
                try:
                    await socket.send_str(payload)
                except (ConnectionError, RuntimeError):
                    self.ws.discard(socket)
            if count is None or seq < count:
                await asyncio.sleep(interval)

async def dashboard(request):
    return web.FileResponse(BASE / "static" / "index.html")

async def latest(request):
    event = request.app["feed"].latest
    if event is None:
        return web.Response(status=204, headers={"Cache-Control": "no-store"})
    return web.json_response(event, dumps=lambda d: json.dumps(d, separators=(",", ":")),
                             headers={"Cache-Control": "no-store"})

async def events(request):
    feed = request.app["feed"]
    response = web.StreamResponse(headers={"Content-Type": "text/event-stream",
                                          "Cache-Control": "no-cache", "Connection": "keep-alive"})
    await response.prepare(request)
    feed.sse.add(response)
    try:
        # Initial stream comment lets a benchmark verify the subscription is established.
        await response.write(b": connected\n\n")
        while request.transport is not None and not request.transport.is_closing():
            await asyncio.sleep(0.5)
    except (asyncio.CancelledError, ConnectionError):
        pass
    finally:
        feed.sse.discard(response)
    return response

async def websocket(request):
    feed = request.app["feed"]
    socket = web.WebSocketResponse(autoping=True)
    await socket.prepare(request)
    feed.ws.add(socket)
    try:
        async for message in socket:
            if message.type == WSMsgType.TEXT and message.data == "ping":
                await socket.send_str("pong")
            elif message.type == WSMsgType.ERROR:
                break
    finally:
        feed.ws.discard(socket)
    return socket

async def benchmark_start(request):
    if not request.app["benchmark_mode"]:
        raise web.HTTPNotFound()
    feed = request.app["feed"]
    if feed.task and not feed.task.done():
        raise web.HTTPConflict()
    params = await request.json()
    count, interval = int(params["count"]), float(params["interval"])
    if not 1 <= count <= 600 or not 0.1 <= interval <= 10:
        raise web.HTTPBadRequest()
    if len(feed.sse) != 1 or len(feed.ws) != 1:
        raise web.HTTPConflict(text="Start both push subscribers before producing events.")
    feed.latest = None
    feed.task = asyncio.create_task(feed.publish(count, interval, delay=0.5))
    return web.json_response({"count": count, "interval": interval, "subscribers": [len(feed.sse), len(feed.ws)]})

async def on_startup(app):
    if not app["benchmark_mode"]:
        app["feed"].task = asyncio.create_task(app["feed"].publish())

async def on_cleanup(app):
    task = app["feed"].task
    if task and not task.done():
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)

def make_app(benchmark_mode=False):
    app = web.Application()
    app["feed"] = Feed()
    app["benchmark_mode"] = benchmark_mode
    app.router.add_get("/", dashboard)
    app.router.add_get("/api/latest", latest)
    app.router.add_get("/events", events)
    app.router.add_get("/ws", websocket)
    app.router.add_post("/benchmark/start", benchmark_start)
    app.router.add_static("/static/", BASE / "static")
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)
    return app

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=8080)
    args = p.parse_args()
    web.run_app(make_app(), host="127.0.0.1", port=args.port)
