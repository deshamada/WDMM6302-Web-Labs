"""Start the four services, time the two pages and unplug the cart."""
import csv
import json
import math
import os
from pathlib import Path
from statistics import mean, median
import subprocess
import sys
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright
from build import build
from serve import PORTS

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
URL = "http://127.0.0.1:8100/?mode="
RUNS = 30


def start(name):
    proc = subprocess.Popen([sys.executable, str(ROOT / "serve.py"), name],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(80):
        if proc.poll() is not None:
            raise RuntimeError(f"{name} failed. Check port {PORTS[name]}.")
        try:
            with urlopen(f"http://127.0.0.1:{PORTS[name]}/", timeout=1) as res:
                if res.status == 200:
                    return proc
        except OSError:
            time.sleep(.05)
    proc.terminate()
    proc.wait()
    raise TimeoutError(name)


def measure(browser, mode, trial, outage=False):
    context = browser.new_context()
    try:
        page = context.new_page()
        page.set_default_timeout(8000)
        page.goto(URL + mode)
        page.wait_for_selector('html[data-ready="true"]')
        m = json.loads(page.locator('#metrics').inner_text())
        if outage:
            assert m['failed'] == ['cart']
            assert page.locator('shop-catalog').is_visible()
            assert page.locator('shop-summary').is_visible()
            assert page.locator('#cart').inner_text() == 'cart unavailable'
            return m
        assert not m['failed']
        assert m['resource_count'] == (3 if mode == 'mfe' else 1)
        assert m['component_decoded_bytes'] > 0
        assert m['page_load_ms'] is not None
        if trial == 0:
            total = page.locator('shop-summary #total')
            items = page.locator('shop-catalog button')
            items.nth(0).click()
            assert total.inner_text() == '12.00 OMR'
            items.nth(1).click()
            assert total.inner_text() == '32.00 OMR'
            page.locator('shop-cart button').click()
            assert total.inner_text() == '0.00 OMR'
        return dict(trial=trial, mode=mode,
                    ready_ms=round(m['ready_ms'], 3),
                    page_load_ms=round(m['page_load_ms'], 3),
                    module_ms=round(m['component_loading_ms'], 3),
                    files=m['resource_count'], bytes=m['component_decoded_bytes'])
    finally:
        context.close()


def csv_file(name, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def experiment(browser, services):
    rows = []
    modes = ['mfe', 'monolith']
    for trial in range(RUNS + 1):
        for mode in (modes if trial % 2 else modes[::-1]):
            row = measure(browser, mode, trial)
            if trial:
                rows.append(row)
    summary = []
    for mode in modes:
        data = [r for r in rows if r['mode'] == mode]
        times = [r['ready_ms'] for r in data]
        assert len({r['bytes'] for r in data}) == 1
        summary.append(dict(mode=mode, n=RUNS, files=data[0]['files'], bytes=data[0]['bytes'],
                            mean_ready=round(mean(times), 3), median_ready=round(median(times), 3),
                            p95_ready=sorted(times)[math.ceil(.95*RUNS)-1],
                            median_load=round(median(r['page_load_ms'] for r in data), 3),
                            median_modules=round(median(r['module_ms'] for r in data), 3)))
    services['cart'].terminate()
    services['cart'].wait()
    isolation = {'mfe_cart_stopped': measure(browser, 'mfe', 0, outage=True),
                 'monolith_cart_stopped': measure(browser, 'monolith', 0)}
    services['cart'] = start('cart')
    isolation['mfe_cart_restarted'] = measure(browser, 'mfe', 0)
    csv_file('trials.csv', rows)
    csv_file('comparison.csv', summary)
    evidence = dict(chromium=browser.version, summary=summary, isolation=isolation,
                    cart_totals_OMR=[12, 32, 0])
    (OUT / 'experiment.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    print(json.dumps(evidence, indent=2))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    build('all')
    services = {}
    try:
        for name in PORTS:
            services[name] = start(name)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
            try:
                experiment(browser, services)
            finally:
                browser.close()
    finally:
        for proc in services.values():
            if proc.poll() is None:
                proc.terminate()
            proc.wait()
