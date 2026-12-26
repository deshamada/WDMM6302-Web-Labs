"""Build any component in isolation or compose the same source into a monolith."""
from pathlib import Path
import argparse
ROOT=Path(__file__).resolve().parent
NAMES=['catalog','cart','summary']
def build(target):
    targets=NAMES if target=='all' else ([target] if target in NAMES else [])
    for name in targets:
        source=ROOT/'components'/name/'component.js'
        out=source.parent/'dist';out.mkdir(exist_ok=True)
        (out/'component.js').write_bytes(source.read_bytes())
        # Each deployment exposes a standalone page for its own component.
        (out/'index.html').write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{name} micro-frontend</title><body style="font:16px system-ui;max-width:450px;margin:40px auto"><h1>{name.title()} standalone</h1><shop-{name}></shop-{name}><script src="./component.js" type="module"></script></body></html>',encoding='utf-8')
    if target in ('all','monolith'):
        (ROOT/'monolith').mkdir(exist_ok=True)
        (ROOT/'monolith'/'bundle.js').write_bytes(b'\n'.join((ROOT/'components'/name/'component.js').read_bytes() for name in NAMES))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('target',choices=['all',*NAMES,'monolith'],default='all',nargs='?');build(p.parse_args().target)
