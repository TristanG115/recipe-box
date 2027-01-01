"""Run on GitHub's Windows after installing: a computer that never fetched the certificate a server needs, which is how some home computers are.
It takes certificates away from Windows, so never run it on your own computer.
Usage: windows_certificate.py "Recipe Box.exe" """
import _ssl, hashlib, json, os, socket, ssl, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(ROOT, 'tests'), os.path.join(ROOT, 'app')]
import net

def root_of(name):
    """What vouches for the server here, the way the app did it before: only with what Windows has. Nothing when it cannot be trusted."""
    try:
        with socket.create_connection((name, 443), 20) as s, ssl.create_default_context().wrap_socket(s, server_hostname=name) as t: L = t._sslobj.get_verified_chain()
    except ssl.SSLCertVerificationError as e: print('Python with what Windows has:', e); return None
    print('Vouched for by', ' < '.join(str(dict(y for x in c.get_info()['subject'] for y in x).get('commonName')) for c in L)); return L[-1].public_bytes(_ssl.ENCODING_DER)
def take(der):
    """Away from every place where Windows keeps it."""
    print = hashlib.sha1(der).hexdigest().upper()
    subprocess.run(['pwsh', '-NoProfile', '-Command', f'''foreach ($n in 'Root', 'AuthRoot', 'CA') {{
      $s = [Security.Cryptography.X509Certificates.X509Store]::new($n, 'LocalMachine'); $s.Open('ReadWrite')
      foreach ($c in @($s.Certificates)) {{ if ($c.Thumbprint -eq '{print}') {{ "Taken from ${{n}}: $($c.Subject)"; $s.Remove($c) }} }}; $s.Close() }}'''], check=True)

def back(der):
    f, p = tempfile.mkstemp('.cer')
    with os.fdopen(f, 'wb') as o: o.write(der)
    subprocess.run(['certutil', '-f', '-addstore', 'Root', p], check=True, capture_output=True); os.remove(p)

if __name__ == '__main__':
    assert os.environ.get('GITHUB_ACTIONS'), 'only on GitHub'
    with open(os.path.join(ROOT, 'feedback.json'), encoding='utf-8') as f: to = json.load(f)['to']
    gone = []
    try:
        while len(gone) < 8 and (r := root_of(to.split('//')[1])): take(r); gone.append(r)
        assert len(gone) < 8, 'Windows still has a certificate for it, so this shows nothing'
        for h in (to, 'https://api.github.com', 'https://github.com'): print(net.look(h))
        net.ready(); import family; assert 'version' in family.call(to, '/version'); print('REACHED WITH THE CERTIFICATES OF RECIPE BOX')
        if len(sys.argv) > 1:
            from windows_window import answers, api, kill, pids, until
            if pids(): kill()
            subprocess.Popen([sys.argv[1]], env={**os.environ, 'RECIPEBOX_NOWINDOW': '1'}); until(answers, 60, 'the app to start')
            got = api('family/check', {'url': to}); assert got['host'] == to, got; print('THE INSTALLED APP REACHES IT TOO'); kill()
    finally:
        for r in gone: back(r)                             # the next checks on this computer need them
    assert root_of(to.split('//')[1]), 'the certificates did not come back'
