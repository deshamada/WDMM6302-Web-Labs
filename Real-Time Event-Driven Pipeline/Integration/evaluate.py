import asyncio
import csv
import json
import os
from statistics import median
from playwright.async_api import async_playwright
from studio import broker, launch, HERE

OUT = HERE / "results"


def save(name, records):
    with (OUT / name).open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f, fieldnames=records[0].keys())
        w.writeheader()
        w.writerows(records)


async def benchmark(url):
    OUT.mkdir(exist_ok=True)
    runners=await launch(url)
    try:
        async with async_playwright() as pw:
            browser=await pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
            page=await browser.new_page()
            page.on("pageerror",lambda e: print(e,flush=True))
            page.on("response",lambda r: print(r.status,r.url,flush=True) if r.status==404 else None)
            await page.goto("http://127.0.0.1:8900/")
            print(await page.locator("#status").inner_text(),flush=True)
            summary=[]
            for case,n in [("normal",200),("failure",120)]:
                await page.locator("#"+case).click(timeout=7000)
                await page.locator("#status").filter(has_text="Finished").wait_for(timeout=60000)
                data=json.loads(await page.locator("#evidence").text_content())
                pairs, plans=data["pairs"],data["plans"]
                assert data["test"]==case and len(pairs)==n
                assert sorted(p["id"] for p in pairs)==list(range(1,n+1))
                assert [p["id"] for p in plans]==list(range(10,n+1,10))
                assert [p["codes"] for p in plans if p["attempts"]>1]==[
                    "503 / 200","timeout / 200","503 / 503 / 503 / 503"]
                assert [(p["id"],p["shown"]) for p in plans if p["stale"]]==[(80,70)]
                assert await page.locator("#sample").is_visible()
                assert data["info"]["pending_end"]==dict(seats=0,alerts=0)
                summary.append(dict(case=case,pairs=n,seconds=data["duration"],
                    pairs_per_sec=n/data["duration"],median_pair_ms=median(p["latency_ms"] for p in pairs),
                    median_map_ms=median(p["latency_ms"] for p in plans),maps=len(plans),
                    fresh=sum(not p['stale'] for p in plans),cached=sum(p['stale'] for p in plans),
                    fetches=sum(p["attempts"] for p in plans)))
                save(case+"_pairs.csv",pairs)
                save(case+"_plans.csv",plans)
            save("comparison.csv",summary)
            print(browser.version, json.dumps(summary,indent=2))
            await browser.close()
    finally:
        for r in runners:
            await r.cleanup()


if __name__=="__main__":
    with broker() as url:
        asyncio.run(benchmark(url))
