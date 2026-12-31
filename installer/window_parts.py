"""Gets the three parts of Microsoft's WebView2 that app/window.py needs, and puts them in app/webview2. Run before building on Windows."""
import hashlib, io, os, urllib.request, zipfile
V, SHA = '1.0.4443.33', 'a570cb0767db31c525040c4f889aa32cedbd71ff92d5fc2e0e98b85f9530d44b'
TO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'webview2')
if __name__ == '__main__':
    with urllib.request.urlopen(f'https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/{V}/microsoft.web.webview2.{V}.nupkg', timeout=120) as f: b = f.read()
    if hashlib.sha256(b).hexdigest() != SHA: raise SystemExit('WebView2 is not the file that was expected.')
    os.makedirs(TO, exist_ok=True); z = zipfile.ZipFile(io.BytesIO(b))
    for n in ('lib/net462/Microsoft.Web.WebView2.Core.dll', 'lib/net462/Microsoft.Web.WebView2.WinForms.dll', 'runtimes/win-x64/native/WebView2Loader.dll'):
        with open(os.path.join(TO, os.path.basename(n)), 'wb') as f: f.write(z.read(n))
    print('WebView2', V)
