import os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
os.environ['RECIPEBOX_DATA'] = tempfile.mkdtemp()
os.environ['RECIPEBOX_NOWINDOW'] = '1'
os.environ['RECIPEBOX_FEEDBACK_AT'] = 'http://127.0.0.1:9/feedback.json'

def pytest_terminal_summary(terminalreporter):
    """On GitHub, the name and the reason of a failure are shown on the page of the run, which anyone can read. The full log needs a sign-in."""
    if not os.environ.get('GITHUB_ACTIONS'): return
    for r in (terminalreporter.stats.get('failed', []) + terminalreporter.stats.get('error', []))[:9]:
        say = '\n'.join([l for l in str(r.longrepr).splitlines() if l.startswith('E ')][:12]) or str(r.longrepr)[-600:]
        for a, b in (('%', '%25'), ('\r', ''), ('\n', '%0A')): say = say.replace(a, b)
        terminalreporter.write_line(f'::error title={r.nodeid.replace("::", " > ").replace(":", " ").replace(",", " ")}::{say[:1500]}')
