"""Run on Windows after installing: a big search for old recipes in the installed app, with its window open. The search has programs of its own, and none of them may open a window or a browser.
Usage: windows_search.py "Recipe Box.exe" [folder for pictures]"""
import os, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import odd_files as Q, picture_files as F
from windows_window import answers, api, its_own, kill, pids, snap, until, windows

def look(exe, d, bad=''):
    """Opens the app, searches, and gives the answer, the most programs at one time, and every number of windows there was."""
    browsers = lambda: pids('msedge.exe') | pids('chrome.exe'); before = browsers(); env = {k: v for k, v in os.environ.items() if k != 'RECIPEBOX_NOWINDOW'}
    subprocess.Popen([exe], env={**env, **({'RECIPEBOX_TEST_APART': bad} if bad else {})}); h = its_own(before); alone = len(pids()); api('scan/start', {'roots': [d]}); most, seen, end = 0, set(), time.time() + 240
    while True:
        s = api('scan', {'since': 0}); most = max(most, len(pids())); seen.add(tuple(w for w, _ in windows()))
        if not s['running']: break
        assert time.time() < end, f'the search does not end: { {k: v for k, v in s.items() if k != "found"} }'
        time.sleep(.2)
    s['found'] = [f for n in range(0, s['total'], 200) for f in api('scan', {'since': n})['found']]      # it tells 200 at a time
    snap('4 after a search' + (' with a crash' if bad else '')); assert seen == {(h,)}, f'other windows during the search: {seen}, {windows()}'; assert not browsers() - before, 'the search opened a browser'
    until(lambda: len(pids()) == alone, 30, 'the programs of the search going away'); assert answers() and its_own(before) == h; kill(); return s, alone, most

if __name__ == '__main__':
    if pids(): kill()
    d = tempfile.mkdtemp(prefix='old recipes '); picture = F.png()
    for n in range(40): Q.put(__import__('pathlib').Path(d) / f'box{n}', {**{f'{n}-{k}.txt': '\n'.join(Q.simple(f'Cake {n}-{k}')) for k in range(5)}, **{f'photo {k}.png': picture for k in range(40)}})
    for bad in ('', 'box7=crash'):
        s, alone, most = look(sys.argv[1], d, bad); names = {f['title'] for f in s['found']}; want = {f'Cake {n}-{k}' for n in range(40) if not (bad and n == 7) for k in range(5)}
        assert want <= names, f'{len(want - names)} recipes were not found'; assert most > alone, 'the search did not run apart'
        assert not bad or [os.path.basename(x['path']) for x in s['skipped']] == ['box7'], s['skipped']; print('SEARCH WORKED', bad, len(names), 'recipes;', alone, 'program,', most, 'at most during the search')
