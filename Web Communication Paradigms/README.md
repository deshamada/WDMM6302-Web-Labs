# Web Communication Paradigms

One simulated thermometer emits a reading every second. Each message has an increasing ID. The dashboard shows the latest value, update age, request count and JSON bytes for each transport.

## Run

Use Python 3.11 or later. In this directory run

```sh
python -m pip install -r requirements.txt
python server.py
```

Open [the dashboard](http://127.0.0.1:8080) on the same computer. Watch the counters for ten seconds. Use **Send ping to server** to see a reply on the WebSocket. Press Ctrl+C in the terminal to stop.

## Reproduce the test

```sh
python smoke_test.py
python benchmark.py --count 60 --event-interval 1 --poll-interval 2
```

The smoke test compares IDs and temperatures at all three endpoints. The benchmark starts a separate local server and connects all clients to one feed. The first reading appears after half a second. The first poll runs one second after the start signal. The test takes about a minute.

- `/api/latest` returns the latest reading, so intermediate IDs can be skipped.
- `/events` sends a text event every second.
- `/ws` supports updates in both directions.

In `results`, open `events.csv` for the timestamps, `comparison.csv` for the summary, and `experiment.json` for the configuration. Update age uses the first receipt per ID. The byte counters include both directions of each TCP stream, including headers and framing. They exclude lower-layer headers, the control request and the dashboard files. The dashboard itself only counts incoming JSON data.

[Git repository](https://github.com/deshamada/WDMM6302-Web-Labs)
