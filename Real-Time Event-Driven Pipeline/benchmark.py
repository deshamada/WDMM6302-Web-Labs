"""Read the actual dashboard's event log, check every ID and compute pair latency."""
import asyncio
import csv
import json
import math
import os
from pathlib import Path
from statistics import mean, median
from aiohttp import web
from playwright.async_api import async_playwright
from broker import broker
from server import app

OUT = Path(__file__).resolve().parent / 'results'


def save(path, rows):
    with (OUT / path).open("w", newline="", encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def analyze(case, data):
    m, rows = data["meta"], data["rows"]
    n = m["events"]
    assert n == m["input_length"] and len(rows) == m['outputs'] == 2*n
    assert m["pending_end"] == {"seats":0, "alerts":0}
    groups = {}
    for role in ("seats", "alerts"):
        items = [r for r in rows if r["role"] == role]
        groups[role] = {r["seq"]:r for r in items}
        assert list(groups[role]) == list(range(1,n+1))
        assert len(items) == n
    if case == "failure":
        assert m["before_restart"] == {"seats":n, "alerts":40}
        assert m["pending_at_stop"] == m["pending_before_restart"] == 1
        recovery = [r for r in rows if r["recovered"]]
        assert len(recovery) == 1 and recovery[0]['seq'] == 41
        assert recovery[0]["stream_id"] == m["held_stream_id"]
    lags = []
    for seq in range(1,n+1):
        a, b = (groups[role][seq] for role in ("seats","alerts"))
        assert a["stream_id"] == b["stream_id"] and a["sent_ms"] == b["sent_ms"]
        assert a["text"] == f"{30-a['used']} free desks"
        assert b["text"] == ("Busy" if b["used"] >= 24 else "Normal")
        lags.append(max(a["latency_ms"], b["latency_ms"]))
    elapsed = (max(r["received_ms"] for r in rows)-min(r["sent_ms"] for r in rows))/1000
    save(case+".csv",rows)
    return dict(case=case, inputs=n, outputs=len(rows), pairs=len(lags), seconds=elapsed,
                pairs_per_sec=n/elapsed, mean_ms=mean(lags), median_ms=median(lags),
                p95_ms=sorted(lags)[math.ceil(.95*n)-1], max_ms=max(lags), seq41_ms=lags[40])


async def test(url):
    OUT.mkdir(exist_ok=True)
    runner = web.AppRunner(app(url))
    await runner.setup()
    site = web.TCPSite(runner,"127.0.0.1",0)
    await site.start()
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
            page = await browser.new_page()
            await page.goto("http://127.0.0.1:" + str(runner.addresses[0][1]))
            meta = {"chromium":browser.version, "summary":[]}
            for case in ("normal","failure"):
                await page.locator("#"+case).click()
                await page.locator('#state').filter(has_text="Finished").wait_for(timeout=60000)
                data = json.loads(await page.locator('#report').text_content())
                meta[case] = data["meta"]
                meta["summary"].append(analyze(case, data))
            await browser.close()
            save("comparison.csv",meta["summary"])
            (OUT/"experiment.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
            print(json.dumps(meta,indent=2))
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    with broker() as redis_url:
        asyncio.run(test(redis_url))
