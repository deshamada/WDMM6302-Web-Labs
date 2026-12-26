"""A workspace floor plan driven by the two Redis consumers in Lab 7."""
import asyncio
from pathlib import Path
import sys
import secrets
from aiohttp import web

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from broker import broker
from pipeline import run

FILTER = HERE.parents[1] / "WebAssembly" / "public"
COMPONENTS = {"seats":8901, "alerts":8902, "floor":8903}


class Room:
    def __init__(self, ws):
        self.socket = ws
        self.snapshots = {}

    async def send_json(self, packet):
        if packet["kind"] == "result" and packet["role"] == "seats":
            seq, used = int(packet["seq"]), int(packet["used"])
            # Allocate the simulated occupied seats in a different order each time.
            self.snapshots[seq] = [(i*7 + seq) % 30 for i in range(used)]
        await self.socket.send_json(packet)


async def stream(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    key = secrets.token_hex(8)
    room = Room(ws)
    rooms = request.app["rooms"]
    rooms[key] = room
    try:
        await ws.send_json({"kind":"room","key":key})
        await run(request.app["url"],room,request.query.get("case") == "failure")
    finally:
        await ws.close()
        asyncio.get_running_loop().call_later(120, rooms.pop, key, None)
    return ws


async def floor(request):
    room = request.app["rooms"].get(request.query.get("room"))
    seq, attempt = int(request.query["id"]), int(request.query["attempt"])
    if not room or seq not in room.snapshots:
        raise web.HTTPNotFound()
    if seq == 80 or (seq == 20 and attempt == 0):
        raise web.HTTPServiceUnavailable()
    if seq == 50 and attempt == 0:
        await asyncio.sleep(.65)
    return web.json_response({"id":seq, "occupied":room.snapshots[seq]},
                             headers={"Cache-Control":"no-store"})


async def asset(request):
    filename=request.match_info.get("name") or "index.html"
    return web.FileResponse((FILTER if filename in ("filter.js","gray.wasm") else HERE) / filename)


def shell(url):
    site = web.Application()
    site['url'], site['rooms'] = url, {}
    site.router.add_get("/",asset)
    site.router.add_get("/{name:filter.js|gray.wasm|shell.js}",asset)
    site.router.add_get("/floor",floor)
    site.router.add_get("/live",stream)
    return site


def component(name):
    async def module(request):
        return web.FileResponse(HERE / (name+".js"), headers={
            "Access-Control-Allow-Origin":"http://127.0.0.1:8900","Cache-Control":"no-store"})
    site = web.Application()
    site.router.add_get("/component.js",module)
    return site


async def launch(url):
    runners=[]
    try:
        for app,port in [(component(k),p) for k,p in COMPONENTS.items()] + [(shell(url),8900)]:
            runner=web.AppRunner(app)
            await runner.setup()
            runners.append(runner)
            await web.TCPSite(runner,"127.0.0.1",port).start()
        return runners
    except BaseException:
        for r in runners:
            await r.cleanup()
        raise


async def main(url):
    runners=await launch(url)
    print("Open http://127.0.0.1:8900",flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        for r in runners:
            await r.cleanup()


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1] in COMPONENTS:
        name=sys.argv[1]
        web.run_app(component(name), host="127.0.0.1", port=COMPONENTS[name])
    else:
        with broker() as url:
            if sys.argv[1:]==["shell"]:
                web.run_app(shell(url),host="127.0.0.1",port=8900)
            else:
                try:
                    asyncio.run(main(url))
                except KeyboardInterrupt:
                    pass
