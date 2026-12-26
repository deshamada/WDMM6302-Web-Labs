"""Launch the shell and three separate deployment processes. Ctrl+C stops all."""
from pathlib import Path
import subprocess,sys,time
from build import build
ROOT=Path(__file__).resolve().parent
if __name__=='__main__':
    build('all')
    processes=[subprocess.Popen([sys.executable,str(ROOT/'serve.py'),name]) for name in ('shell','catalog','cart','summary')]
    try:
        print('Open http://127.0.0.1:8100/?mode=mfe or http://127.0.0.1:8100/?mode=monolith',flush=True)
        while all(p.poll() is None for p in processes):time.sleep(.25)
        raise SystemExit('A deployment process stopped; check the port and log.')
    except KeyboardInterrupt:pass
    finally:
        for p in processes:p.terminate()
        for p in processes:p.wait()
