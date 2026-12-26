# Real-Time Event-Driven Pipeline

A producer writes occupancy readings to a Redis stream. Two Python processes consume the same input through different groups. One calculates the number of free desks. The other raises an alert at 24 occupied desks. A WebSocket relays their results to the browser.

## Requirements

Use Python 3.11+ and Redis Server 6.2 or later. Install the Python packages with `python -m pip install -r requirements.txt`.

If `redis-server` is on PATH the program starts a temporary loopback-only broker and removes its temporary directory when it exits. To supply a binary elsewhere, set `REDIS_SERVER` to its full path. If Redis is already running locally, use the `REDIS_URL` setting below. Use a local test database.

### Windows or another system with Docker

In a separate terminal, start Redis and leave it running for the demo.

```sh
docker run --rm -p 127.0.0.1:6379:6379 redis:7-alpine
```

In PowerShell set `$env:REDIS_URL = "redis://127.0.0.1:6379/0"`. On Linux or macOS use `export REDIS_URL=redis://127.0.0.1:6379/0`. The same settings work with an existing local server on this port. Each run creates a separate key prefix. Stream keys expire after ten minutes on the external server.

## Run

1. Run `python server.py` and open [the dashboard](http://127.0.0.1:8700).
2. Click **Run 200 readings** for the normal case. Each reading produces two results.
3. Click **Stop alerts at #41**. The server ends the alerts process after it reads event 41 but before it acknowledges it. Seats continues to 120. Alerts restarts under the same consumer name to recover its pending ID followed by the unread events.
4. Check the history and both counters. Stop the server with Ctrl+C.

## Automated test

```sh
python -m playwright install chromium
python benchmark.py
```

The test starts its own HTTP server and runs both cases in Chromium. `results/normal.csv` and `results/failure.csv` contain the individual WebSocket receipts. `comparison.csv` counts a pair as complete when the slower result arrives. `experiment.json` includes group state and the recovered stream ID. Throughput in the file stops at the last result. The on-screen live rate also includes the final status message.

The restart test covers a stopped worker on a running broker. A replacement worker with a new identity would need to claim the old worker's pending messages.

[Git repository](https://github.com/deshamada/WDMM6302-Web-Labs)
