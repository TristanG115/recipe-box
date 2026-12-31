"""The original stays with an old recipe, and looking again recognizes what was accepted before. All recipes are made up."""
import io, json, os, shutil, time, zipfile, pytest
import app, again as K, old_program as O

STEW = 'Lamb Stew\n\nIngredients\n2 lbs lamb\n1 cup peas\n3 cups stock\n1 cup carrots\n1 tsp salt\n\nDirections\nBrown the lamb. Add the stock and simmer. Stir in the peas and serve.'
PIE = STEW.replace('Lamb Stew', 'Pea Pie').replace('2 lbs lamb', '3 cups peas').replace('Brown the lamb', 'Mash the peas')
JPG = b'\xff\xd8\xff\xe0' + os.urandom(90_000)

@pytest.fixture
def box(tmp_path, monkeypatch):
    """A Recipe Box of its own, in an empty folder."""
    was = app.job; monkeypatch.setattr(app, 'families', []); names = ('APP', 'REC', 'OLD', 'DEL', 'BAK', 'SAVED', 'NOTES', 'HIST', 'PICS', 'ORIG', 'MINE', 'FOUND', 'REJ')
    for n in names:
        p = str(tmp_path / 'box' / n); monkeypatch.setattr(app, n, p)
        if n not in ('FOUND', 'REJ'): os.makedirs(p)
    app.job = None; old = tmp_path / 'old'; old.mkdir(); yield old
    if app.job: app.job.stop = True
    app.job = was
put = lambda d, n, b: O.put(d, n, b.encode() if isinstance(b, str) else b)
def look(d):
    app.api('scan/start', {'roots': [str(d)]}); t = time.time()
    while app.job.running and time.time() - t < 60: time.sleep(.02)
    assert not app.job.running; return app.job.found
def forget(box):
    """As if everything had been accepted with a Recipe Box that did not keep originals yet."""
    shutil.rmtree(app.ORIG); os.mkdir(app.ORIG)
    for r in app.recipes(): r.pop('orig', None); app.jsave(os.path.join(app.REC, r['id'] + '.json'), r)
accept = lambda f, **k: app.api('decide', {'id': f['id'], 'status': 'accepted', **k})['recipeId']
rec = lambda i: app.jload(os.path.join(app.REC, i + '.json'))
fresh = lambda: [x['title'] for x in app.api('originals', {})['fresh']]

def test_the_file_itself_stays_with_the_recipe(box):
    put(box, 'stew.txt', STEW); f, = look(box); i = accept(f); shutil.rmtree(box); x, p = app.original(i)
    assert open(p).read() == STEW and x['name'] == 'stew.txt' and rec(i)['orig']['text'] == STEW and rec(i)['orig']['name'] == 'stew.txt' and not fresh()
    app.save({**rec(i), 'title': 'Better stew', 'orig': {}}, True); assert rec(i)['orig']['text'] == STEW                 # nothing done to the recipe takes it away
    kind, page = app.original_page(i); assert 'text/html' in kind and b'Brown the lamb' in page
def test_it_goes_along_in_a_saved_copy(box):
    put(box, 'stew.txt', STEW); i = accept(look(box)[0]); z = str(box.parent / 'copy.zip'); app.everything(z); raw = open(z, 'rb').read()
    assert any(n.startswith('originals/') for n in zipfile.ZipFile(io.BytesIO(raw)).namelist()); os.remove(os.path.join(app.REC, i + '.json')); forget(box)
    app.bring_in(raw, 'a.zip'); r, = app.recipes(); assert open(app.original(r['id'])[1]).read() == STEW

def test_looking_again_only_brings_the_original(box):
    """Someone accepted these before originals were kept, changed one, and now looks again, with the files in another place."""
    put(box, 'stew.txt', STEW); put(box, 'pie.txt', PIE); ids = {f['title']: accept(f) for f in look(box)}; forget(box); i = ids['Lamb Stew']
    app.save({**rec(i), 'title': 'Sunday stew', 'notes': 'Less salt', 'session': 'a'}, True); was = rec(i); moved = box.parent / 'moved'; os.rename(box, moved)
    assert look(moved) == [] and app.job.already == 2 and fresh() == ['Pea Pie', 'Sunday stew'] and len(app.recipes()) == 2
    now = rec(i); assert now.pop('orig')['text'] == STEW and now == was                                                 # not even its date
    app.api('originals/seen', {}); assert not fresh() and set(app.api('originals', {})['ids']) == set(ids.values()); look(moved); assert not fresh()
def test_files_that_are_still_there_need_no_search(box):
    put(box, 'stew.txt', STEW); i = accept(look(box)[0]); forget(box); app.job = None; app.tuck_older()
    assert fresh() == ['Lamb Stew'] and open(app.original(i)[1]).read() == STEW and rec(i)['orig']['text'] == STEW
def test_a_recipe_that_is_read_a_little_differently_now(box):
    """A newer version may read the same file better. It is still the same recipe."""
    put(box, 'stew.txt', STEW); f, = look(box); i = accept(f); forget(box); r = rec(i); r['ingredients'].pop(); r['found'] = 'x' * 32; app.jsave(os.path.join(app.REC, i + '.json'), r)
    assert look(box) == [] and fresh() == ['Lamb Stew'] and len(rec(i)['ingredients']) == 4
def test_when_it_is_not_certain_the_person_says_so(box):
    put(box, 'stew.txt', STEW); i = accept(look(box)[0]); forget(box); os.remove(box / 'stew.txt'); was = rec(i)
    put(box, 'other.txt', STEW.replace('3 cups stock', '4 cups stock')); f, = look(box); assert f['maybe'] == i and not app.originals()          # nothing is attached by itself
    assert app.api('scan/same', {'id': 0})['title'] == 'Lamb Stew' and f['status'] == 'same' and '4 cups stock' in rec(i)['orig']['text'] and not fresh() and {**rec(i), 'orig': 0} == {**was, 'orig': 0}
    app.api('scan/same', {'id': 0, 'undo': True}); assert f['status'] == 'new' and rec(i) == was and not app.originals()
    app.api('scan/same', {'id': 0}); assert look(box) == [] and len(app.recipes()) == 1                                   # and it is known from now on
    os.remove(box / 'other.txt'); put(box, 'pie.txt', PIE); f, = look(box); assert 'maybe' not in f                       # another recipe is just new
def test_a_picture_that_was_accepted_before(box):
    put(box / 'recipes', 'stew card.jpg', JPG); f, = look(box); assert f['type'] == 'picture'; app.api('scan/read', {'id': 0, 'text': STEW, 'title': 'Lamb Stew'}); pic = 'a' * 32
    i = accept(app.job.found[0], photos=[pic]); assert rec(i)['pics'] == [{'id': pic, 'print': False}] and rec(i)['orig']['pics'] == [pic]
    forget(box); r = rec(i); r['pics'] = []; app.jsave(os.path.join(app.REC, i + '.json'), r); assert look(box) == [] and app.api('originals', {})['need'] == [{'id': i, 'pics': 1}]
    app.api('original/pics', {'id': i, 'pics': [pic, 'no']}); assert rec(i)['orig']['pics'] == [pic] and rec(i)['pics'] == [] and not app.api('originals', {})['need'] and open(app.original(i)[1], 'rb').read() == JPG
def test_a_deleted_recipe_is_new_again(box):
    put(box, 'stew.txt', STEW); f, = look(box); i = accept(f); app.api('delete', {'id': i}); assert len(look(box)) == 1
def test_a_cookbook_of_many(box):
    O.dos(box / 'RP'); ids = [accept(f) for f in look(box)]; forget(box); assert look(box) == [] and len(fresh()) == 3 and all('orig' in rec(i) for i in ids)

R = lambda t, *L, steps=('Mix it.',): {'title': t, 'ingredients': [{'amount': a, 'unit': u, 'item': i} for a, u, i in L], 'steps': list(steps)}
A = [('2', 'cup', 'flour'), ('1', 'cup', 'sugar'), ('3', '', 'eggs'), ('½', 'cup', 'Crème fraîche'), ('1', 'tsp', 'salt')]
def test_what_counts_as_the_same():
    N = K.Known([('one', [R('Plum Cake', *A)], '/a/cake.txt', True), ('fam', [R('Rye Bread', *A[:4], ('9', 'cup', 'rye'))], '', False)]); find = lambda *a, **k: N.find(R(*a, **k))
    assert find('PLUM  CAKE!', *reversed(A)) == (['one'], None)
    assert find('Plum Cake', *A, steps=('Bake it for an hour, then cool.',)) == ([], 'one')
    assert N.find(R('Plum Cake', *A[:4], steps=('Other.',)), '/a/cake.txt') == (['one'], None)
    assert find('Cake', *A) == ([], 'one') and find('Cake', *A[:3]) == ([], None) and find('Plum Cake', *A[:2]) == ([], None) and find('Plum Cake') == ([], None)
    assert find('Rye Bread', *A[:4], ('9', 'cup', 'rye')) == ([], 'fam')                                                   # what only the family has is never decided without asking
