"""Smoke test: serves dashboard and JS, validates all 3 routes and full duplex."""
import asyncio
import json
import aiohttp
from aiohttp import web
from server import make_app

async def test():
    runner=web.AppRunner(make_app())
    await runner.setup()
    site=web.TCPSite(runner,"127.0.0.1",0)
    await site.start()
    port=site._server.sockets[0].getsockname()[1]
    base=f"http://127.0.0.1:{port}"
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(base) as r:
                assert r.status==200 and "Live temperature monitor" in await r.text()
            async with s.get(base+"/static/dashboard.js") as r:
                assert r.status==200 and "EventSource" in await r.text()
            async with s.get(base+"/events") as stream:
                assert stream.status==200 and stream.headers["Content-Type"].startswith("text/event-stream")
                assert await stream.content.readline()==b": connected\n"
                assert await stream.content.readline()==b"\n"
                async with s.ws_connect(base+"/ws") as ws:
                    await ws.send_str("ping")
                    assert await ws.receive_str()=="pong"
                    while True:
                        line=await asyncio.wait_for(stream.content.readline(),3)
                        if line.startswith(b"data: "):
                            sse=json.loads(line[6:]); break
                    event=json.loads(await asyncio.wait_for(ws.receive_str(),3))
                    async with s.get(base+"/api/latest") as latest:
                        poll=await latest.json()
                    assert sse["id"]==event["id"]==poll["id"]
                    assert sse["temperature"]==event["temperature"]==poll["temperature"]
        print("PASS: HTML, JavaScript, REST, SSE, WebSocket, matching event IDs/values, bidirectional ping/pong.")
    finally:
        await runner.cleanup()

if __name__=="__main__":
    asyncio.run(test())
