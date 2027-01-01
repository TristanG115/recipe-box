"""Run on GitHub's Windows after installing: a computer that never fetched the certificate a server needs, which is how some home computers are.
It takes certificates away from Windows, so never run it on your own computer.
Usage: windows_certificate.py "Recipe Box.exe" """
import _ssl, hashlib, json, os, socket, ssl, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(ROOT, 'tests'), os.path.join(ROOT, 'app')]
import net

def root_of(name):
    """What vouches for the server here, the way the app did it before: only with what Windows has. Nothing when it cannot be trusted."""
    try:
        with socket.create_connection((name, 443), 20) as s, ssl.create_default_context().wrap_socket(s, server_hostname=name) as t: L = t._sslobj.get_verified_chain()
    except ssl.SSLCertVerificationError as e: print('Python with what Windows has:', e); return None
    print('Vouched for by', ' < '.join(str(dict(y for x in c.get_info()['subject'] for y in x).get('commonName')) for c in L)); return hashlib.sha1(L[-1].public_bytes(_ssl.ENCODING_DER)).hexdigest().upper()
def take(print):
    """Away from every place where Windows keeps it."""
    subprocess.run(['pwsh', '-NoProfile', '-Command', f'''foreach ($n in 'Root', 'AuthRoot', 'CA') {{
      $s = [Security.Cryptography.X509Certificates.X509Store]::new($n, 'LocalMachine'); $s.Open('ReadWrite')
      foreach ($c in @($s.Certificates)) {{ if ($c.Thumbprint -eq '{print}') {{ "Taken from ${{n}}: $($c.Subject)"; $s.Remove($c) }} }}; $s.Close() }}'''], check=True)

if __name__ == '__main__':
    assert os.environ.get('GITHUB_ACTIONS'), 'only on GitHub'
    with open(os.path.join(ROOT, 'feedback.json'), encoding='utf-8') as f: to = json.load(f)['to']
    for _ in range(8):
        r = root_of(to.split('//')[1])
        if not r: break
        take(r)
    else: raise AssertionError('Windows still has a certificate for it, so this shows nothing')
    print(net.look(to)); net.ready(); import family; assert 'version' in family.call(to, '/version'); print('REACHED WITH THE CERTIFICATES OF RECIPE BOX')
    if len(sys.argv) > 1:
        from windows_window import answers, api, kill, pids, until
        if pids(): kill()
        subprocess.Popen([sys.argv[1]], env={**os.environ, 'RECIPEBOX_NOWINDOW': '1'}); until(answers, 60, 'the app to start')
        got = api('family/check', {'url': to}); assert got['host'] == to, got; print('THE INSTALLED APP REACHES IT TOO'); kill()
