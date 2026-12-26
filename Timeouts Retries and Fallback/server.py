"""Both clients replay the same six faults. The manual endpoint is random."""
import asyncio
from pathlib import Path
import random
from aiohttp import web

PUBLIC = Path(__file__).resolve().parent / "public"
FAULTS = {3: "503", 6: "delay", 10: "503", 14: "delay", 17: "503", 19: "503"}


async def reading(request):
    try:
        seq = int(request.query.get("id", "1"))
        attempt = int(request.query.get("attempt", "0"))
    except ValueError:
        raise web.HTTPBadRequest()
    if not (1 <= seq <= 10000 and 0 <= attempt <= 3):
        raise web.HTTPBadRequest()
    if request.query.get("replay") == "1":
        # #19 models a longer outage. Other faults clear on retry.
        fault = FAULTS.get(seq) if (attempt == 0 or seq == 19) else None
    else:
        fraction = random.random()
        fault = "503" if fraction < .2 else ("delay" if fraction < .3 else None)
    headers = {"Cache-Control":"no-store"}
    if fault == "503":
        return web.json_response({"error":"Temporarily unavailable"}, status=503, headers=headers)
    if fault == "delay":
        await asyncio.sleep(.9)
    return web.json_response({"reading":seq, "free":(7*seq+3)%31}, headers=headers)


async def index(request):
    return web.FileResponse(PUBLIC/"index.html")


def make_app():
    app = web.Application()
    app.router.add_get("/", index)
    app.router.add_get("/api/desks",reading)
    app.router.add_static("/assets/",PUBLIC)
    return app


if __name__ == "__main__":
    web.run_app(make_app(), host="127.0.0.1", port=8800)
