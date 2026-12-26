import asyncio
import os
from pathlib import Path
import sys
import time
from uuid import uuid4
import redis.asyncio as redis

HERE = Path(__file__).resolve().parent
ROLES = ("seats", "alerts")


def now_ms():
    return time.time_ns() / 1_000_000


async def run(url, ws, failure):
    db = redis.Redis.from_url(url, protocol=2, decode_responses=True)
    prefix = "web-lab:" + uuid4().hex + ":"
    source, output = prefix + "readings", prefix + "out"
    total = 120 if failure else 200
    workers, consumer_tasks = {}, []
    stats = {"events": total, "failure": failure, "pause_ms": 10,
             "redis": (await db.info("server"))["redis_version"]}
    for role in ROLES:
        await db.xgroup_create(source, role, id="0-0", mkstream=True)

    async def wait_key(suffix):
        async with asyncio.timeout(10):
            while not await db.exists(prefix + suffix):
                await asyncio.sleep(.01)

    async def start(role, hold=False):
        await db.delete(prefix + role + "-ready")
        args = [sys.executable, str(HERE / "worker.py"), prefix, role]
        if hold:
            args.append("--hold")
        workers[role] = await asyncio.create_subprocess_exec(
            *args, env=dict(os.environ, LAB_REDIS=url))
        await wait_key(role + "-ready")

    async def stop(role):
        task = workers[role]
        if task.returncode is None:
            task.terminate()
        await task.wait()

    async def relay():
        cursor = "0-0"
        pushed = 0
        while pushed < total * 2:
            block = await db.xread({output: cursor}, block=1000, count=32)
            if not block:
                continue
            for cursor, fields in block[0][1]:
                await ws.send_json(dict(kind="result", **fields))
                pushed += 1

    async def produce():
        for seq in range(1, total + 1):
            await db.xadd(source, {"seq": seq, "used": (11 * seq + 7) % 31,
                                   "sent": now_ms()})
            if failure and seq == 41:
                await wait_key("held")
                await stop("alerts")
                stats["held_stream_id"] = await db.get(prefix+"held")
                stats["pending_at_stop"] = (await db.xpending(source,"alerts"))["pending"]
                await ws.send_json({"kind": "status", "text": "Alerts stopped before acknowledging #41"})
            if seq != total:
                await asyncio.sleep(.01)
        if failure:
            # Only the seats process runs during the remainder of this batch.
            while await db.xlen(output) < total + 40:
                await asyncio.sleep(.01)
            before = await db.xrange(output)
            stats["before_restart"] = {r: sum(d["role"] == r for _, d in before) for r in ROLES}
            stats["pending_before_restart"] = (await db.xpending(source,"alerts"))["pending"]
            await ws.send_json({"kind":"status", "text":"Alerts restarting and replaying unread entries"})
            await start("alerts")

    try:
        await start("seats")
        await start("alerts", hold=failure)
        await ws.send_json(dict(kind="start", **stats))
        consumer_tasks = [asyncio.create_task(f()) for f in (relay, produce)]
        await asyncio.wait_for(asyncio.gather(*consumer_tasks), timeout=45)
        stats["input_length"] = await db.xlen(source)
        stats["outputs"] = await db.xlen(output)
        stats["pending_end"] = {r: (await db.xpending(source, r))["pending"] for r in ROLES}
        await ws.send_json(dict(kind="done", **stats))
    finally:
        for task in consumer_tasks:
            task.cancel()
        await asyncio.gather(*consumer_tasks, return_exceptions=True)
        for role in workers:
            await stop(role)
        # No shared keys are cleared. Only this run's namespaced data expires.
        for key in (source, output):
            await db.expire(key, 600)
        await db.aclose()
