"""One independently deployable static server per frontend."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse
ROOT=Path(__file__).resolve().parent
PORTS={'shell':8100,'catalog':8101,'cart':8102,'summary':8103}
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(self.webroot),**kwargs)
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin','*')
        self.send_header('Timing-Allow-Origin','*')
        self.send_header('Cache-Control','no-store')
        super().end_headers()
    def translate_path(self,path):
        from urllib.parse import urlsplit
        if self.target=='shell' and urlsplit(path).path=='/bundle.js':
            return str(ROOT/'monolith'/'bundle.js')
        return super().translate_path(path)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('target',choices=PORTS)
    p.add_argument('--host',default='127.0.0.1');p.add_argument('--port',type=int)
    args=p.parse_args()
    Handler.target=args.target
    Handler.webroot=ROOT/'shell' if args.target=='shell' else ROOT/'components'/args.target/'dist'
    if not Handler.webroot.exists():raise SystemExit('Run python build.py '+args.target+' first')
    server=ThreadingHTTPServer((args.host,args.port or PORTS[args.target]),Handler)
    print(f'{args.target} is listening at http://{args.host}:{server.server_port}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
