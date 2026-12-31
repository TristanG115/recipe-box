"""Sending a release to the Microsoft Store, with a pretend Store that answers as Microsoft's pages say the real one does."""
import copy, http.server, io, json, os, sys, threading, zipfile, pytest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import to_store as T
APP = f'/v1.0/my/applications/{T.PRODUCT}'
def msix(v):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z: z.writestr('AppxManifest.xml', f'<?xml version="1.0"?><Package><Identity Name="a" Publisher="CN=1" Version="{v}" ProcessorArchitecture="x64"/></Package>')
    return b.getvalue()
def sub(v, status='Published'):
    return {'id': '1', 'status': status, 'visibility': 'Public', 'pricing': {'priceId': 'Free', 'trialPeriod': 'NoFreeTrial'}, 'trailers': [{'id': 't'}], 'allowTargetFutureDeviceFamilies': {'Desktop': True},
            'listings': {'en-us': {'baseListing': {'title': 'Recipe Box', 'description': 'Keep it', 'releaseNotes': 'Old'}}}, 'applicationPackages': [{'id': '9', 'fileName': 'RecipeBoxStore.msix', 'fileStatus': 'Uploaded', 'version': v}]}

@pytest.fixture
def shop(monkeypatch):
    class S: subs = {'1': sub('2.0.0.0')}; app = {'id': T.PRODUCT, 'lastPublishedApplicationSubmission': {'id': '1'}}; calls = []; ends = ['CommitStarted', 'PreProcessing']; blob = None; upload = 201; login = 200; app_code = 200
    S.calls = []; S.subs = copy.deepcopy(S.subs); S.app = dict(S.app); S.ends = list(S.ends)
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(s, *a): pass
        def do(s):
            b = s.rfile.read(int(s.headers.get('Content-Length') or 0)); p = s.path; m = s.command; out, code = {}, 200
            if p.endswith('/oauth2/token'): out, code = ({'access_token': 'tok'} if S.login == 200 else {'error_description': 'AADSTS7000222: expired'}), S.login
            elif p.startswith('/blob'): S.blob = (b, s.headers); code = S.upload
            elif p == '/v1.0/my/applications?top=50': out = {'value': [{'id': 'OTHER'}]}
            else:
                assert s.headers['Authorization'] == 'Bearer tok' and s.headers['TenantId'] == 'x' and 'urllib' not in s.headers['User-Agent']; S.calls.append((m, p[len(APP):])); q = p[len(APP):].split('/')
                if m == 'GET' and q == ['']: out, code = S.app, S.app_code
                elif m == 'POST' and len(q) == 2: S.subs['2'] = {**copy.deepcopy(S.subs['1']), 'id': '2', 'status': 'PendingCommit', 'fileUploadUrl': f'http://127.0.0.1:{srv.server_port}/blob?sig=a+b'}; out = S.subs['2']
                elif m == 'POST' and q[-1] == 'commit': out = {'status': 'CommitStarted'}
                elif q[-1] == 'status': out = {'status': S.ends.pop(0), 'statusDetails': {'errors': [{'code': 'PackageValidationFailed', 'details': 'too old'}]}}
                elif m == 'PUT': S.subs[q[2]] = out = json.loads(b)
                elif m == 'DELETE': del S.subs[q[2]]; code = 204
                else: out = S.subs[q[2]]
            s.send_response(code); s.end_headers()
            if code != 204: s.wfile.write(json.dumps(out).encode())
        do_GET = do_POST = do_PUT = do_DELETE = do
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    here = f'http://127.0.0.1:{srv.server_port}'; monkeypatch.setattr(T, 'STORE', here); monkeypatch.setattr(T, 'LOGIN', here); monkeypatch.setattr(T, 'WAIT', 0)
    monkeypatch.setattr(T, 'released', lambda: (2, 0, 2)); monkeypatch.setattr(T, 'package', lambda v: msix('2.0.2.0')); monkeypatch.delenv('GITHUB_STEP_SUMMARY', raising=False)
    monkeypatch.delenv('GITHUB_EVENT_NAME', raising=False)
    for k in T.KEYS: monkeypatch.setenv(k, 'x')
    yield S
    srv.shutdown(); srv.server_close()
writes = lambda S: [c for c in S.calls if c[0] != 'GET']

def test_a_release_is_sent(shop, capsys):
    assert T.main([]) == 0, capsys.readouterr().out
    assert writes(shop) == [('POST', '/submissions'), ('PUT', '/submissions/2'), ('POST', '/submissions/2/commit')] and '2.0.2 is with Microsoft now' in capsys.readouterr().out
    s = shop.subs['2']; old, new = s['applicationPackages']; assert old['fileStatus'] == 'PendingDelete' and new['fileStatus'] == 'PendingUpload'
    body, h = shop.blob; assert h['x-ms-blob-type'] == 'BlockBlob'
    with zipfile.ZipFile(io.BytesIO(body)) as z: assert z.namelist() == [new['fileName']] and z.read(new['fileName']) == msix('2.0.2.0')
    l = s['listings']['en-us']['baseListing']; assert 'three steps' in l['releaseNotes'] and 'Above your recipes, choose' in l['releaseNotes'] and 'new look' not in l['releaseNotes']     # 2.0.2 and 2.0.1, which the Store never had
    assert len(l['releaseNotes']) <= T.NOTES and l['description'] == 'Keep it' and s['trailers'] == [{'id': 't'}] and s['pricing']['priceId'] == 'Free' and 'Generative AI' in s['notesForCertification'] and len(s['notesForCertification']) < 2000

def test_nothing_is_sent_twice(shop, capsys):
    shop.subs['1'] = sub('2.0.2.0'); assert T.main([]) == 0 and not writes(shop) and 'already has 2.0.2' in capsys.readouterr().out
def test_only_looking_changes_nothing(shop, capsys):
    assert T.main(['--look']) == 0 and not writes(shop) and 'would be sent' in capsys.readouterr().out

@pytest.mark.parametrize('status,code,says', [('Certification', 0, '2.0.2 is sent after that'), ('PendingCommit', 1, 'open in Partner Center'), ('CertificationFailed', 1, 'did not take 2.0.1')])
def test_an_update_that_is_open_is_left_alone(shop, capsys, status, code, says):
    shop.subs['5'] = sub('2.0.1.0', status); shop.app['pendingApplicationSubmission'] = {'id': '5'}
    assert T.main([]) == code and not writes(shop) and '5' in shop.subs and says in capsys.readouterr().out

def test_a_try_that_goes_wrong_leaves_nothing_behind(shop, capsys):
    shop.upload = 403; assert T.main([]) == 1 and '2' not in shop.subs; out = capsys.readouterr().out; assert 'could not be uploaded' in out and 'sig=' not in out
    shop.upload = 201; shop.ends = ['CommitFailed']; assert T.main([]) == 1 and '2' not in shop.subs and 'too old' in capsys.readouterr().out
def test_the_wrong_package_is_not_sent(shop, monkeypatch, capsys):
    monkeypatch.setattr(T, 'package', lambda v: msix('2.0.1.0')); assert T.main([]) == 1 and not writes(shop) and 'not 2.0.2.0' in capsys.readouterr().out
def test_a_price_the_store_does_not_take_back(shop):
    shop.subs['1']['pricing']['priceId'] = 'Unknown'; assert T.main([]) == 0 and shop.subs['2']['pricing'] == {'priceId': 'Free', 'trialPeriod': 'NoFreeTrial'}

def test_the_secrets(shop, monkeypatch, capsys):
    shop.login = 401; assert T.main([]) == 1; out = capsys.readouterr().out; assert 'AADSTS7000222' in out and 'STORE_CLIENT_SECRET' in out
    monkeypatch.delenv('STORE_CLIENT_ID'); assert T.main([]) == 1 and 'missing: STORE_CLIENT_ID' in capsys.readouterr().out
    for k in T.KEYS: monkeypatch.delenv(k, raising=False)
    assert T.main([]) == 0 and 'not set up yet' in capsys.readouterr().out
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_dispatch'); assert T.main([]) == 1             # not green when someone pressed the button and nothing happened

def test_the_store_says_no(shop, capsys):
    shop.app_code = 403; assert T.main([]) == 1 and not writes(shop); out = capsys.readouterr().out; assert '(403)' in out and '1 apps, and Recipe Box is not one of them' in out and 'role Manager' in out
def test_a_version_that_is_held_back(shop, monkeypatch, capsys):
    monkeypatch.setattr(T, 'HELD', {(2, 0, 2)}); assert T.main([]) == 0 and not writes(shop) and 'is not sent' in capsys.readouterr().out
