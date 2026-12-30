"""Looking for old recipes: every place and every kind of file has to be found, and it has to say how far it is."""
import io, os, subprocess, sys, time, zipfile
import pytest
import old_program as O, scan as S, rparser as P, readers as R

def look(*roots, own=()):
    j = S.Scan([str(r) for r in roots], own); t = time.time()
    while j.running and time.time() - t < 60: time.sleep(.02)
    assert not j.running; return j
def names(j): return sorted(f['title'] for f in j.found if f['type'] == 'recipe')
THREE = ["Aunt Nell's Plum Cake", 'Barley Soup', 'Potato Rolls']
def soup(j): return next(f['recipe'] for f in j.found if f['title'] == 'Barley Soup')
def right(r, top=True):
    assert [(i['amount'], i['unit'], i['item']) for i in r['ingredients']][:2] == [('1 1/2', 'cup', 'Pearl barley'), ('2', 'each', 'Carrots, sliced')]
    assert r['servings'] == '6' and ' '.join(r['steps']) == 'Rinse the barley. Cook it in 2 quarts of water for 40 minutes, then add the carrots. Stir in the salt and sprinkle with parsley.', r['steps']
    if top: assert [(i['amount'], i['unit'], i['item']) for i in r['ingredients']][2:] == [('', '', 'Salt to taste'), ('', '', 'For The Top:'), ('3', 'tablespoon', 'Parsley, chopped')]

def test_the_dos_version(tmp_path):
    O.dos(tmp_path / 'RP'); j = look(tmp_path); assert names(j) == THREE and len(j.found) == 3; right(soup(j)); assert soup(j)['category'] == 'Soup'
def test_a_deleted_recipe_stays_deleted(tmp_path):
    O.dos(tmp_path, gone=[1]); assert names(look(tmp_path)) == ['Barley Soup', 'Potato Rolls']
@pytest.mark.parametrize('end', ['RP', 'rpw', 'RPW'])
def test_the_windows_versions(tmp_path, end):
    O.windows(tmp_path / 'RPW32', end=end); j = look(tmp_path); assert names(j) == THREE and len(j.found) == 3; r = soup(j); right(r); assert 'Winter' in r['notes'] and 'Recipe Date' not in str(r['steps'])
def test_its_backup_and_its_web_pages(tmp_path):
    O.put(tmp_path / 'Recipe Backup', 'Recipe_Backup.html', O.page()); j = look(tmp_path); assert names(j) == THREE; right(soup(j))
    O.put(tmp_path / 'b', 'soup.html', O.page([O.SOUP])); right(soup(look(tmp_path / 'b')))
def test_its_exports(tmp_path):
    O.put(tmp_path, 'MINE.EXP', O.export()); j = look(tmp_path); assert names(j) == THREE; right(soup(j), top=False)
def test_a_damaged_cookbook_is_not_kept_quiet(tmp_path):
    O.windows(tmp_path / 'old'); os.remove(tmp_path / 'old' / 'pointers.rpw'); j = look(tmp_path); assert [(f['type'], f['title']) for f in j.found] == [('other', 'Cookbook from The Recipe Processor')]

@pytest.mark.parametrize('place', ['Program Files (x86)/RPW32', 'Users/Joe/AppData/Local/VirtualStore/Program Files/RPW32', 'Windows.old/Users/Joe/Documents', '$Recycle.Bin/S-1-5-21/$RAB12CD', 'old computer/windows/recipes', 'ProgramData/RPW'])
def test_places_where_old_programs_kept_things(tmp_path, place):
    O.windows(tmp_path / place); O.put(tmp_path / place / 'Recipe Backup', 'Recipe_Backup.html', O.page([O.ROLLS])); assert names(look(tmp_path)) == THREE
    O.put(tmp_path / 'x' / place / 'Recipe Backup', 'Recipe_Backup.html', O.page()); assert names(look(tmp_path / 'x')) == THREE
def test_windows_itself_is_left_alone(tmp_path):
    O.put(tmp_path / 'Windows' / 'System32', 'a.dll', b''); O.put(tmp_path / 'Windows' / 'Help', 'soup.html', O.page()); assert not look(tmp_path).found
def test_inside_a_zip_file(tmp_path):
    O.dos(tmp_path / 'a' / 'RP'); z = tmp_path / 'backup.zip'
    with zipfile.ZipFile(z, 'w') as f:
        for n in os.listdir(tmp_path / 'a' / 'RP'): f.write(tmp_path / 'a' / 'RP' / n, 'C/RP/' + n)
        f.writestr('letters/stew.txt', 'Lamb Stew\n\nIngredients\n2 lbs lamb\n1 cup peas\n3 cups stock\n\nDirections\nBrown the lamb. Add the stock and simmer. Stir in the peas and serve.')
    j = look(z.parent, own=[tmp_path / 'a']); assert names(j) == sorted(THREE + ['Lamb Stew']); assert all(f['path'] == str(z) for f in j.found)
def test_a_table_on_a_web_page_keeps_its_columns_apart():
    assert '2 cups flour' in ' '.join(R.htm(b'<table><tr><td>2</td><td>cups</td><td>flour</td></tr></table>').split())

def test_files_that_are_nothing_are_passed_over_quickly(tmp_path):
    for i in range(3000): O.put(tmp_path / str(i % 30), f'{i}.html', b'<html><body>' + b'<p>Add the class to the list and remove the old one. <a href="x">Next</a></p>' * 300 + b'</body></html>')
    O.put(tmp_path / 'z', 'notes.html', b'<html><body><h1>Pea Soup</h1><ul><li><b>2</b> <i>cups</i> peas</li><li>\xc2\xbd cup cream</li><li>1 tsp salt</li></ul><p>Boil the peas. Stir in the cream and salt.</p></body></html>')
    t = time.time(); j = look(tmp_path); assert names(j) == ['Pea Soup'] and time.time() - t < 20 and j.files == 3001
def test_it_says_how_far_it_is(tmp_path, monkeypatch):
    one = S.Scan.one; monkeypatch.setattr(S.Scan, 'one', lambda s, *a: (time.sleep(.02), one(s, *a)))          # on a fast computer there is nothing to see
    for i in range(400): O.put(tmp_path / str(i % 20), f'{i}.txt', b'Mix 1 cup flour and 2 cups milk. Bake it, then add 3 tsp salt.\n' * 200)
    j = S.Scan([str(tmp_path)], []); L = []
    while j.running: L.append(j.state(1e9)); time.sleep(.005)
    L.append(j.state(1e9)); p = [s['part'] for s in L]; assert p == sorted(p) and p[-1] == 1 and all(0 <= x <= 1 for x in p) and len({round(x, 2) for x in p}) > 5
    read = [s for s in L if s['step'] == 'read']; assert all(s['files'] + s['left'] == 400 for s in read) and read[-1]['left'] == 0 and any(s['secs'] > 0 for s in read) and L[-1]['seen'] == 400
def test_stopping_is_quick(tmp_path):
    for i in range(300): O.put(tmp_path, f'{i}.txt', b'Mix 1 cup flour and 2 cups milk. Bake it, then add 3 tsp salt.\n' * 800)
    j = S.Scan([str(tmp_path)], []); time.sleep(.3); j.stop = True; t = time.time()
    while j.running: time.sleep(.01)
    assert time.time() - t < 2
@pytest.mark.skipif(sys.platform != 'win32', reason='Windows keeps the folders of another person closed')
def test_a_closed_folder_of_an_old_drive_is_named(tmp_path):
    d = tmp_path / 'Users' / 'Joe'; O.dos(d / 'RP'); who = os.environ['USERNAME']; subprocess.run(['icacls', str(d), '/deny', f'{who}:(RD)'], check=True, capture_output=True)
    try: assert look(tmp_path).state()['closed'] == [str(d)]
    finally: subprocess.run(['icacls', str(d), '/remove:d', who], check=True, capture_output=True)
def test_a_cookbook_without_its_list_of_names(tmp_path):
    O.dos(tmp_path / 'a'); os.remove(tmp_path / 'a' / 'NAMES.RP'); O.windows(tmp_path / 'b', [O.CAKE]); os.remove(tmp_path / 'b' / 'index.rpw'); j = look(tmp_path); assert names(j) == ['Untitled recipe'] * 3 and all(len(f['recipe']['ingredients']) > 2 and f['recipe']['steps'] for f in j.found)
def test_small_things_in_old_cookbooks(tmp_path):
    O.dos(tmp_path, [('LEMON ICE', 'CAJUN', '', 4, [('1', 'as req', 'Sugar'), ('\xa0\xa0\xa0', 'each', 'Lemon peel')], ['Stir and freeze.', '-' * 70, 'Serve cold.'])]); r = look(tmp_path).found[0]['recipe']
    assert [(i['amount'], i['unit'], i['item']) for i in r['ingredients']] == [('', '', 'Sugar, as needed'), ('', '', 'Lemon peel')] and r['steps'] == ['Stir and freeze.', 'Serve cold.'] and r['notes'] == 'In the old program this was filed under Cajun.', r
def test_a_copy_of_an_old_cookbook_has_all_of_its_files(tmp_path):
    import app; app.start(); d = tmp_path / 'RP'; O.dos(d); (d / 'photo.jpg').write_bytes(b'x'); (d / 'INDEX.RP').write_bytes(b'\1' * 230); (d / 'more').mkdir(); (d / 'more' / 'big.bin').write_bytes(b'x')
    app.job = look(d); f = next(f for f in app.job.found if f['title'] == S.COOKBOOK)
    to = app.api('keep', {'id': f['id']})['to']; assert os.path.isdir(to) and sorted(os.listdir(to)) == ['INDEX.RP', 'INGRED.RP', 'INITIAL.RPD', 'INSTR.RP', 'NAMES.RP', 'POINTERS.RP']
def test_a_copy_never_takes_a_whole_disk(tmp_path, monkeypatch):
    import app; app.start(); O.windows(tmp_path); os.remove(tmp_path / 'ingred.rpw'); (tmp_path / 'more').mkdir(); (tmp_path / 'other.txt').write_text('x'); app.job = look(tmp_path); assert app.job.found[0]['title'] == 'The Recipe Processor folder'
    monkeypatch.setattr(S, 'disk', lambda p: True, raising=False); to = app.api('keep', {'id': 0})['to']; assert sorted(os.listdir(to)) == ['cat.rpw', 'direct.rpw', 'index.rpw', 'pointers.rpw']
@pytest.mark.skipif(sys.platform != 'win32', reason='only Windows has this limit')
def test_paths_that_are_too_long_for_windows(tmp_path):
    p = str(tmp_path) + '\\' + 'x' * 250; assert S.far(p) == '\\\\?\\' + p and S.far('C:\\a') == 'C:\\a' and S.far('\\\\?\\' + p) == '\\\\?\\' + p
    d = tmp_path; 
    for _ in range(8): d = d / ('a long name of a folder ' * 2).strip()
    O.dos('\\\\?\\' + str(d)); assert len(str(d)) > 400 and len(names(look(tmp_path))) == 3
    import app; app.start(); app.job = look(tmp_path); assert os.listdir(app.api('keep', {'id': 0})['to'])
def test_handbooks_of_programs_come_last(tmp_path, monkeypatch):
    for d, n in (('handbook', 60), ('saved', 3)): [(lambda p: (p.parent.mkdir(exist_ok=True), p.write_text('<p>x</p>')))(tmp_path / d / f'{i}.html') for i in range(n)]
    with zipfile.ZipFile(tmp_path / 'z.zip', 'w') as z: z.writestr('a.txt', 'x')
    (tmp_path / 'z.pdf').write_bytes(b'x'); (tmp_path / 'z.txt').write_text('x'); (tmp_path / 'recipes.html').write_text('x'); order = []
    monkeypatch.setattr(S.Scan, 'one', lambda s, p, *a: order.append(os.path.relpath(p, tmp_path))); monkeypatch.setattr(S.os, 'cpu_count', lambda: 1); j = look(tmp_path); at = {n: i for i, n in enumerate(order)}
    assert all('handbook' in x for x in order[-40:]) and max(at[n] for n in ('z.zip', 'z.pdf', 'z.txt', 'saved\\2.html' if os.sep == '\\' else 'saved/2.html')) < 30 and len(order) == 67
