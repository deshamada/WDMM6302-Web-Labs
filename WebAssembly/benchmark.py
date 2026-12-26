"""Run the page's own filter test and export each batch."""
import csv
import json
import os
from pathlib import Path
from statistics import median
from threading import Thread
from playwright.sync_api import sync_playwright
from server import make_server

OUT = Path(__file__).resolve().parent / "results"


def save(name, data):
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def run(port):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        page = browser.new_page()
        page.on('pageerror', lambda error: print(error))
        page.goto(f"http://127.0.0.1:{port}")
        page.locator("#run").click(timeout=8000)
        page.locator("#status").filter(has_text="Complete").wait_for(timeout=120000)
        rows = json.loads(page.locator("#report").text_content())
        assert len(rows) == 105
        summary = []
        for w in sorted({r["width"] for r in rows}):
            block = [r for r in rows if r["width"] == w]
            assert len(block) == 21
            values = {k: median(row[k] for row in block)
                      for k in ("js", "scalar", "simd", "roundtrip")}
            assert all(v > 0 for v in values.values())
            summary.append(dict(width=w, height=block[0]["height"], **values))
        OUT.mkdir(exist_ok=True)
        save("batches.csv", rows)
        save("comparison.csv", summary)
        meta = dict(chromium=browser.version, units="ms/frame", batches=21,
                    check=page.locator("#status").inner_text(), tail_test_pixels=101,
                    medians=summary)
        (OUT / 'experiment.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
        print(json.dumps(meta, indent=2))
        browser.close()


if __name__ == "__main__":
    with make_server(0) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            run(server.server_port)
        finally:
            server.shutdown()
