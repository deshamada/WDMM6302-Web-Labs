# Advanced Web Computing • WDMM6302

Five experiments with a browser demo, a reproducible test and the measurements used in the reports. Each directory is independent. Start a terminal inside one lab at a time.

| Lab | Experiment | Start the demo | Local port |
| --- | --- | --- | --- |
| 02 | [Web Communication Paradigms](Web%20Communication%20Paradigms/) | `python server.py` | 8080 |
| 04 | [Micro-Frontends](Micro-Frontends/) | `python run.py` | 8100–8103 |
| 06 | [WebAssembly](WebAssembly/) | `python server.py` | 8600 |
| 07 | [Real-Time Event-Driven Pipeline](Real-Time%20Event-Driven%20Pipeline/) | `python server.py` | 8700 |
| 08 | [Timeouts Retries and Fallback](Timeouts%20Retries%20and%20Fallback/) | `python server.py` | 8800 |

## Setup

Use Python 3.11 or newer. In each lab directory run `python -m pip install -r requirements.txt`. The browser tests in labs 4, 6, 7 and 8 need `python -m playwright install chromium` once. Lab 7 also needs Redis. Lab 6 includes AssemblyScript source and build instructions.

Run `python benchmark.py` with the demo stopped to repeat a measurement. Results are written to the lab's `results` directory. Save a copy of that directory first if you want to keep two runs. The reports describe one localhost run. Small timing differences between runs are expected.

The coursework ZIP contains the five PDF reports and the recorded measurements alongside the source code.
