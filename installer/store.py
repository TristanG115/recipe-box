"""Makes dist/RecipeBoxStore.msix, the file for the Microsoft Store, out of dist/Recipe Box. It is not signed: the Store does that."""
import glob, json, os, re, shutil, subprocess, sys
from xml.sax.saxutils import escape
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'app'))
from version import VERSION
with open(os.path.join(HERE, 'store.json'), encoding='utf-8') as f: ID = {k: escape(v, {'"': '&quot;'}) for k, v in json.load(f).items()}
MANIFEST = f'''<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10" xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10" xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities" IgnorableNamespaces="uap rescap">
  <Identity Name="{ID['name']}" Publisher="{ID['publisher']}" Version="{VERSION}.0" ProcessorArchitecture="x64"/>
  <Properties><DisplayName>{ID['displayName']}</DisplayName><PublisherDisplayName>{ID['publisherDisplayName']}</PublisherDisplayName><Logo>Assets\\StoreLogo.png</Logo></Properties>
  <Dependencies><TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0" MaxVersionTested="10.0.26100.0"/></Dependencies>
  <Resources><Resource Language="en-us"/></Resources>
  <Applications>
    <Application Id="RecipeBox" Executable="Recipe Box.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="{ID['displayName']}" Description="Write, find, print and share your family's recipes" BackgroundColor="transparent" Square150x150Logo="Assets\\Square150x150Logo.png" Square44x44Logo="Assets\\Square44x44Logo.png"/>
      <Extensions><uap:Extension Category="windows.protocol"><uap:Protocol Name="recipebox"><uap:DisplayName>Recipe Box invitation</uap:DisplayName></uap:Protocol></uap:Extension></Extensions>
    </Application>
  </Applications>
  <Capabilities><rescap:Capability Name="runFullTrust"/></Capabilities>
</Package>
'''
def tool(name):
    L = sorted(glob.glob(os.path.join(os.environ.get('ProgramFiles(x86)', ''), 'Windows Kits', '10', 'bin', '10.*', 'x64', name)), key=lambda p: [int(x) for x in re.findall(r'\d+', p.split('bin')[1])])
    return L[-1] if L else sys.exit(f'{name} was not found. Install the Windows SDK.')
def build(dist='dist'):
    d = os.path.join(dist, 'store'); shutil.rmtree(d, ignore_errors=True); shutil.copytree(os.path.join(dist, 'Recipe Box'), d); a = os.path.join(d, 'Assets'); os.makedirs(a)
    with open(os.path.join(d, 'AppxManifest.xml'), 'w', encoding='utf-8') as f: f.write(MANIFEST)
    icon = Image.open(os.path.join(HERE, '..', 'app', 'web', 'icon-512.png')).convert('RGBA')
    for n, s in (('StoreLogo', 50), ('Square150x150Logo', 150), ('Square44x44Logo', 44), *[(f'Square44x44Logo.targetsize-{s}{x}', s) for s in (16, 24, 32, 48, 256) for x in ('', '_altform-unplated')]): icon.resize((s, s), Image.LANCZOS).save(os.path.join(a, n + '.png'))
    run = lambda *q: subprocess.run(q, check=True, stdout=subprocess.DEVNULL)
    cfg = os.path.join(dist, 'priconfig.xml'); run(tool('makepri.exe'), 'createconfig', '/cf', cfg, '/dq', 'en-US', '/o')           # lets Windows find the sharp icons
    run(tool('makepri.exe'), 'new', '/pr', d, '/cf', cfg, '/of', os.path.join(d, 'resources.pri'), '/mn', os.path.join(d, 'AppxManifest.xml'), '/o')
    out = os.path.join(dist, 'RecipeBoxStore.msix'); run(tool('makeappx.exe'), 'pack', '/d', d, '/p', out, '/o'); return out
if __name__ == '__main__': print(build(), VERSION, ID['name'])
