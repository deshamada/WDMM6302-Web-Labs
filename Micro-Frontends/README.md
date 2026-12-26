# Micro-Frontends

The workspace reservation page has three Web Components. Catalog emits `shop:add`. Cart holds the selected desks and emits `shop:cart-change`. Summary listens for the new total.

## Open both versions

Run `python run.py` in this directory with Python 3.11 or later. The script builds both versions and starts four HTTP processes. No framework or npm package is needed for this demo.

- [Micro-frontends](http://127.0.0.1:8100/?mode=mfe) imports three modules from ports 8101, 8102 and 8103.
- [Single frontend](http://127.0.0.1:8100/?mode=monolith) imports one bundle with the same components.

Add a studio desk and a meeting room. The total should move from 12 to 32 OMR. Clear the cart to return to zero. Ctrl+C stops the server processes.

## Build and deploy separately

Run `python build.py all` once. In four terminals run one of these commands per terminal.

```sh
python serve.py shell
python serve.py catalog
python serve.py cart
python serve.py summary
```

Stop just the cart process, then reload the two pages. To rebuild it independently, run `python build.py cart`, restart `python serve.py cart` and reload. The single bundle changes only when rebuilt with `python build.py monolith`. Each component also has a standalone page at its port.

## Measure

Stop the demo before running the following commands. The test manages its own four processes.

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python benchmark.py
```

The first pair of visits checks the price changes. Then 30 alternating pairs are measured in fresh contexts with caching disabled. `ready_ms` ends when the shell has mounted all the components. `page_load_ms` is the browser load event. Dynamic imports can finish later. The experiment stops and restarts the cart and checks which modules still work. See `results/trials.csv`, `comparison.csv` and `experiment.json`.

[Git repository](https://github.com/deshamada/WDMM6302-Web-Labs)
