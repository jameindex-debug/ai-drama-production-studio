#!/usr/bin/env python3
"""Local AI Drama Studio server with safe localhost-only self-update endpoint."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from datetime import datetime
import json, os, hashlib

ROOT = Path(__file__).resolve().parent
APP = ROOT / 'AI_Drama_Production_Studio.html'
TOKEN = 'drama-studio-local-update-2026'
HOST, PORT = '127.0.0.1', 8000

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)
    def _json(self, code, payload):
        body=json.dumps(payload, ensure_ascii=False).encode('utf-8')
        self.send_response(code); self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(body))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path == '/__health':
            return self._json(200, {'ok':True,'file':APP.name,'exists':APP.exists(),'sha256':hashlib.sha256(APP.read_bytes()).hexdigest().upper() if APP.exists() else None})
        return super().do_GET()
    def do_POST(self):
        if self.path != '/__update':
            return self._json(404, {'ok':False,'error':'Not found'})
        if self.client_address[0] not in ('127.0.0.1','::1'):
            return self._json(403, {'ok':False,'error':'Localhost only'})
        if self.headers.get('X-Update-Token') != TOKEN:
            return self._json(403, {'ok':False,'error':'Invalid update token'})
        length=int(self.headers.get('Content-Length','0'))
        if length < 20000 or length > 5*1024*1024:
            return self._json(400, {'ok':False,'error':'Invalid HTML size'})
        raw=self.rfile.read(length)
        try: html=raw.decode('utf-8')
        except UnicodeDecodeError: return self._json(400, {'ok':False,'error':'HTML must be UTF-8'})
        if '<html' not in html.lower() or 'AI DRAMA PRODUCTION STUDIO' not in html or '</html>' not in html.lower():
            return self._json(400, {'ok':False,'error':'HTML validation failed'})
        stamp=datetime.now().strftime('%Y%m%d_%H%M%S')
        backup=APP.with_name(APP.name+'.'+stamp+'.bak')
        try:
            if APP.exists(): backup.write_bytes(APP.read_bytes())
            tmp=APP.with_suffix('.html.tmp'); tmp.write_bytes(raw); os.replace(tmp,APP)
        except Exception as e:
            return self._json(500, {'ok':False,'error':str(e)})
        return self._json(200, {'ok':True,'backup':backup.name if backup.exists() else 'none','bytes':len(raw)})

if __name__ == '__main__':
    if not APP.exists():
        raise SystemExit(f'Missing app file: {APP}')
    print(f'AI Drama Studio: http://{HOST}:{PORT}/AI_Drama_Production_Studio.html')
    print('Auto updater endpoint enabled (localhost only). Press Ctrl+C to stop.')
    ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()
