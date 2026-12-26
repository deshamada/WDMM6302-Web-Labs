# Integration bonus • Workspace monitor

This is an optional demonstration of the five concepts operating on the same stream of desk readings. Use the entire coursework folder. The application imports the broker and workers from the parent lab and uses the compiled WebAssembly filter from the adjacent WebAssembly directory.

## Run

Follow the Python and Redis setup in the [pipeline README](../README.md). The submitted ZIP includes the compiled filter. For a source-only checkout, follow the [WebAssembly build steps](../../WebAssembly/README.md) first. In this directory run

```sh
python studio.py
```

Open [the monitor](http://127.0.0.1:8900). Choose **Normal run**, then **Interrupt the alerts service**. The shell loads the seat counter, alert indicator and floor plan from ports 8901, 8902 and 8903. To serve the components in separate processes instead, stop the combined demo with Ctrl+C. Run each of the following commands in its own terminal.

```sh
python studio.py seats
python studio.py alerts
python studio.py floor
python studio.py shell
```

## Follow a reading

- Lab 7 delivers each input through Redis Streams to the seats and alerts workers.
- Lab 2 pushes their results by WebSocket. The client uses REST to request the seat layout for every tenth completed pair.
- Lab 4 mounts three Web Components. Two display the received values. The third draws the map using the same reading ID.
- Lab 8 retries failed map requests. Snapshot 20 first returns 503, snapshot 50 first times out and snapshot 80 stays unavailable.
- Lab 6 converts the saved map to grayscale using the SIMD filter so the operator can distinguish an old map from the live counters.

The map log preserves the grayscale frame after the next successful update. A new run creates a new room and an empty cache.

## Evaluate

Stop the demo. Run `python evaluate.py` after installing Playwright Chromium. The test starts the four HTTP listeners, runs both cases, checks the delivered IDs and the status of the three injected failures, then saves the timing logs under `results`. Pair time ends when both counters have been updated. Map time includes the request queue and any retries. The final rate includes the last map update.
