"""Secure connections that do not depend on which certificates Windows happens to have.
Windows fetches many of them only when one of its own programs first needs one, and Python never asks it to.
On such a computer a website opens in the browser while Recipe Box cannot reach it. So Recipe Box brings the usual list along."""
import json, socket, ssl, urllib.error, urllib.request
try: import certifi
except ImportError: certifi = None                         # run from the source without it: then only what the computer has

def trust():
    try: c = ssl.create_default_context()                  # what this computer trusts stays trusted, such as an antivirus program that looks into connections
    except ssl.SSLError:                                   # one broken certificate in Windows stops all of them from loading
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)        # this also checks the certificate and the name
    if certifi: c.load_verify_locations(certifi.where())
    c.set_alpn_protocols(['http/1.1']); return c
def ready():
    """Every urlopen in the app uses it from here on."""
    urllib.request.install_opener(urllib.request.build_opener(urllib.request.HTTPSHandler(context=trust())))

def why(e):
    """What went wrong, for people. Other parts of the app look for the words "could not be reached"."""
    if isinstance(e, urllib.error.URLError) and isinstance(e.reason, Exception): e = e.reason
    t = 'The family recipes could not be reached'
    if isinstance(e, ssl.SSLCertVerificationError):
        if e.verify_code in (9, 10): return f'{t}. Check that the date and time on this computer are right, then try again.'      # not valid yet, or no longer
        return f'{t}, because this computer does not trust the connection. An antivirus program can cause this. (Certificate problem {e.verify_code})'
    if isinstance(e, TimeoutError): return f'{t}, because the answer took too long. Try again in a minute.'
    if isinstance(e, socket.gaierror): return f'{t}, because their address was not found. Check the internet connection. If websites open, something is blocking this address.'
    if isinstance(e, json.JSONDecodeError): return f'{t}, because something else answered. Some internet connections want you to sign in on a web page first.'
    if isinstance(e, (ConnectionError, ssl.SSLError)): return f'{t}, because the connection was closed. An antivirus program or a firewall can cause this. ({type(e).__name__})'
    return f'{t}. Try again later. ({type(e).__name__})'

def issuer(der):
    """Who signed a certificate. An antivirus program that looks into connections puts its own name here."""
    import os, tempfile
    f, p = tempfile.mkstemp('.pem')
    try:
        with os.fdopen(f, 'w') as o: o.write(ssl.DER_cert_to_PEM_cert(der))
        d = ssl._ssl._test_decode_cert(p); return ', '.join(v for x in d['issuer'] for k, v in x if k in ('organizationName', 'commonName')) + f", {d['notBefore']} to {d['notAfter']}"
    finally: os.remove(p)
def look(host):
    """Goes the way to a server step by step and writes down how far it gets, for a report. Nothing is sent but the hello of a secure connection."""
    import time, urllib.parse
    u = urllib.parse.urlsplit(host); name = u.hostname; port = u.port or (443 if u.scheme == 'https' else 80); out = [f'Way to {name}', 'Clock here (UTC): ' + time.strftime('%Y-%m-%d %H:%M', time.gmtime()), 'Own certificates: ' + (certifi.__version__ if certifi else 'missing')]
    def step(what, f):
        t = time.time()
        try: r = f()
        except Exception as e: r = f'{type(e).__name__}: {e}'
        out.append(f'{what}: {str(r)[:300]} ({time.time() - t:.1f} s)')
    def hello(c):
        with socket.create_connection((name, port), 6) as s, c.wrap_socket(s, server_hostname=name) as t: return t
    def seen():
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); c.check_hostname = False; c.verify_mode = ssl.CERT_NONE      # only to read who signed it. Nothing is asked over this connection
        with socket.create_connection((name, port), 6) as s, c.wrap_socket(s, server_hostname=name) as t: return issuer(t.getpeercert(True))
    step('Address', lambda: ', '.join(sorted({a[4][0] for a in socket.getaddrinfo(name, port, type=socket.SOCK_STREAM)})))
    step('Connection', lambda: socket.create_connection((name, port), 6).close() or 'works')
    if u.scheme == 'https':
        step('Certificate signed by', seen); step('With the certificates of this computer', lambda: hello(ssl.create_default_context()) and 'works'); step('With those of Recipe Box', lambda: hello(trust()) and 'works')
    step('Proxy', lambda: ', '.join(sorted(urllib.request.getproxies())) or 'none')
    return '\n  '.join(out)
