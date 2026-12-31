"""Run on Windows after installing: is the window really Recipe Box's own, and does it do what a window should? Usage: windows_window.py "Recipe Box.exe" [folder for pictures]"""
import ctypes, json, os, re, subprocess, sys, time, urllib.request
from ctypes import wintypes
U = 'http://127.0.0.1:8737/'; u32 = ctypes.windll.user32; EACH = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM); u32.SendMessageW.restype = ctypes.c_ssize_t
def pids(name='Recipe Box.exe'): return {int(l.split('","')[1]) for l in subprocess.run(['tasklist', '/fi', f'imagename eq {name}', '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout.splitlines() if name.lower() in l.lower()}
def text(h): b = ctypes.create_unicode_buffer(500); u32.GetWindowTextW(h, b, 500); return b.value
def windows(*names):
    """Every window that people can see and that belongs to a program called Recipe Box, or to the ones that are named."""
    P, out = set().union(*(pids(n) for n in names or ['Recipe Box.exe'])), []
    def one(h, _):
        i = wintypes.DWORD(); u32.GetWindowThreadProcessId(h, ctypes.byref(i))
        if i.value in P and u32.IsWindowVisible(h) and text(h): out.append((h, text(h)))
        return True
    u32.EnumWindows(EACH(one), 0); return out
def browsers(): return {h for h, _ in windows('msedge.exe', 'chrome.exe', 'firefox.exe')}
def inside(h):
    out = []; u32.EnumChildWindows(h, EACH(lambda c, _: (u32.IsWindowVisible(c) and text(c) and out.append((c, text(c)))) or True), 0); return out
def until(f, n=60, why=''):
    end = time.time() + n
    while time.time() < end:
        try: got = f()
        except OSError: got = None
        if got: return got
        time.sleep(.25)
    f = os.path.expanduser(r'~\Documents\Recipe Box\App data\problem.txt'); snap('it went wrong'); print(subprocess.run(['powershell', '-NoProfile', '-Command', "Get-CimInstance Win32_Process -Filter \"Name='msedgewebview2.exe' or Name='Recipe Box.exe'\"|%{$_.CommandLine};Get-NetTCPConnection -State Listen|?{$_.LocalPort -in 8737,9333}|Out-String"], capture_output=True, text=True).stdout[:6000])
    sys.exit(f'{why}: did not happen. Windows: {[(t, inside(h)) for h, t in windows()]}. {api("about")["text"][-2500:] if answers() else ""} {open(f, encoding="utf8").read()[-2000:] if os.path.exists(f) else ""}')
def answers():
    try: return urllib.request.urlopen(U + 'hello', timeout=2).read()
    except OSError: return None
def api(p, b={}): return json.load(urllib.request.urlopen(urllib.request.Request(U + 'api/' + p, json.dumps(b).encode(), {'Content-Type': 'application/json'}), timeout=60))
def its_own(before):
    """There is one window, called Recipe Box, with a picture, and no browser was opened for it."""
    W = until(windows, 60, 'a window'); time.sleep(3); W = windows(); assert len(W) == 1 and W[0][1] == 'Recipe Box', W
    assert u32.SendMessageW(W[0][0], 0x7F, 1, 0), 'the window has no picture'; new = browsers() - before; assert not new, f'a browser was opened: {[text(h) for h in new]}'
    return W[0][0]
def snap(name):
    if len(sys.argv) > 2 and os.path.isdir(sys.argv[2]):
        from PIL import ImageGrab; ImageGrab.grab().save(os.path.join(sys.argv[2], name + '.png'))
def kill(): subprocess.run(['taskkill', '/f', '/im', 'Recipe Box.exe'], capture_output=True); until(lambda: not pids(), 20, 'stopping it'); time.sleep(1)

def main():
    exe = sys.argv[1]; env = {k: v for k, v in os.environ.items() if k != 'RECIPEBOX_NOWINDOW'}
    run = lambda *a, **e: subprocess.Popen([exe, *a], env={**env, **e}); DEV = {'RECIPEBOX_WINDOW_TEST': '9333'}
    if pids(): kill()
    before = browsers(); t = time.time(); run(**DEV); h = its_own(before); snap('0 opened'); print('opened after', round(time.time() - t, 1), 's; WebView2 programs:', len(pids('msedgewebview2.exe')))
    from playwright.sync_api import sync_playwright
    with sync_playwright() as w:
        until(lambda: any(x['type'] == 'page' and x['url'].startswith(U) for x in json.load(urllib.request.urlopen('http://127.0.0.1:9333/json/list', timeout=2))), 60, 'the page'); b = w.chromium.connect_over_cdp('http://127.0.0.1:9333'); g = b.contexts[0].pages[0]; g.wait_for_selector('#add'); print('the recipes were there after', round(time.time() - t, 1), 's'); time.sleep(1)
        assert not [t for _, t in inside(h) if 'Opening' in t], 'the words are still in front of the page'
        api('settings', {'toured': True, 'onPhone': 'no'}); g.reload(); g.wait_for_selector('#add'); time.sleep(1); snap('1 its own window')
        print('inside:', g.evaluate("({agent:navigator.userAgent,size:[innerWidth,innerHeight,devicePixelRatio],translator:typeof Translator,plain:plainWindow()})")); assert g.evaluate('plainWindow()&&inApp()')
        subprocess.run(['powershell', '-NoProfile', '-Command', "Set-Clipboard 'copied words'"]); u32.SetForegroundWindow(h); assert g.evaluate("Promise.race([navigator.clipboard.readText(),new Promise(k=>setTimeout(()=>k('it asks first'),5000))])").strip() == 'copied words'
        # started again: the same window, and not a second one
        u32.ShowWindow(h, 6); run().wait(30); until(lambda: not u32.IsIconic(h), 10, 'coming back to the front'); assert its_own(before) == h
        # a website opens in the browser, and Recipe Box stays where it is
        g.evaluate("goOut('https://example.com/')"); until(lambda: browsers() - before, 20, 'a link in the browser'); assert g.url.startswith(U); time.sleep(2); before = browsers()
        # typed, and closed at once
        g.evaluate("open({...fresh(),title:'Typed at the last moment',ingredients:[{amount:'1',unit:'cup',item:'rice'}],steps:['Boil.']})"); u32.PostMessageW(h, 0x10, 0, 0)
        until(lambda: not windows(), 15, 'closing'); until(lambda: any(r['title'] == 'Typed at the last moment' for r in api('recipes')), 9, 'saving what was typed last'); until(lambda: not pids('msedgewebview2.exe'), 15, 'the end of the window')
    def timed(what):
        t = time.time(); run(); W = until(windows, 60, 'a window'); a = time.time() - t; until(lambda: windows() and not [x for w, _ in windows() for _, x in inside(w) if 'Opening' in x], 60, 'the page'); print(f'{what}: a window after {a:.1f} s, the recipes after {time.time() - t:.1f} s')
    timed('opened while it still runs'); its_own(before); kill(); timed('opened from nothing')
    # after an update it comes back, but only if it was open
    kill(); p = os.path.expanduser(r'~\Documents\Recipe Box\App data\settings.json'); s = json.load(open(p, encoding='utf8')); json.dump({**s, 'reopen': True}, open(p, 'w', encoding='utf8'))
    run('--updated'); its_own(before); assert not json.load(open(p, encoding='utf8')).get('reopen'); kill(); run('--updated'); until(answers, 40, 'starting'); time.sleep(4); assert not windows(); kill()
    # one that hangs: the next one says so, and starts it again
    run(**DEV); h = its_own(before); stuck, = pids(); k = ctypes.windll.kernel32; k.OpenProcess.restype = ctypes.c_void_p; a = k.OpenProcess(0x800, False, stuck); assert a and ctypes.windll.ntdll.NtSuspendProcess(ctypes.c_void_p(a)) == 0
    run(); find = lambda s: [(c, t) for w, _ in windows() for c, t in inside(w) if s in t]
    until(lambda: find('Start it again'), 60, 'the button for one that hangs'); snap('2 it hangs'); u32.PostMessageW(find('Start it again')[0][0], 0xF5, 0, 0)
    until(lambda: stuck not in pids() and answers(), 60, 'starting again'); its_own(before); kill()
    # a computer without WebView2
    run(RECIPEBOX_NO_WEBVIEW='1'); its_own(before); until(lambda: find('Get it now'), 10, 'the button to get it'); time.sleep(1); snap('3 WebView2 is missing')
    assert urllib.request.urlopen(re.search("GET = '(.+?)'", open('app/window.py', encoding='utf8').read())[1], timeout=60).read(2) == b'MZ', 'Microsoft has no installer there'
    kill(); print('WINDOW WORKED')
if __name__ == '__main__': main()
