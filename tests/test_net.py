"""Reaching a server when Windows lacks its certificate, and saying what went wrong."""
import shutil, socket, subprocess, threading, urllib.error, urllib.request, pytest, family as Y

def test_a_server_whose_certificate_windows_does_not_have(tmp_path, monkeypatch):
    """The browser opens the link, and the app could not: Python only knows the certificates that Windows already fetched."""
    import net, ssl, http.server
    if not shutil.which('openssl'): pytest.skip('needs openssl')
    c, k = str(tmp_path / 'c.pem'), str(tmp_path / 'k.pem'); old = urllib.request._opener
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', k, '-out', c, '-days', '2', '-subj', '/CN=localhost', '-addext', 'subjectAltName=DNS:localhost'], check=True, capture_output=True)
    class Answer(http.server.BaseHTTPRequestHandler):
        def do_GET(s): b = b'{"ok": 1}' if s.path == '/v2/me' else b'<h1>Please sign in</h1>'; s.send_response(200); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
        def log_message(s, *a): pass
    v = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Answer); t = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); t.load_cert_chain(c, k); v.socket = t.wrap_socket(v.socket, server_side=True)
    threading.Thread(target=v.serve_forever, daemon=True).start(); at = f'https://localhost:{v.server_port}'
    try:
        net.ready()
        with pytest.raises(ValueError, match='could not be reached, because this computer does not trust'): Y.call(at, '/v2/me')
        monkeypatch.setattr(net.certifi, 'where', lambda: c); net.ready(); assert Y.call(at, '/v2/me') == {'ok': 1}
        with pytest.raises(ValueError, match='could not be reached, because something else answered'): Y.call(at, '/v2/other')
        def broken(*a, **k): raise ssl.SSLError('nested asn1 error')
        monkeypatch.setattr(ssl, 'create_default_context', broken); net.ready(); assert Y.call(at, '/v2/me') == {'ok': 1}
    finally: urllib.request.install_opener(old); v.shutdown()

def test_why_a_family_could_not_be_reached():
    import net, ssl
    late = ssl.SSLCertVerificationError('x'); late.verify_code = 10
    for e, says in ((urllib.error.URLError(late), 'date and time'), (TimeoutError(), 'too long'), (urllib.error.URLError(socket.gaierror(11001, 'x')), 'address was not found'), (ConnectionResetError(), 'closed'), (OSError(), 'Try again later')):
        assert 'could not be reached' in net.why(e) and says in net.why(e)      # the page and the notes look for the first words

def test_a_report_of_the_way_to_a_server_holds_no_invitation(tmp_path, monkeypatch):
    import app as M, feedback as F, net
    s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close(); at = f'http://127.0.0.1:{port}'      # nobody is there
    monkeypatch.setattr(M, 'NOTES', str(tmp_path)); monkeypatch.setattr(M, 'recipes', lambda: []); monkeypatch.setattr(F, 'maker', lambda: at); monkeypatch.setattr(M, 'option', lambda **k: {'me': 'David'})
    r = M.unreached({'why': f'{at}/join/SecretSecret_123 could not be reached', 'host': f'{at}/join/SecretSecret_123'}); said = r['note']['text'] + r['note']['details']
    assert not r['sent'] and r['to'] == at and 'Connection: ConnectionRefusedError' in said and 'Secret' not in said and 'David' not in said and not list(tmp_path.glob('*/not sent yet'))      # nothing that goes out later with a name
    got = []; monkeypatch.setattr(F, 'straight', lambda who, family: got.append); r = M.unreached({'why': 'x', 'host': at}); assert r == {'sent': True} and len(got) == 1
    monkeypatch.setattr(M, 'option', lambda **k: {'missed': False}); assert M.unreached({'why': 'x', 'host': at}) == {'off': True} and len(got) == 1
