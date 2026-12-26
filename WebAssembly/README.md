# WebAssembly

This browser demo turns RGBA pixels into grayscale. A JavaScript loop and two AssemblyScript functions use the same integer formula and preserve alpha. The SIMD function reads four consecutive pixels at once.

## Start

Use Python 3.11 or later. The submission ZIP includes `public/gray.wasm`. To build from source in a Git checkout, install Node.js 20+ with npm 10+ and run the following in this folder.

```sh
npm ci
npm run build
```

Run `python server.py` and visit [the filter](http://127.0.0.1:8600). Select a local photo or use the sample. The photo stays on this device. **Run benchmark** uses repeatable generated frames for a fair comparison. Stop the server with Ctrl+C.

## Record the experiment

```sh
python -m pip install -r requirements.txt
python -m playwright install chromium
python benchmark.py
```

The benchmark starts its own server and launches the page in Chromium. It compares each output pixel with JavaScript for five sizes and a 101-pixel tail test. Each case uses 21 batches with a rotating execution order.

- `js` reads and writes JS-owned arrays.
- `scalar` processes one pixel at a time in Wasm memory.
- `simd` processes four pixels at a time with the input already in Wasm memory.
- `roundtrip` adds a full input copy and output copy to the SIMD path.

View `results/batches.csv` for all batch times in milliseconds per frame, `comparison.csv` for medians and `experiment.json` for browser details. The timer excludes page startup, memory allocation and canvas drawing.

[Git repository](https://github.com/deshamada/WDMM6302-Web-Labs)
