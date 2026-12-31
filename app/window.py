"""The window of Recipe Box on Windows. It belongs to Recipe Box itself, so the taskbar shows and pins Recipe Box with its own name and picture.
What is inside is drawn by WebView2, a part of Windows made from the same engine as Edge. A few computers with Windows 10 do not have it. Then, and whenever something else is wrong, the window says so in words, with a button that helps."""
import os, re, subprocess, sys, tempfile, threading, time, urllib.request, webbrowser
from store import PACKAGE, _ask
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'webview2')      # put there by installer/window_parts.py
opened = []                                                # every window there is, also one that is still being made
lock = threading.Lock(); N = None; browser = False       # browser: someone chose to use it for now
slow = 25                                                  # seconds until the window says that there is no answer
PAPER, INK = (0xf5, 0xf8, 0xf2), (0x2d, 0x45, 0x17)      # --desk and --leaf2 in app.css
TESTED = os.environ.get('RECIPEBOX_WINDOW_TEST')            # a port, so that tests/windows_window.py can press things in the window
GET = 'https://go.microsoft.com/fwlink/p/?LinkId=2124703'       # Microsoft's own small installer for WebView2
# saves what was just typed before the window goes. If that fails the window stays, so nothing is lost without a word.
LEAVE = "(async()=>{let ok=true;try{await flush();ok=document.querySelector('#saved')?.textContent!=='Not saved'}catch{}chrome.webview.postMessage(ok?'bye':'stay')})()"

def folder():
    """Where WebView2 keeps its own files. Not with the recipes: that folder is often copied to OneDrive."""
    base = os.environ.get('LOCALAPPDATA') or os.path.expanduser(r'~\AppData\Local')
    return os.path.join(base, 'Packages', _ask('GetCurrentPackageFamilyName'), 'LocalState', 'Window') if PACKAGE else os.path.join(base, 'Recipe Box', 'Window')
def note(e):
    import feedback; feedback.slip('window', e)
def safe(f):
    """An error in here must not become a Windows error message."""
    def g(*a):
        try: f(*a)
        except Exception as e: note(e)
    return g
def ready():
    """Loads the parts, once. False when this computer cannot do it."""
    global N
    if N is None:
        N = False
        if sys.platform == 'win32' and os.path.isdir(PARTS):
            try:
                import ctypes; ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))      # sharp letters on every screen
                import pythonnet; pythonnet.load('netfx'); import clr
                for d in ('System.Windows.Forms', 'System.Drawing', os.path.join(PARTS, 'Microsoft.Web.WebView2.Core.dll'), os.path.join(PARTS, 'Microsoft.Web.WebView2.WinForms.dll')): clr.AddReference(d)
                import System, System.Windows.Forms as F, System.Drawing as G
                from Microsoft.Web.WebView2 import Core, WinForms
                Core.CoreWebView2Environment.SetLoaderDllFolderPath(PARTS)
                F.Application.EnableVisualStyles(); N = (System, F, G, Core, WinForms)
            except Exception as e: note(e)
    return N

def engine():
    """The version of WebView2 on this computer, or nothing."""
    if os.environ.get('RECIPEBOX_NO_WEBVIEW'): return ''
    try: return str(N[3].CoreWebView2Environment.GetAvailableBrowserVersionString() or '')
    except Exception: return ''
def get_engine():
    """Asks Microsoft for WebView2 and installs it for this person. No password is needed."""
    d = tempfile.mkdtemp(prefix='recipebox-'); p = os.path.join(d, 'MicrosoftEdgeWebview2Setup.exe')
    with urllib.request.urlopen(GET, timeout=60) as f, open(p, 'wb') as o: o.write(f.read())
    subprocess.run([p, '/silent', '/install'], timeout=900)
def start_again():
    """Ends every Recipe Box that is running, also one that is stuck, and starts a new one."""
    subprocess.run(['taskkill', '/f', '/im', os.path.basename(sys.executable), '/fi', f'PID ne {os.getpid()}'], capture_output=True, creationflags=0x08000000)
    subprocess.Popen([sys.executable], close_fds=True); os._exit(0)

class Window:
    def __init__(s, url, instead): s.url = url; s.instead = instead; s.home = '/'.join(url.split('/')[:3]) + '/'; s.form = s.view = None; s.handle = 0; s.seen = s.leaving = s.done = False; s.falls = 0
    def run(s):
        try: s.make(); N[1].Application.Run(s.form)
        except Exception as e: note(e); s.done = True; s.instead()                 # there is no window to say anything in
        finally:
            with lock: s in opened and opened.remove(s)
    def say(s, text, *buttons):
        """Words in the middle of the window, and buttons under them: (name, what it does)."""
        F = N[1]; s.words.Text = text; s.row.Controls.Clear()
        for name, do in buttons:
            b = F.Button(); b.Text = name; b.AutoSize = True; b.Font = s.words.Font; b.Padding = F.Padding(14, 6, 14, 6); b.Margin = F.Padding(8, 24, 8, 8); b.BackColor = N[2].Color.White; b.FlatStyle = F.FlatStyle.Flat; b.Click += safe(lambda *a, do=do: do()); s.row.Controls.Add(b)
        s.page.Visible = True; s.page.BringToFront()
    def anew(s):
        """The same page in a new window."""
        s.done = True; show(s.url, s.instead, True); s.form.Close()
    def in_browser(s):
        global browser; browser = True; s.done = True; s.instead(); s.form.Close()
    def broken(s, e):
        """The part that draws the pages does not work."""
        note(e); s.slow.Stop(); s.seen = False; s.say('Recipe Box could not show its pages. Your recipes are safe.', ('Try again', s.anew), ('Open it in the browser', s.in_browser))
    def missing(s):
        s.say('Recipe Box needs a small free part of Windows that is not on this computer yet.\nIt is called WebView2 and comes from Microsoft.', ('Get it now', s.fetch), ('Open it in the browser', s.in_browser))
    def fetch(s):
        s.say('Getting it from Microsoft. This takes a minute or two\u2026')
        def work():
            try: get_engine()
            except Exception as e: note(e)
            s.later(s.anew if engine() else lambda: s.say('That did not work. Check the internet connection.', ('Try again', s.fetch), ('Open it in the browser', s.in_browser)))
        threading.Thread(target=work, daemon=True).start()
    def make(s):
        System, F, G, Core, W = N; s.form = f = F.Form(); area = F.Screen.PrimaryScreen.WorkingArea
        f.Text = 'Recipe Box'; f.BackColor = G.Color.FromArgb(*PAPER); f.Size = G.Size(area.Width * 4 // 5, area.Height * 4 // 5); f.StartPosition = F.FormStartPosition.CenterScreen; f.WindowState = F.FormWindowState.Maximized
        try: f.Icon = G.Icon.ExtractAssociatedIcon(sys.executable)
        except Exception as e: note(e)
        s.words = L = F.Label(); L.AutoSize = True; L.Anchor = F.AnchorStyles(0); L.TextAlign = G.ContentAlignment.MiddleCenter; L.Font = G.Font('Segoe UI', 16.0); L.ForeColor = G.Color.FromArgb(*INK)
        s.row = R = F.FlowLayoutPanel(); R.AutoSize = True; R.Anchor = F.AnchorStyles(0)
        s.page = P = F.TableLayoutPanel(); P.Dock = F.DockStyle.Fill; P.BackColor = f.BackColor; P.ColumnCount = 1; P.RowCount = 4; P.ColumnStyles.Add(F.ColumnStyle(F.SizeType.Percent, 100.0))
        for k, n in ((F.SizeType.Percent, 50.0), (F.SizeType.AutoSize, 0.0), (F.SizeType.AutoSize, 0.0), (F.SizeType.Percent, 50.0)): P.RowStyles.Add(F.RowStyle(k, n))
        P.Controls.Add(L, 0, 1); P.Controls.Add(R, 0, 2); f.Controls.Add(P); f.Shown += safe(s.on_shown); f.FormClosing += safe(s.on_closing); s.slow = F.Timer(); s.end = F.Timer()
        if not engine(): return s.missing()
        s.say('Opening Recipe Box\u2026')
        s.view = v = W.WebView2(); v.Dock = F.DockStyle.Fill; p = W.CoreWebView2CreationProperties(); p.UserDataFolder = folder(); p.AdditionalBrowserArguments = f'--remote-debugging-port={int(TESTED)}' if TESTED else None; v.CreationProperties = p; v.DefaultBackgroundColor = f.BackColor
        f.Controls.Add(v); s.page.BringToFront(); s.slow.Interval = slow * 1000; s.slow.Tick += safe(s.on_slow); s.slow.Start()
        s.end.Interval = 10000; s.end.Tick += safe(lambda *a: s.go())
        v.CoreWebView2InitializationCompleted += safe(s.on_ready); f.Load += safe(lambda *a: v.EnsureCoreWebView2Async(None))
    def on_shown(s, *a):
        s.handle = s.form.Handle.ToInt64(); s.form.TopMost = True; s.form.Activate(); s.form.TopMost = False      # in front, also when a button in the browser asked for it
    def on_slow(s, *a):
        s.slow.Stop()
        if not s.seen: s.say('Recipe Box is not answering yet. It may be busy with a lot of files.\nYou can wait, or start it again. Your recipes are safe.', ('Start it again', start_again))
    def on_ready(s, _, e):
        if not e.IsSuccess: return s.broken(ValueError(str(e.InitializationException.Message)))
        c = s.view.CoreWebView2; o = c.Settings; o.AreDevToolsEnabled = bool(TESTED); o.IsStatusBarEnabled = False
        c.NavigationStarting += safe(s.on_going); c.NavigationCompleted += safe(s.on_there); c.NewWindowRequested += safe(s.on_link); c.PermissionRequested += safe(s.on_may); c.WebMessageReceived += safe(s.on_word); c.ProcessFailed += safe(s.on_fall)
        c.Navigate(s.url)
    def on_there(s, _, e):
        if e.IsSuccess: s.seen = True; s.slow.Stop(); s.page.Visible = False
        elif not s.seen: threading.Timer(1.5, lambda: s.later(lambda: s.view.CoreWebView2.Navigate(s.url))).start()
    def later(s, f):
        try: s.form.BeginInvoke(N[0].Action(safe(f)))
        except Exception: pass                             # closed in the meantime
    def outside(s, u):
        if u.lower().startswith(('http://', 'https://')): threading.Thread(target=webbrowser.open, args=(u,), daemon=True).start()
    def on_going(s, _, e):
        u = str(e.Uri)
        if u.lower().startswith(('http://', 'https://')) and not u.startswith(s.home): e.Cancel = True; s.outside(u)
    def on_link(s, _, e): e.Handled = True; s.outside(str(e.Uri))      # a link to a website opens where the person is signed in
    def on_may(s, _, e):
        if str(e.Uri).startswith(s.home) and e.PermissionKind == N[3].CoreWebView2PermissionKind.ClipboardRead: e.State = N[3].CoreWebView2PermissionState.Allow
    def on_fall(s, _, e):
        s.falls += 1; bad = ValueError(f'The window stopped: {e.ProcessFailedKind}'); K = N[3].CoreWebView2ProcessFailedKind
        if e.ProcessFailedKind == K.BrowserProcessExited or e.ProcessFailedKind == K.RenderProcessExited and s.falls > 3: s.broken(bad)
        else:
            note(bad)
            if e.ProcessFailedKind == K.RenderProcessExited: s.view.CoreWebView2.Reload()
    def on_closing(s, _, e):
        if s.done or not s.seen or e.CloseReason != N[1].CloseReason.UserClosing: s.done = True; return
        e.Cancel = True
        if s.leaving: return
        s.leaving = True; s.form.Hide(); s.end.Start(); s.view.CoreWebView2.ExecuteScriptAsync(LEAVE)
    def on_word(s, _, e):
        w = str(e.TryGetWebMessageAsString())
        if not s.leaving: return
        if w == 'bye': s.go()
        elif w == 'stay': s.end.Stop(); s.leaving = False; s.form.Show(); s.form.Activate()
    def go(s): s.end.Stop(); s.done = True; s.form.Close()
    def front(s):
        import ctypes; u = ctypes.windll.user32; h = ctypes.c_void_p(s.handle)
        if s.handle: u.IsIconic(h) and u.ShowWindow(h, 9); u.SetForegroundWindow(h)

def show(url, instead, another=False):
    """Opens the window, or brings the one there is to the front. False when this computer cannot do it. instead: opens it in the browser, when someone presses that."""
    if not ready(): return False
    with lock:
        w = next((w for w in opened if not w.leaving and not w.done), None)
        if w and not another: w.front(); return True
        w = Window(url, instead); opened.append(w)
    from System.Threading import Thread, ThreadStart, ApartmentState
    t = Thread(ThreadStart(w.run)); t.SetApartmentState(ApartmentState.STA); t.IsBackground = True; t.Start(); return True
def can(): return not browser and bool(ready()) and bool(engine())
def close_other(title):
    """Closes the window of a browser with this title, which only our own page has."""
    if not re.fullmatch(r'Recipe Box [a-z0-9]{6,12}', title): return
    import ctypes; from ctypes import wintypes; u = ctypes.windll.user32; found = []
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def one(h, _):
        b = ctypes.create_unicode_buffer(300); u.GetWindowTextW(h, b, 300)
        if title in b.value: found.append(h)
        return True
    for _ in range(40):
        found.clear(); u.EnumWindows(one, 0)
        for h in found: u.PostMessageW(h, 0x10, 0, 0)
        time.sleep(.5)
        if found: return
def stay():
    """Waits until every window is closed."""
    while opened: time.sleep(.3)
