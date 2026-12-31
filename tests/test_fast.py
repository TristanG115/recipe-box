"""A big search uses all of the computer, gives the same answers, and does not waste time on photos."""
import json, os, sys, time
import pytest
import odd_files as Q, picture_files as F, scan as S, unpack as U

def look(d, crew=None, monkeypatch=None, **k):
    if crew is not None: monkeypatch.setattr(S, 'helpers', lambda n, secs: crew)
    j = S.Scan([str(d)], [], **k); t = time.time()
    while j.running and time.time() - t < 90: time.sleep(.01)
    assert not j.running; return j
plain = lambda j: sorted(json.dumps({k: v for k, v in f.items() if k != 'id'}, sort_keys=True) for f in j.found)
@pytest.fixture(scope='module')
def many(tmp_path_factory):
    d = tmp_path_factory.mktemp('many'); Q.put(d / 'a', {n: v[0] for n, v in Q.kinds().items()}); Q.put(d / 'b', {n: v[0] for n, v in Q.LAYOUTS.items()}); Q.put(d / 'c', Q.OTHERS); Q.put(d / 'My Recipes', {'card.png': F.png(), 'bad.docx': b'PK\x03\x04' + b'x' * 99}); return d

def test_helpers_find_the_same(many, monkeypatch):
    one = look(many, 0, monkeypatch); more = look(many, 3, monkeypatch); assert one.crew == 0 and more.crew == 3
    assert plain(one) == plain(more) and len(one.found) > 60 and (one.unreadable, one.already, one.files, one.todo) == (more.unreadable, more.already, more.files, more.todo) and more.files == more.todo
def test_what_was_rejected_and_seen_before_still_counts(many, monkeypatch):
    one = look(many, 0, monkeypatch); H = [f['hash'] for f in one.found if f['type'] == 'recipe']; j = look(many, 2, monkeypatch, known=H[:5], rejected=H[5:7]); assert not {f['hash'] for f in j.found} & set(H[:5]) and sorted(f['hash'] for f in j.found if f['status'] == 'rejected') == sorted(H[5:7]) and j.already >= 5
def test_a_file_that_crashes_a_helper_costs_only_itself(many, monkeypatch, tmp_path):
    Q.put(tmp_path, {f'{n:02}.txt': '\n'.join(Q.simple(f'Cake {n}')) for n in range(30)} | {'13 crash.txt': 'x'}); monkeypatch.setenv('RECIPEBOX_TEST_CRASH', '13 crash.txt'); j = look(tmp_path, 3, monkeypatch)
    assert len(j.found) == 30 and j.unreadable == 1 and j.files == j.todo == 31
@pytest.mark.parametrize('n', [0, 7, 150, 299])
def test_a_crash_never_goes_round_and_round(monkeypatch, tmp_path, n):
    """Wherever it is in the list, with many more files still to come."""
    Q.put(tmp_path, {f'{k:03}.txt': 'Dear Pim, 2 cups of tea.' for k in range(300)}); monkeypatch.setenv('RECIPEBOX_TEST_CRASH', f'{n:03}.txt'); runs = []; real = S.crewed; monkeypatch.setattr(S, 'crewed', lambda k: runs.append(1) or real(k))
    j = look(tmp_path, 2, monkeypatch); assert j.unreadable == 1 and j.files == 300 and len(runs) <= 4
def test_no_helpers_no_problem(many, monkeypatch, tmp_path):
    Q.put(tmp_path, {f'{n:02}.txt': '\n'.join(Q.simple(f'Cake {n}')) for n in range(30)}); monkeypatch.setattr(S, 'crewed', lambda n: (_ for _ in ()).throw(OSError('not allowed'))); j = look(tmp_path, 3, monkeypatch); assert len(j.found) == 30 and j.crew == 0
def test_helpers_stop_and_go_away(monkeypatch, tmp_path):
    Q.put(tmp_path, {f'{i}.txt': b'Mix 1 cup flour and 2 cups milk. Bake it, then add 3 tsp salt.\n' * 800 for i in range(400)}); monkeypatch.setattr(S, 'helpers', lambda n, secs: 3); j = S.Scan([str(tmp_path)], []); t = time.time()
    while not j.files and time.time() - t < 30: time.sleep(.01)
    j.stop = True; t = time.time()
    while j.running: time.sleep(.01)
    assert time.time() - t < 2; import multiprocessing as M
    while M.active_children() and time.time() - t < 10: time.sleep(.05)
    assert not M.active_children()
def test_how_many_helpers(monkeypatch):
    free = [8000]; monkeypatch.setattr(S, 'memory', lambda: free[0]); cores = [8]; monkeypatch.setattr(S.os, 'cpu_count', lambda: cores[0])
    assert S.helpers(50, 1) == 0 and S.helpers(5000, 60) == 7      # a small search is done before a helper has started
    cores[0] = 2; assert S.helpers(5000, 60) == 2
    cores[0] = 1; assert S.helpers(5000, 60) == 0
    cores[0] = 32; assert S.helpers(5000, 60) == 8; free[0] = 900; assert S.helpers(5000, 60) == 3; free[0] = 300; assert S.helpers(5000, 60) == 0

def test_the_side_files_of_a_photographer_are_not_opened(tmp_path):
    X = '<x:xmpmeta><rdf:RDF><rdf:Description crs:Tint="+8"/></rdf:RDF></x:xmpmeta>'; Q.put(tmp_path / 'Birds', {f'DSC_{n:04}.{e}': X for n in range(20) for e in 'xmp NEF nrw orf rw2 cr3 raf lrcat dop pp3 cos gpx heif aae xmp.bak'.split()}); j = look(tmp_path); assert j.todo == 0 and not j.found
def test_photos_of_dinner_do_not_push_out_the_scans(tmp_path, monkeypatch):
    monkeypatch.setattr(S, 'SHY', 5); b = F.png(); Q.put(tmp_path / 'A' / 'Food', {f'DSC_{n:04}.jpg': b for n in range(12)}); Q.put(tmp_path / 'Z', {f'scan{n:04}.jpg': b for n in range(4)}); f = look(tmp_path).found; assert sum(x['file'].startswith('scan') for x in f) == 4 and sum(x['file'].startswith('DSC') for x in f) == 5

@pytest.mark.parametrize('n', ['2015-07-04 12.34.56-2 20150704123456 Smith wedding', 'IMG_20150704_123456789012345678901234567890_HDR', 'DSC_' + '0123456789' * 20 + ' Smith', '_-' * 100 + 'x', 'dsca' * 50 + '!é'])
def test_the_name_of_a_photo_never_stops_the_app(n):
    """These took hours, and nothing else in Recipe Box could run meanwhile."""
    import who as W; code = 'import sys; sys.path.insert(0, sys.argv[1]); import scan as S; S.likely("/photos", sys.argv[2] + ".jpg"); S.W.named(sys.argv[2])'; import subprocess; subprocess.run([sys.executable, '-c', code, os.path.dirname(W.__file__), n], timeout=20, check=True)
@pytest.mark.parametrize('n,want', [('IMG_1234', ''), ('DSCN0012 copy', ''), ('scan the recipe', ''), ('20150704_123456', ''), ('IMG plum cake', 'IMG plum cake'), ('plum_cake', 'Plum Cake')])
def test_which_names_a_camera_made_up(n, want): import who as W; assert W.named(n) == want
def test_a_file_that_gets_stuck_costs_only_itself(monkeypatch, tmp_path):
    Q.put(tmp_path, {f'{n:02}.txt': '\n'.join(Q.simple(f'Cake {n}')) for n in range(30)} | {'13 stuck.txt': 'x'}); monkeypatch.setenv('RECIPEBOX_TEST_STUCK', '13 stuck.txt'); monkeypatch.setattr(S, 'STUCK', 4); j = look(tmp_path, 3, monkeypatch)
    assert len(j.found) == 30 and j.unreadable == 1 and j.files == j.todo == 31
def test_stopping_while_a_file_is_stuck(monkeypatch, tmp_path):
    import multiprocessing as M; Q.put(tmp_path, {f'{n}.txt': 'Dear Pim' for n in range(9)} | {'stuck.txt': 'x'}); monkeypatch.setenv('RECIPEBOX_TEST_STUCK', 'stuck.txt'); monkeypatch.setattr(S, 'helpers', lambda n, secs: 2); j = S.Scan([str(tmp_path)], []); t = time.time()
    while not j.crew and time.time() - t < 30: time.sleep(.05)
    time.sleep(1); j.stop = True; t = time.time()
    while (j.running or M.active_children()) and time.time() - t < 10: time.sleep(.05)
    assert not j.running and not M.active_children()
