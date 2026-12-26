"""Run a private local Redis for the demo, or use a supplied Redis URL."""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
import redis


@contextmanager
def broker():
    external = os.getenv("REDIS_URL")
    if external:
        client = redis.Redis.from_url(external, protocol=2)
        client.ping()
        client.close()
        yield external
        return
    binary = os.getenv("REDIS_SERVER") or shutil.which("redis-server")
    if not binary:
        raise SystemExit("Start Redis and set REDIS_URL, or put redis-server on PATH.")
    with tempfile.TemporaryDirectory() as tmp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"redis://127.0.0.1:{port}/0"
        proc = subprocess.Popen([str(Path(binary).resolve()), "--bind", "127.0.0.1",
                                 "--port", str(port), "--dir", tmp,
                                 "--appendonly", "yes", "--save", ""],
                                stdout=subprocess.DEVNULL)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError("Could not start local Redis")
                try:
                    with redis.Redis.from_url(url, protocol=2) as client:
                        if client.ping():
                            break
                except redis.ConnectionError:
                    time.sleep(.05)
            else:
                raise TimeoutError("Redis startup")
            yield url
        finally:
            proc.terminate()
            proc.wait(timeout=5)
