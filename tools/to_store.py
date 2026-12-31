"""Sends the newest release on GitHub to the Microsoft Store, with what is new. GitHub runs this (.github/workflows/store.yml).

It only does something when the Store is behind, so it can run as often as you like. Everything else on the Store page stays as it is.
It never throws away an update that someone has open in Partner Center, and never stops one that Microsoft is looking at.
--look only says what it would do. The three STORE_ values are secrets in the repository's settings; README.md says where they come from.
"""
import argparse, glob, io, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'app'))
import updater
PRODUCT = '9MSQ97HMGR5T'
STORE = 'https://manage.devcenter.microsoft.com'
LOGIN = 'https://login.microsoftonline.com'
PAGE = f'https://partner.microsoft.com/dashboard/products/{PRODUCT}/overview'
KEYS = ('STORE_TENANT_ID', 'STORE_CLIENT_ID', 'STORE_CLIENT_SECRET')
WITH_MICROSOFT = ('CommitStarted', 'PreProcessing', 'Certification', 'PendingPublication', 'Release', 'Publishing')
NOTES = 1500                                                # the most letters the Store takes for What's new
HELD = {(2, 1, 0)}                                         # not sent: looking through thousands of photos can freeze it, and the version after it would have to wait
WAIT = 20                                                   # seconds between two looks at how it is going
class Stop(Exception): pass

def http(method, url, body=None, headers={}, timeout=120):
    with urllib.request.urlopen(urllib.request.Request(url, body, headers, method=method), timeout=timeout) as f: return f.read()

class Store:
    def __init__(s, tenant, client, secret):
        s.head = {'TenantId': tenant, 'User-Agent': 'recipe-box'}      # Microsoft's own tool sends the first, and its Python example the second
        form = urllib.parse.urlencode({'grant_type': 'client_credentials', 'client_id': client, 'client_secret': secret, 'resource': 'https://manage.devcenter.microsoft.com'}).encode()
        try: s.token = json.loads(http('POST', f'{LOGIN}/{urllib.parse.quote(tenant, safe="")}/oauth2/token', form))['access_token']
        except urllib.error.HTTPError as e:
            code = re.search(r'AADSTS\d+', e.read().decode(errors='replace'))
            raise Stop(f'Microsoft did not accept the sign-in ({code[0] if code else e.code}). The key may have run out: make a new one in Partner Center, and put it in the secret STORE_CLIENT_SECRET.')
    def __call__(s, method, path='', body=None):
        data = b'' if body is None and method == 'POST' else None if body is None else json.dumps(body).encode()
        try: r = http(method, f'{STORE}/v1.0/my/applications/{PRODUCT}{path}', data, {**s.head, 'Authorization': 'Bearer ' + s.token, 'Content-Type': 'application/json'})
        except urllib.error.HTTPError as e:
            if e.code in (401, 403) and method == 'GET' and not path: raise Stop(s.refused(e))
            raise Stop(f'The Store answered {e.code} to {method} {path or "/"}: {e.read().decode(errors="replace")[:600]}')
        return json.loads(r) if r.strip() else {}
    def refused(s, e):
        """Why the Store may have said no. Anyone can read what GitHub prints, so no names or numbers of the account are in it."""
        said = e.read().decode(errors='replace')[:300].replace(s.head['TenantId'], '(tenant)'); by = {k: v for k, v in e.headers.items() if k.lower() in ('server', 'ms-correlationid', 'request-id', 'x-ms-request-id', 'x-azure-ref')}
        try: L = json.loads(http('GET', f'{STORE}/v1.0/my/applications?top=50', None, {**s.head, 'Authorization': 'Bearer ' + s.token})); more = 'It shows this account ' + str(len(L.get('value') or [])) + ' apps, ' + ('and Recipe Box is one of them.' if any(a.get('id', '').upper() == PRODUCT for a in L.get('value') or []) else 'and Recipe Box is not one of them.')
        except urllib.error.HTTPError as x: more = f'It does not show the list of apps either ({x.code}).'
        return f'Microsoft accepted the sign-in, but the Store refused to show Recipe Box ({e.code}). {more}\nThe application needs the role Manager in Partner Center, and a new one can take a while to work.\nIt said: {said or "nothing"} {by}'

def newest(sub):
    """The highest version in a submission, such as 2.0.1"""
    V = [updater.num(p['version']) for p in sub.get('applicationPackages') or [] if p.get('version') and p.get('fileStatus') != 'PendingDelete']
    return max(V) if V else None
show = lambda v: '.'.join(map(str, v))

def whats_new(since, upto):
    """The lines of every version the Store has not had yet, newest first, as many as fit."""
    out = ''
    for l in (i for v in updater.news(since) if updater.num(v['version']) <= upto for i in v['items']):
        if len(out) + len(l) + 1 > NOTES: break
        out += l + '\n'
    return out.strip()

def gh(*a): return subprocess.run(['gh', *a], check=True, stdout=subprocess.PIPE, text=True).stdout.strip()
def released(): return updater.num(gh('release', 'view', '--json', 'tagName', '--jq', '.tagName'))
def package(v):
    """The package that was built and tested together with this release."""
    sha = gh('api', f'repos/{{owner}}/{{repo}}/commits/v{show(v)}', '--jq', '.sha')
    run = gh('run', 'list', '--workflow', 'build.yml', '--branch', 'main', '--event', 'push', '--commit', sha, '--status', 'success', '--json', 'databaseId', '--jq', '.[0].databaseId // empty')
    if not run: raise Stop(f'No finished build of {show(v)} was found.')
    with tempfile.TemporaryDirectory() as d:
        gh('run', 'download', run, '-n', 'RecipeBoxStore', '-D', d)
        with open(glob.glob(os.path.join(d, '*.msix'))[0], 'rb') as f: return f.read()
def right(msix, v):
    with zipfile.ZipFile(io.BytesIO(msix)) as z: m = re.search(r'<Identity [^>]*?\bVersion="([\d.]+)"', z.read('AppxManifest.xml').decode())
    if not m or m[1] != show(v) + '.0': raise Stop(f'The package says it is {m and m[1]}, not {show(v)}.0.')

def change(sub, name, notes):
    """The update is a copy of what is in the Store now. Only the package, What's new and the notes for the people who check it are changed."""
    for p in sub['applicationPackages']: p['fileStatus'] = 'PendingDelete'
    sub['applicationPackages'].append({'fileName': name, 'fileStatus': 'PendingUpload', 'minimumDirectXVersion': 'None', 'minimumSystemRam': 'None'})
    if notes:
        for l in sub['listings'].values(): l['baseListing']['releaseNotes'] = notes
    with open(os.path.join(HERE, '..', 'installer', 'store_review.txt'), encoding='utf-8') as f: sub['notesForCertification'] = f.read().strip()
    price = sub.get('pricing') or {}                         # newer accounts get a price here that the Store does not take back. Recipe Box is free.
    if not re.fullmatch(r'Free|NotAvailable|Tier\d+', price.get('priceId') or ''): sub['pricing'] = {**price, 'priceId': 'Free'}
    return sub

def problems(st): return '\n'.join(f"- {e.get('code')}: {e.get('details')}" for e in (st.get('statusDetails') or {}).get('errors') or [])

def send(store, look=False):
    want = released(); app = store('GET'); live = app.get('lastPublishedApplicationSubmission'); open_ = app.get('pendingApplicationSubmission')
    if not live: raise Stop('Recipe Box is not in the Store yet. The first version has to be sent by hand.')
    have = newest(store('GET', f"/submissions/{live['id']}"))
    if not have: raise Stop('The Store did not say which version it has.')
    if have >= want: return f'The Store already has {show(have)}.'
    if open_:
        sub = store('GET', f"/submissions/{open_['id']}"); v = newest(sub); name = show(v) if v else 'an update'; s = sub.get('status')
        if s in WITH_MICROSOFT: return f'Microsoft is still looking at {name} ({s}).' + ('' if v and v >= want else f' {show(want)} is sent after that.')
        if s and s.endswith('Failed'): raise Stop(f'Microsoft did not take {name} ({s}). See why, and fix or delete that update: {PAGE}\n{problems(sub)}')
        raise Stop(f'An update is open in Partner Center and was not sent. Send it or delete it there, and {show(want)} goes by itself after that: {PAGE}')
    notes = whats_new(show(have), want)
    if look: return f'The Store has {show(have)}, and {show(want)} would be sent now, with this:\n\n{notes}'
    if want in HELD: return f'{show(want)} is not sent to the Store. The version after it is.'
    msix = package(want); right(msix, want); file = f'RecipeBoxStore-{show(want)}.msix'
    sub = store('POST', '/submissions'); at = f"/submissions/{sub['id']}"
    try:
        store('PUT', at, change(sub, file, notes)); z = io.BytesIO()
        with zipfile.ZipFile(z, 'w', zipfile.ZIP_STORED) as f: f.writestr(file, msix)
        try: http('PUT', sub['fileUploadUrl'].replace('+', '%2B'), z.getvalue(), {'x-ms-blob-type': 'BlockBlob', 'Content-Type': 'application/zip'}, 600)
        except urllib.error.HTTPError as e: raise Stop(f'The package could not be uploaded ({e.code}).')
    except BaseException:                                    # nothing was sent, so do not leave half an update in the way of the next try
        try: store('DELETE', at)
        except (Stop, OSError): print(f'The half-made update could not be deleted. Delete it there: {PAGE}')
        raise
    store('POST', at + '/commit'); st = {'status': 'CommitStarted'}
    for _ in range(90):
        time.sleep(WAIT)
        try: st = store('GET', at + '/status')
        except (Stop, OSError) as e: print(e); continue
        if st['status'] != 'CommitStarted': break
    if st['status'].endswith('Failed'):
        if st['status'] == 'CommitFailed': store('DELETE', at)
        raise Stop(f"The Store did not take {show(want)} ({st['status']}).\n{problems(st)}")
    return f"{show(want)} is with Microsoft now ({st['status']}). They look at it, which can take a few days, and then people get it.\n\n{notes}"

def main(argv=None):
    p = argparse.ArgumentParser(); p.add_argument('--look', action='store_true'); a = p.parse_args(argv); K = [os.environ.get(k, '').strip() for k in KEYS]
    try:
        if not any(K): t, code = 'Sending to the Microsoft Store is not set up yet. README.md says how.', int(os.environ.get('GITHUB_EVENT_NAME') == 'workflow_dispatch')      # someone who presses the button should see that nothing happened
        elif not all(K): raise Stop('These secrets are missing: ' + ', '.join(k for k, v in zip(KEYS, K) if not v))
        else: t, code = send(Store(*K), a.look), 0
    except Stop as e: t, code = str(e), 1
    print(t)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8') as f: f.write(t + '\n')
    return code
if __name__ == '__main__': sys.exit(main())
