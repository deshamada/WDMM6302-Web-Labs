import asyncio
from pathlib import Path
from aiohttp import web
from broker import broker
from pipeline import run

PUBLIC = Path(__file__).resolve().parent / "public"


async def socket(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    try:
        await run(request.app["url"], ws, request.query.get("case") == "failure")
    except (ConnectionResetError, asyncio.CancelledError):
        pass
    except Exception as error:
        if not ws.closed:
            await ws.send_json(dict(kind="error", text=str(error)))
        raise
    finally:
        await ws.close()
    return ws


async def index(request):
    return web.FileResponse(PUBLIC / 'index.html')


def app(url):
    site = web.Application()
    site["url"] = url
    site.router.add_get("/", index)
    site.router.add_get("/live", socket)
    site.router.add_static("/assets/", PUBLIC)
    return site


if __name__ == "__main__":
    with broker() as url:
        web.run_app(app(url), host="127.0.0.1", port=8700)
