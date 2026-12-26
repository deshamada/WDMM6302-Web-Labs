# Timeouts, Retries and Fallback

This demo compares a normal fetch with a client that cancels a slow fetch, retries transient errors and marks the last successful reading as cached if all attempts fail.

## Run interactively

Use Python 3.11 or later. Run these commands in this directory.

```sh
python -m pip install -r requirements.txt
python server.py
```

Open [the page](http://127.0.0.1:8800). Run the two 20-request tests in order. Compare rows 6 and 19. The first is a slow response. The second stays unavailable through the retries. The **Try a random reading** button uses a separate random schedule with a 20% error probability and a 10% delay probability.

## Offline test

Leave the page loaded after a successful run. Open DevTools, go to Network and select Offline. Run both tests again. A cached value is displayed with its original reading ID. Return the network selector to No throttling. Reloading clears the in-memory fallback. Stop the server with Ctrl+C.

## Repeat the recorded test

```sh
python -m playwright install chromium
python benchmark.py
```

The automated test starts a local server, launches Chromium, runs both modes, switches the same tab offline with the DevTools Protocol, repeats both modes and restores connectivity.

The paired runs use a fixed fault schedule. Requests 3, 10, 17 and 19 receive HTTP 503 on the first attempt. Requests 6 and 14 take 900 ms. Only 19 keeps failing on retry. Each protected attempt has its own 300 ms deadline, with waits of 40, 80 and 160 ms between attempts.

The 80 logical requests are in `results/requests.csv`. `comparison.csv` and `experiment.json` separate fresh, cached and unavailable values. The attempt count includes retries. An offline fetch fails locally even if the server sees no request.

[Git repository](https://github.com/deshamada/WDMM6302-Web-Labs)
