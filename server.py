"""TinyWorld local server.

Serves the TinyWorld folder at http://127.0.0.1:8765 (this computer only), plus a small relay:
    /proxy?u=<url>
Some data feeds don't let web pages fetch them directly (no CORS header), so the page asks this
server instead. Only the hosts in ALLOW can be fetched, answers are cached, and nothing is sent
anywhere except a plain GET to those hosts.

Run:  py server.py        (Python 3.8+, standard library only)
"""
import hashlib, http.server, os, socketserver, sys, threading, time, urllib.parse, urllib.request

PORT = 8765
ROOT = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(ROOT, 'cache')

# host -> seconds to keep an answer. Satellite pictures for a past date never change, so they are kept on disk.
ALLOW = {
    'gibs.earthdata.nasa.gov': 30 * 86400,      # NASA GIBS daily satellite imagery (disk cache)
    'www.tsunami.gov': 300,                     # tsunami warning centres (Atom feeds)
    'tsunami.gov': 300,
    'ssd-api.jpl.nasa.gov': 6 * 3600,           # JPL fireball list
    'ssd.jpl.nasa.gov': 6 * 3600,               # JPL Horizons: planet and moon positions
    'celestrak.org': 2 * 3600,                  # CelesTrak satellite orbits (they ask for no more than once per 2 h)
    'sdo.gsfc.nasa.gov': 1800,                  # Solar Dynamics Observatory latest images
    'www.nhc.noaa.gov': 600,                    # National Hurricane Center
    'mapservices.weather.noaa.gov': 600,        # NHC forecast cones / tracks (map service)
    'volcanoes.usgs.gov': 1800,                 # USGS volcano alerts
}
DISK = {'gibs.earthdata.nasa.gov', 'celestrak.org'}  # kept on disk (CelesTrak refuses a second download within 2 h, even after a restart)
MAX_BYTES = 40 * 1024 * 1024

mem = {}   # url -> (time, status, content-type, body)
lock = threading.Lock()


def fetch(url):
    host = urllib.parse.urlsplit(url).hostname or ''
    ttl = ALLOW[host]
    now = time.time()
    with lock:
        hit = mem.get(url)
    if hit and now - hit[0] < ttl:
        return hit[1:]
    path = None
    if host in DISK:
        os.makedirs(CACHE_DIR, exist_ok=True)
        path = os.path.join(CACHE_DIR, hashlib.sha1(url.encode()).hexdigest())
        if os.path.exists(path) and now - os.path.getmtime(path) < ttl:
            with open(path, 'rb') as f:
                ctype, body = f.readline().decode().strip(), f.read()
            return 200, ctype, body
    req = urllib.request.Request(url, headers={'User-Agent': 'TinyWorld-screensaver/1.0 (personal, non-commercial)'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError('too big')
            ctype = r.headers.get('Content-Type', 'application/octet-stream')
            status = r.status
        if host == 'celestrak.org' and not body.lstrip()[:1].isalnum():
            raise ValueError('not orbit data')
        if host == 'celestrak.org' and body.startswith(b'GP data has not'):
            raise ValueError('celestrak: not updated yet')
    except Exception:
        if path and os.path.exists(path):  # upstream refused or failed: an older copy beats nothing
            with open(path, 'rb') as f:
                ctype, body = f.readline().decode().strip(), f.read()
            return 200, ctype, body
        raise
    keep = ctype.startswith('image/') if host == 'gibs.earthdata.nasa.gov' else status == 200  # (GIBS sends XML error pages with status 200: don't keep those)
    if path and status == 200 and keep:
        with open(path, 'wb') as f:
            f.write(ctype.encode() + b'\n' + body)
    with lock:
        mem[url] = (now, status, ctype, body)
        if len(mem) > 200:  # keep memory small: drop the oldest half
            for k in sorted(mem, key=lambda k: mem[k][0])[:100]:
                del mem[k]
    return status, ctype, body


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def log_message(self, fmt, *args):  # quiet: only errors
        pass

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def do_GET(self):
        parts = urllib.parse.urlsplit(self.path)
        if parts.path == '/__relay':
            return self.reply(200, 'text/plain', b'ok')
        if parts.path != '/proxy':
            return super().do_GET()
        url = urllib.parse.parse_qs(parts.query).get('u', [''])[0]
        u = urllib.parse.urlsplit(url)
        if u.scheme != 'https' or u.hostname not in ALLOW:
            return self.reply(403, 'text/plain', b'host not allowed')
        try:
            status, ctype, body = fetch(url)
            self.reply(status, ctype, body)
        except Exception as e:
            print(time.strftime('%H:%M:%S'), 'relay failed:', url[:120], '-', e, file=sys.stderr)
            self.reply(502, 'text/plain', str(e).encode()[:300])

    def reply(self, status, ctype, body):
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == '__main__':
    print(f'TinyWorld: http://127.0.0.1:{PORT}  (close this window to stop)')
    Server(('127.0.0.1', PORT), Handler).serve_forever()
