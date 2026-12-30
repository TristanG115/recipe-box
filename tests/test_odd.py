"""The odd files that people really have: strange layouts, forgotten programs, wrong names, files in files. And the ones that must be left alone."""
import io, os, sys, time, zipfile
import pytest
import layouts as Y, odd_files as Q, pages as G, picture_files as F, readers as R, rparser as P, scan as S, unpack as U

def look(*roots, own=()):
    j = S.Scan([str(r) for r in roots], own); t = time.time()
    while j.running and time.time() - t < 60: time.sleep(.01)
    assert not j.running; return j
def items(r): return [(i['amount'], i['unit'], i['item']) for i in r['ingredients']]
@pytest.fixture(scope='module')
def seen(tmp_path_factory):
    """All of them at once, the way they are found on a real computer."""
    d = tmp_path_factory.mktemp('odd'); Q.put(d / 'a', {n: v[0] for n, v in Q.LAYOUTS.items()}); Q.put(d / 'b', {n: v[0] for n, v in Q.kinds().items()}); Q.put(d / 'c', Q.OTHERS); Q.put(d / 'd', {f'x{n}.txt': v[0] for n, v in enumerate(Q.MORE)}); Q.put(d / 'e', {f'{n}.txt': t for n, t in enumerate(Q.NOT_FOOD)})
    j = look(d); j.at = lambda k: [f for f in j.found if os.path.basename(os.path.dirname(f['path'])) == k]; return j

@pytest.mark.parametrize('name', Q.LAYOUTS)
def test_strange_layouts(seen, name):
    _, title, many, one = Q.LAYOUTS[name]; f, = [f for f in seen.at('a') if f['file'] == name]; r = f['recipe']
    assert r['title'].lower() == title.lower() and len(r['ingredients']) >= many and one in items(r) and r['steps'] and f['sure'], (r['title'], items(r), r['steps'])
@pytest.mark.parametrize('n', range(len(Q.MORE)))
def test_more_strange_layouts(seen, n):
    _, title, many = Q.MORE[n]; f, = [f for f in seen.at('d') if f['file'] == f'x{n}.txt']; r = f['recipe']; assert r['title'].lower() == title.lower() and len(r['ingredients']) >= many and r['steps'], (r['title'], items(r), r['steps'])
@pytest.mark.parametrize('name', Q.kinds())
def test_forgotten_kinds_of_files(seen, name):
    title = Q.kinds()[name][1]; F = [f for f in seen.at('b') if f['title'].lower() == title.lower()]; assert len(F) == 1; r = F[0]['recipe']
    assert Q.IS in items(r) and len(r['ingredients']) >= 4 and 0 < len(r['steps']) < 4, (items(r), r['steps'])
    p = seen.page(F[0]); assert 'nutmeg' in p and '<script' not in p      # and the original can be shown beside it
    o = seen.original(F[0]); assert 'nutmeg' in o['text']
def test_what_is_no_recipe_is_left_alone(seen):
    assert [(f['file'], f['title']) for k in 'ce' for f in seen.at(k)] == []

def test_everything_that_a_recipe_app_knows(tmp_path):
    Q.put(tmp_path, {'a.json': Q.json.dumps(Q.schema('Json Cake')), 'b.csv': Q.kinds()['rows.csv'][0]}); r = {f['title']: f['recipe'] for f in look(tmp_path).found}
    c = r['Json Cake']; assert (c['author'], c['servings'], c['time']) == ('Orla Finch', '8', '1 hour 10 minutes') and set(r) == {'Json Cake', 'Row Cake', 'Column Cake'} and len(r['Column Cake']['ingredients']) == 4
def test_a_saved_page_that_was_accepted_before_does_not_come_back(tmp_path):
    b = ('<html><head><script type="application/ld+json">' + Q.json.dumps(Q.schema('Pin Cake')) + '</script></head><body><h1>Pin Cake</h1>' + ''.join(f'<p>{l}</p>' for l in Q.simple('')[2:]) + '</body></html>').encode(); Q.put(tmp_path, {'p.html': b})
    was = P.parse_any(R.read('p.html', b), 'p', False, True)[0]['was']; assert look(tmp_path).found[0]['hash'] == S.hashlib.md5(S.json.dumps(was).encode()).hexdigest()

def test_a_scan_from_an_old_scanner(tmp_path):
    b = Q.tiff(); assert R.pictures('a.tif', b) == 1; k, d = R.picture('a.tif', b, 0); assert k == 'image/png' and d[:4] == b'\x89PNG' and len(d) > 10_000
    Q.put(tmp_path / 'Recipes', {'fax.tif': b}); f, = look(tmp_path).found; assert (f['type'], f['pics'], f['quiet']) == ('picture', 1, False)
@pytest.mark.parametrize('how', [2, 4, 5, 8, 32773])
def test_scans_packed_in_other_ways(how):
    b = Q.packed_tiff(how); k, d = R.picture('a.tif', b, 0); w, h, px = Q.pixels(d); n = px[0].__len__() // w; at = lambda x, y: px[int(y * h / 32)][int(x * w / 32) * n]
    assert at(4, 4) < 90 and at(28, 4) > 160 and at(4, 28) > 160 and at(28, 28) < 90, how      # two dark and two light corners, where they were
def test_pictures_that_are_likely_are_read_but_only_shown_when_they_hold_a_recipe(tmp_path):
    p = lambda n: F.png(shade=60 + 10 * n); Q.put(tmp_path / 'Pictures', {'scan0004.png': p(1), 'meatloaf.jpg': p(2), 'Screenshot (3).png': p(3), 'IMG_2201.jpg': p(4), 'Pim at the lake.jpg': p(5)}); Q.put(tmp_path / 'Desserts', {'IMG_0007.jpg': p(6)}); Q.put(tmp_path / 'My Recipes', {'IMG_0008.jpg': p(7)})
    assert sorted((f['file'], f['quiet']) for f in look(tmp_path).found) == [('IMG_0007.jpg', True), ('IMG_0008.jpg', False), ('Screenshot (3).png', True), ('meatloaf.jpg', True), ('scan0004.png', True)]
def test_a_scan_in_a_mail(tmp_path):
    Q.put(tmp_path, {'a.eml': Q.mail('Grandmas recipe', attach=('recipe card.png', F.png()))}); f, = look(tmp_path).found; assert f['type'] == 'picture' and f['inner'] == 'recipe card.png' and S.Scan.saved([]).picture(f, 0)[1][:4] == b'\x89PNG'

@pytest.mark.parametrize('place', ['Users/Joe/AppData/Local/Microsoft/Windows Live Mail/Inbox', 'Users/Joe/AppData/Roaming/Thunderbird/Profiles/x/Mail'])
def test_saved_mail(tmp_path, place):
    Q.put(tmp_path / place, {'1.eml': Q.mail('Mail Cake', '\n'.join(Q.simple('Mail Cake')))}); Q.put(tmp_path / 'Users/Joe/AppData/Local/Temp', {'2.eml': Q.mail('Temp Cake', '\n'.join(Q.simple('Temp Cake')))}); assert [f['title'] for f in look(tmp_path).found] == ['Mail Cake']
def test_program_files_are_not_opened(tmp_path):
    s = '\n'.join(Q.simple('Hidden Pie')); Q.put(tmp_path / 'proj' / 'src', {'a.foo': s, 'b.js': s, 'LICENSE': s}); Q.put(tmp_path / 'data', {f'{n}.qqq': s.replace('Hidden', f'N{n}') for n in range(90)}); assert len(look(tmp_path).found) <= 60
def test_a_spare_copy_keeps_its_kind(tmp_path):
    Q.put(tmp_path, {'cake.docx.bak': Q.word(Q.simple('Spare Cake')), 'cake2.docx.old': Q.word(Q.simple('Worn Cake'))}); assert sorted(f['title'] for f in look(tmp_path).found) == ['Spare Cake', 'Worn Cake']
def test_what_cannot_be_opened_is_named(tmp_path):
    Q.put(tmp_path / 'recipes', {'all.rar': b'Rar!\x1a\x07\x00' + b'x' * 99, 'card.heic': b'\0\0\0\x18ftypheic' + b'x' * 99}); Q.put(tmp_path / 'work', {'x.rar': b'Rar!'}); assert sorted((f['type'], f['title']) for f in look(tmp_path).found) == [('other', 'Packed recipes'), ('other', 'Picture from an iPhone')]
def test_broken_and_nasty_files_do_no_harm(tmp_path):
    bomb = io.BytesIO()
    with zipfile.ZipFile(bomb, 'w') as z: z.writestr('a.zip', bomb.getvalue())
    deep = Q.simple('Far Down'); b = '\n'.join(deep).encode()
    for n in range(7): b = Q.zipped({f'{n}.zip' if n else 'x.txt': b})
    ole = Q.ole({'Workbook': b'\x09\x08\x04\0\0\6\5\0\xfc\0\x0c\0' + b'\xff' * 12}); K = Q.kinds(); Q.put(tmp_path, {'a.xml': '<!DOCTYPE x [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;">]><r><recipe><title>&b;</title><ingredient>1 cup &b;</ingredient></recipe></r>', 'b.json': '[' * 5000 + 'ngredient', 'c.xls': ole, 'd.zip': b, 'e.tif': b'II*\0\x08\0\0\0\xff\xff' + b'\xff' * 60, 'f.gz': b'\x1f\x8b' + b'x' * 60, 'g.msg': b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' + b'\xff' * 900, **{f'cut {n}': K[n][0][:len(K[n][0]) // 2] for n in K}, 'good.txt': '\n'.join(Q.simple('Good Cake'))})
    j = look(tmp_path); assert 'Good Cake' in [f['title'] for f in j.found] and 'Far Down' not in [f['title'] for f in j.found]
def test_usual_layouts_are_not_touched():
    t = 'Lamb Stew\n\nIngredients\n2 lbs lamb\n1 cup peas, fresh\n3 cups stock\nsalt\n\nDirections\nBrown the lamb. Add the stock, 2 cups first and 1 cup later, and simmer.\nStir in the peas and serve.'.split('\n'); assert Y.even(t) == t
def test_numbers_in_the_directions_stay_as_they_were_written():
    t = 'Orange Greens\n\n1 cup orange juice\n2 tbsp oil\n6 cups greens\nShake the juice and the oil in a jar. Cover it and chill for\none hour. Just before serving,\ncombine it all. Turn it\ntwo times.'; r, = P.parse_any(t); assert 'chill for one hour.' in ' '.join(r['steps']) and 'two times' in ' '.join(r['steps']) and len(r['ingredients']) == 3
