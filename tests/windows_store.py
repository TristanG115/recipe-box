"""Run on Windows after installer/store.py: installs the Store package with a throwaway signature, opens it the way the Start menu does, and tries what is different in there."""
import json, os, shutil, subprocess, sys, time, urllib.request
sys.path.insert(0, 'installer'); import store
U = 'http://127.0.0.1:8737/'
def ps(s):                                                   # stops at the first real error; a program that is not running is not one
    p = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', "$ErrorActionPreference='Stop';$ProgressPreference='SilentlyContinue';" + s + ';exit 0'], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if k.upper() != 'PSMODULEPATH'})     # the newer PowerShell leaves its own list there
    if p.returncode: sys.exit(p.stderr or p.stdout)
    return p.stdout.strip()
def api(p, b={}):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(U + 'api/' + p, json.dumps(b).encode(), {'Content-Type': 'application/json'}), timeout=200))
    except urllib.error.HTTPError as e: return json.loads(e.read())
subprocess.run(['taskkill', '/f', '/im', 'Recipe Box.exe'], capture_output=True); time.sleep(2)
t = os.path.abspath('dist/test.msix'); shutil.copy('dist/RecipeBoxStore.msix', t); pub = store.ID['publisher']
mark = ps(f"$c=New-SelfSignedCertificate -Type Custom -Subject '{pub}' -KeyUsage DigitalSignature -CertStoreLocation Cert:\\CurrentUser\\My -TextExtension @('2.5.29.37={{text}}1.3.6.1.5.5.7.3.3','2.5.29.19={{text}}');Export-Certificate -Cert $c -FilePath dist\\t.cer|Out-Null;Import-Certificate -FilePath dist\\t.cer -CertStoreLocation Cert:\\LocalMachine\\TrustedPeople|Out-Null;$c.Thumbprint")
subprocess.run([store.tool('signtool.exe'), 'sign', '/fd', 'SHA256', '/sha1', mark, t], check=True)
fam = ps(f"Add-AppxPackage '{t}';(Get-AppxPackage '{store.ID['name']}').PackageFamilyName"); print('installed', fam)
before = ps("(Get-Process msedge,chrome,firefox -EA SilentlyContinue).Id -join ','")
ps(f"Start-Process 'shell:AppsFolder\\{fam}!RecipeBox'")
for _ in range(60):
    try: urllib.request.urlopen(U + 'hello', timeout=2); break
    except OSError: time.sleep(1)
else: sys.exit('It did not start')
s = api('settings'); print({k: s.get(k) for k in ('store', 'folder', 'program', 'usual', 'version')}); assert s['store'] and 'WindowsApps' in s['program']
docs = ps("[Environment]::GetFolderPath('MyDocuments')"); r = api('save', {'title': 'From the Store', 'ingredients': [{'amount': '1', 'unit': 'cup', 'item': 'rice'}], 'steps': ['Boil.']})
assert os.path.exists(os.path.join(docs, 'Recipe Box', 'App data', 'recipes', r['id'] + '.json')), 'the recipes are not where other programs can see them'
assert api('update', {'force': True})['newer'] == '' and 'Microsoft Store' in api('update/install')['error']
# a browser that the app opens must run outside the package, or it could not save its own settings
time.sleep(6); out = ps(r"""Add-Type 'using System;using System.Text;using System.Runtime.InteropServices;public class P{[DllImport("kernel32")]public static extern IntPtr OpenProcess(int a,bool b,int c);[DllImport("kernel32",CharSet=CharSet.Unicode)]public static extern int GetPackageFullName(IntPtr h,ref int n,StringBuilder s);public static string N(int id){int n=500;var s=new StringBuilder(500);return GetPackageFullName(OpenProcess(0x1000,false,id),ref n,s)==0?s.ToString():"none";}}'
Get-Process 'Recipe Box',msedge,chrome,firefox -EA SilentlyContinue|%{"$($_.Name) $($_.Id) $([P]::N($_.Id))"}""").splitlines(); print('\n'.join(out))
assert any(l.startswith('Recipe Box') and store.ID['name'] + '_' in l for l in out); B = [l for l in out if not l.startswith('Recipe Box') and l.split()[-2] not in before.split(',')]
assert B and not any('RecipeBox' in l for l in B), 'the browser was not opened, or is inside the package'
a = api('alarm/set', {'id': 'storetest1', 'label': 'Pie', 'at': int(time.time() * 1000) + 3600_000}); print('alarm', a); assert a.get('on'), a
api('alarm/stop', {'id': 'storetest1'})
p = api('pdf', {'w': 5, 'h': 8, 'name': 'Store book', 'html': '<h1>Hello</h1>' + '<p>words</p>' * 40}); print('pdf', p); assert os.path.getsize(p['path']) > 1000
subprocess.run(['taskkill', '/f', '/im', 'Recipe Box.exe'], capture_output=True); time.sleep(2)
ps("Start-Process 'recipebox://join/a.example.dev/abcdefghijklmnop'"); time.sleep(8); assert api('settings')['store'], 'an invitation link did not open the Store copy'
ps(f"Get-AppxPackage '{store.ID['name']}'|Remove-AppxPackage"); assert os.path.exists(os.path.join(docs, 'Recipe Box', 'App data', 'recipes', r['id'] + '.json')); print('STORE WORKED')
