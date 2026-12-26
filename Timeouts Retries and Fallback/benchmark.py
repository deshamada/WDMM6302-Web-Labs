"""Use Chromium's DevTools Protocol to switch a loaded tab offline."""
import asyncio
import csv
import json
import os
from pathlib import Path
from statistics import mean
from aiohttp import web
from playwright.async_api import async_playwright
from server import make_app

OUT = Path(__file__).resolve().parent / "results"


def save(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


async def test(page, mode, online, expected):
    await page.locator("#"+mode).click()
    await page.locator("#summary").filter(has_text="Finished").wait_for(timeout=60000)
    record = json.loads(await page.locator("#report").text_content())
    stats, rows = record["stats"], record["rows"]
    assert stats["mode"] == mode and stats["online"] == online
    assert [r["id"] for r in rows] == list(range(1,21))
    assert (stats["fresh"], stats["cached"], stats["failed"], stats["attempts"]) == expected, stats
    if online and mode == "safe":
        assert rows[18]["kind"] == "cached" and rows[18]["shown"] == 18
        assert [r["id"] for r in rows if "timeout" in r["history"]] == [6,14]
    if not online and mode == "safe":
        assert all(r["shown"] == 20 and r["history"].count("network") == 4 for r in rows)
        assert "may be stale" in await page.locator("#note").inner_text()
    stats.update(mean_ms=round(mean(r["ms"] for r in rows),2), max_ms=max(r["ms"] for r in rows))
    return record


async def benchmark():
    OUT.mkdir(exist_ok=True)
    runner = web.AppRunner(make_app())
    await runner.setup()
    site = web.TCPSite(runner,"127.0.0.1",0)
    await site.start()
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
            context = await browser.new_context()
            page = await context.new_page()
            await page.goto("http://127.0.0.1:" + str(runner.addresses[0][1]))
            results = [await test(page,"plain",True,(16,0,4,20)),
                       await test(page,"safe",True,(19,1,0,28))]
            devtools = await context.new_cdp_session(page)
            await devtools.send("Network.enable")
            params = dict(latency=0, downloadThroughput=-1, uploadThroughput=-1)
            await devtools.send("Network.emulateNetworkConditions",dict(offline=True,**params))
            try:
                results.append(await test(page,"plain",False,(0,0,20,20)))
                results.append(await test(page,"safe",False,(0,20,0,80)))
            finally:
                await devtools.send("Network.emulateNetworkConditions",dict(offline=False,**params))
            assert await page.locator("#manual").is_enabled()
            meta = dict(chromium=browser.version, offline="DevTools Network.emulateNetworkConditions",
                        timeout_ms=300, retry_waits_ms=[40,80,160], summary=[r["stats"] for r in results])
            save("comparison.csv",meta["summary"])
            save("requests.csv",[dict(online=r['stats']['online'], mode=r['stats']['mode'], **row)
                                 for r in results for row in r['rows']])
            (OUT/"experiment.json").write_text(json.dumps(meta,indent=2),encoding="utf-8")
            print(json.dumps(meta,indent=2))
            await browser.close()
    finally:
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(benchmark())
