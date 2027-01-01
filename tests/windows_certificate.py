"""Run on GitHub's Windows after installing: a computer that never fetched the certificate a server needs, which is how some home computers are.
It takes certificates away from Windows, so never run it on your own computer.
Usage: windows_certificate.py "Recipe Box.exe" """
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from windows_window import api, kill, pids, until, answers
AWAY = 'GTS Root|GlobalSign'                                 # Google's, which Cloudflare uses for workers.dev, and the older one that vouches for it
TAKE = f'''foreach ($n in 'Root', 'AuthRoot') {{
  $s = [Security.Cryptography.X509Certificates.X509Store]::new($n, 'LocalMachine'); $s.Open('ReadWrite')
  foreach ($c in @($s.Certificates)) {{ if ($c.Subject -match '{AWAY}') {{ "$n  $($c.Subject)"; $s.Remove($c) }} }}
  $s.Close() }}'''
PLAIN = 'import urllib.request, sys; urllib.request.urlopen(sys.argv[1], timeout=20)'

if __name__ == '__main__':
    assert os.environ.get('GITHUB_ACTIONS'), 'only on GitHub'
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'feedback.json'), encoding='utf-8') as f: to = json.load(f)['to']
    if pids(): kill()
    subprocess.run(['pwsh', '-NoProfile', '-Command', TAKE], check=True)
    # the same as the app did before: only what Windows has
    p = subprocess.run([sys.executable, '-c', PLAIN, to + '/version'], capture_output=True, text=True); print(p.stderr[-300:]); assert 'CERTIFICATE_VERIFY_FAILED' in p.stderr, 'the certificate is still there, so this shows nothing'
    subprocess.Popen([sys.argv[1]], env={**os.environ, 'RECIPEBOX_NOWINDOW': '1'}); until(answers, 60, 'the app to start')
    got = api('family/check', {'url': to}); assert got['host'] == to, got; print('REACHED WITHOUT THE CERTIFICATE OF WINDOWS'); kill()
