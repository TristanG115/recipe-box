"""The search runs apart from Recipe Box. A crash or a check that never ends there costs one folder, and everyone hears about it."""
import os, threading, time
import pytest
import odd_files as Q, picture_files as F, scan as S, apart as A

def tree(d):
    for n in range(4): Q.put(d / f'box{n}', {f'{n}{k}.txt': '\n'.join(Q.simple(f'Cake {n}{k}')) for k in range(5)})
    return d
def look(d, slowest=60, **k):
    notes = []; j = A.Apart([str(d)], [], note=notes.append, **k); t = time.time(); gap = 0; was = time.perf_counter()
    while j.running and time.time() - t < slowest: j.state(); time.sleep(.01); now = time.perf_counter(); gap = max(gap, now - was); was = now
    assert not j.running; j.notes = notes; j.gap = gap; return j
def names(j): return sorted(f['title'] for f in j.found)

def test_it_finds_the_same(tmp_path):
    Q.put(tmp_path / 'a', {n: v[0] for n, v in Q.kinds().items()}); Q.put(tmp_path / 'My Recipes', {'card.png': F.png(), 'bad.docx': b'PK\x03\x04' + b'x' * 99}); one = S.Scan([str(tmp_path)], [])
    while one.running: time.sleep(.01)
    ends = []; j = look(tmp_path, keep=lambda f: ends.append(len(f)), done=lambda x: ends.append('done')); assert names(j) == names(one) and len(j.found) > 20 and (j.unreadable, j.already, j.files, j.todo, j.listed) == (one.unreadable, one.already, one.files, one.todo, one.listed) and ends == [len(j.found), 'done']
    s = j.state(); assert s['part'] == 1 and not s['skipped'] and not s['slow'] and not s['shaky'] and not j.notes and [f['id'] for f in j.found] == list(range(len(j.found)))
@pytest.mark.parametrize('how', ['crash', 'stuck'])
def test_a_bad_folder_costs_only_itself(tmp_path, monkeypatch, how):
    tree(tmp_path); Q.put(tmp_path / 'box2' / 'inside', {'x.txt': '\n'.join(Q.simple('Cake Inside'))}); monkeypatch.setenv('RECIPEBOX_TEST_APART', 'box2=' + how); monkeypatch.setattr(A, 'SILENT', 5); j = look(tmp_path)
    assert names(j) == sorted([f'Cake {n}{k}' for n in (0, 1, 3) for k in range(5)] + ['Cake Inside']) and j.already == 0 and j.gap < 2      # Recipe Box never stood still
    s = j.state(); assert s['skipped'] == [{'path': str(tmp_path / 'box2'), 'file': False}] and s['slow'] and not s['shaky'] and len(j.notes) == 2 and not any('box2' in n for n in j.notes)
def test_a_bad_file_in_a_small_search(tmp_path):
    """Too few files for helpers, so it takes the whole search with it."""
    tree(tmp_path); (tmp_path / 'box1' / 'bad.txt').write_text('x'); os.environ['RECIPEBOX_TEST_CRASH_ONE'] = 'bad.txt'
    try: j = look(tmp_path)
    finally: del os.environ['RECIPEBOX_TEST_CRASH_ONE']
    assert len(names(j)) == 20 and j.already == 0 and j.state()['skipped'] == [{'path': str(tmp_path / 'box1' / 'bad.txt'), 'file': True}]
def test_stopping_a_search_that_is_stuck(tmp_path, monkeypatch):
    tree(tmp_path); monkeypatch.setenv('RECIPEBOX_TEST_APART', 'box2=stuck'); j = A.Apart([str(tmp_path)], []); time.sleep(3); j.stop = True; t = time.time()
    while j.running and time.time() - t < 20: time.sleep(.01)
    assert not j.running and time.time() - t < 6; import multiprocessing as M; assert not M.active_children()
def test_a_computer_that_does_not_allow_it(tmp_path, monkeypatch):
    tree(tmp_path); monkeypatch.setattr(A.Apart, 'once', lambda s: 'no'); assert len(look(tmp_path).found) == 20
def test_it_gives_up_in_the_end(tmp_path, monkeypatch):
    tree(tmp_path); monkeypatch.setattr(A.Apart, 'once', lambda s: 'crashed'); j = look(tmp_path); assert j.state()['shaky'] and len(j.notes) == 2
