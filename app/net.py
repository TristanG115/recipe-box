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
