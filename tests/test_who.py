"""Who a recipe came from, the way people write it on their own recipes. All names are made up."""
import json, os, time, zipfile
import pytest
import old_program as O, rparser as P, scan as S
from test_find import look
from test_recipes import MXP

BODY = '\n2 cups flour\n1 cup sugar\n3 eggs\n\nMix it all well.\nBake at 350 for 40 minutes.\n'
def one(t, name=''): r, = P.parse_any(t, name); return r
STEPS = ['Mix it all well. Bake at 350 for 40 minutes.']

@pytest.mark.parametrize('line,who', [
    ('Came from: Marian Holt', 'Marian Holt'), ('(came from) Marian Holt', 'Marian Holt'), ('Came from Marian Holt', 'Marian Holt'), ('(came from Marian Holt)', 'Marian Holt'), ('CAME FROM - MARIAN HOLT', 'Marian Holt'),
    ('From: Walter Holt', 'Walter Holt'), ('From Walter Holt', 'Walter Holt'), ('from the kitchen of Marian Holt', 'Marian Holt'), ('Recipe by Marian & Walter Holt', 'Marian & Walter Holt'), ('By: Marian', 'Marian'),
    ('Source: Zelma Quist', 'Zelma Quist'), ('came from: zelma quist', 'Zelma Quist'), ('Given to me by Aunt Bea', 'Aunt Bea'), ('Marian Holt', 'Marian Holt'), ('MARIAN HOLT', 'Marian Holt'), ('- Marian', 'Marian'), ('(Marian Holt)', 'Marian Holt'), ('Grandma Holt', 'Grandma Holt'), ('Mrs. T. Quist', 'Mrs. T. Quist')])
def test_a_name_is_caught_wherever_it_stands(line, who):
    for t in (f'Plain Cake\n{line}\n{BODY}', f'Plain Cake\n{BODY}\n{line}\n', f'Plain Cake\n{BODY}{line}\n', f'{line}\nPlain Cake\n{BODY}'):
        r = one(t); assert (r['title'], r['author'], r['steps'], len(r['ingredients'])) == ('Plain Cake', who, STEPS, 3), (t, r)
@pytest.mark.parametrize('title,name,who', [('Plain Cake (Marian Holt)', 'Plain Cake', 'Marian Holt'), ('Plain Cake - from Marian Holt', 'Plain Cake', 'Marian Holt'), ('PLAIN CAKE BY MARIAN HOLT', 'Plain Cake', 'Marian Holt'), ('Plain Cake - Aunt Bea', 'Plain Cake', 'Aunt Bea'),
    ("Aunt Bea's Plain Cake", "Aunt Bea's Plain Cake", 'Aunt Bea'), ("MARIAN'S PLAIN CAKE", "Marian's Plain Cake", 'Marian')])
def test_a_name_in_the_title(title, name, who): r = one(title + '\n' + BODY); assert (r['title'], r['author']) == (name, who)
@pytest.mark.parametrize('title', ["Shepherd's Pie", 'Cookies by the Dozen', 'Bread by Hand', 'Cake From Scratch', 'Johnny Cake', 'Chicken (Quick and Easy)', 'Rosemary Chicken', 'Soup - Winter Style', "Baker's Bread", 'Pie (Double Crust)', 'Sloppy Joe'])
def test_a_dish_is_not_a_person(title): r = one(title + '\n' + BODY); assert (r['title'], r['author']) == (title, '')
@pytest.mark.parametrize('line', ['Remove from oven', 'From the oven to the table', 'Olive Oil', 'Pepper Jack', 'Serve Warm', 'Rosemary', 'Very Good', 'Best From Frozen'])
def test_other_short_lines_are_not_a_person(line): assert one(f'Plain Cake\n{BODY}\n{line}\n')['author'] == ''
def test_nothing_that_was_written_is_lost():
    r = one(f'Plain Cake\nThis recipe came from Marian Holt, who made it every Easter.\nGiven to us in 1978\n{BODY}'); assert r['author'] == 'Marian Holt' and 'every Easter' in r['notes']
    r = one(f'Plain Cake\n{BODY}\nCame from Marian Holt, 1978\nCame from Walter Holt\n'); assert (r['author'], r['made']) == ('Marian Holt', '1978') and 'Walter Holt' in r['notes'] and r['steps'] == STEPS
    r = one(f'Plain Cake\n{BODY}\nSource: the back of a flour bag\n'); assert r['author'] == '' and 'flour bag' in r['notes']
def test_a_name_under_one_recipe_is_not_the_title_of_the_next():
    a, b = P.parse_any(f'Plain Cake\n{BODY}\nCame from: Marian Holt\n\nCorn Bread\n{BODY}\nWalter Holt\n'); assert [(r['title'], r['author']) for r in (a, b)] == [('Plain Cake', 'Marian Holt'), ('Corn Bread', 'Walter Holt')]
def test_old_programs_have_a_place_for_it():
    r = one(MXP.replace('Serving Size', 'Recipe By     : Marian Holt\nServing Size')); assert r['author'] == 'Marian Holt'
    r = one(MXP.replace('Bake it.', 'Bake it.\n\nCame from: Walter Holt')); assert r['author'] == 'Walter Holt' and r['steps'] == ['Mix it well.', 'Bake it.']
    r = one('<?xml version="1.0"?><mx2><RcpE name="Plain Cake" author="Marian Holt"><IngR name="flour" unit="cups" qty="2"/><DirS><DirT>Bake it.</DirT></DirS></RcpE></mx2>'); assert r['author'] == 'Marian Holt'
    r = one('MMMMM----- Recipe via Meal-Master (tm) v8.05\n\n      Title: PLAIN CAKE\n Categories: Cakes\n      Yield: 8 servings\n\n      2 c  Flour\n      1 c  Sugar\n\n  Mix and bake.\n\n  From: Marian Holt\n\nMMMMM\n'); assert r['author'] == 'Marian Holt' and r['steps'] == ['Mix and bake.']
def test_in_a_cookbook_of_the_recipe_processor(tmp_path):
    O.dos(tmp_path, [('PLAIN CAKE', 'CAKES', '', 4, [('1', 'cup', 'Flour')], ['Stir and bake.', '', 'Came from: Marian Holt'])]); r = look(tmp_path).found[0]['recipe']; assert r['author'] == 'Marian Holt' and r['steps'] == ['Stir and bake.']

OLD = time.mktime((1998, 3, 4, 12, 0, 0, 0, 0, -1))
def test_the_title_on_the_page_counts_for_more_than_the_file_name(tmp_path):
    (tmp_path / 'x12 marian.txt').write_text(f'Plain Cake\n{BODY}'); f, = look(tmp_path).found; assert f['title'] == 'Plain Cake'
def test_the_date_of_the_file(tmp_path):
    p = tmp_path / 'cake.txt'; p.write_text(f'Plain Cake\n{BODY}'); os.utime(p, (OLD, OLD)); f, = look(tmp_path).found; assert f['recipe']['made'] == 'March 4, 1998' and f['dated']
    p.write_text(f'Plain Cake\nCame from Marian Holt, 1962\n{BODY}'); os.utime(p, (OLD, OLD)); f, = look(tmp_path).found; assert f['recipe']['made'] == '1962' and not f['dated']       # what is written in it counts for more
    p.write_text(f'Plain Cake\n{BODY}'); os.utime(p, (315532800, 315532800)); f, = look(tmp_path).found; assert '1980' not in f['recipe']['made'] and '1979' not in f['recipe']['made']       # a computer without a clock wrote 1980 on everything
def test_the_date_inside_a_zip(tmp_path):
    with zipfile.ZipFile(tmp_path / 'a.zip', 'w') as z: z.writestr(zipfile.ZipInfo('cake.txt', (1996, 12, 24, 10, 0, 0)), f'Plain Cake\n{BODY}')
    assert look(tmp_path).found[0]['recipe']['made'] == 'December 24, 1996'

def test_what_was_accepted_before_does_not_come_back(tmp_path):
    """The words of a recipe are read differently now. It is still the same recipe, and what was missed can be filled in."""
    t = f'Plain Cake\n{BODY}\nCame from: Marian Holt\n'; r = P.parse_text(t); import hashlib; h = hashlib.md5(json.dumps([r['title'].lower(), r['ingredients'], r['steps']]).encode()).hexdigest()
    p = tmp_path / 'Plain Cake.txt'; p.write_text(t); os.utime(p, (OLD, OLD)); j = S.Scan([str(tmp_path)], [], known=[h])
    while j.running: time.sleep(.02)
    assert not j.found and j.already == 1 and j.late == {h: {'author': 'Marian Holt', 'made': 'March 4, 1998'}}
def test_filling_in_what_was_missed(tmp_path):
    import app; app.start(); old = app.job; job = app.job = S.Scan.saved([])
    try:
        mk = lambda t, h, **k: app.save({'title': t, 'ingredients': [], 'steps': ['x'], 'found': h, **k})['id']; a, b, c = mk('One', 'h1'), mk('Two', 'h2', author='Kept', made='1950'), mk('Three', 'h3', author='Kept')
        job.late = {k: {'author': 'Marian Holt', 'made': 'March 4, 1998'} for k in ('h1', 'h2', 'h3')}; L = app.api('scan/late', {}); assert {(x['title'], x.get('author'), x.get('made')) for x in L} == {('One', 'Marian Holt', 'March 4, 1998'), ('Three', None, 'March 4, 1998')} and app.api('scan', {})['late'] == 2
        assert app.api('scan/late', {'ids': [a]}) == {'done': 1}; R = {r['id']: r for r in app.recipes()}; assert R[a]['author'] == 'Marian Holt' and R[c].get('made', '') == '' and R[b]['author'] == 'Kept' and app.api('scan', {})['late'] == 1
    finally: app.job = old

def test_the_original_can_be_read_again(tmp_path):
    import app; d = tmp_path / 'a'; d.mkdir(); (d / 'two.txt').write_text(f'Plain Cake\n{BODY}\nCame from: Marian Holt\n\nCorn Bread\n{BODY}'); O.dos(tmp_path / 'rp')
    with zipfile.ZipFile(tmp_path / 'b.zip', 'w') as z: z.writestr('old/rolls.txt', f'Zip Rolls\n{BODY}')
    (tmp_path / 'c.mxp').write_text(MXP); j = look(tmp_path); old, app.job = app.job, j
    try:
        go = lambda t: app.api('scan/original', {'id': next(f['id'] for f in j.found if f['title'] == t)})
        o = go('Corn Bread'); L = o['text'].split('\n'); assert L[o['from']] == 'Corn Bread' and L[0] == 'Plain Cake' and o['more'] == 1
        o = go('Plain Cake'); L = o['text'].split('\n'); assert o['from'] == 0 and 'Came from: Marian Holt' in L[:o['to']] and 'Corn Bread' not in L[:o['to']]
        assert 'Zip Rolls' in go('Zip Rolls')['text'] and 'lard -- cold' in go('Pie Crust - Double')['text']; t = go('Barley Soup')['text']; assert 'BARLEY SOUP' in t and 'Pearl barley' in t and 'sprinkle with parsley' in t
        os.remove(d / 'two.txt')
        with pytest.raises(ValueError, match='not there any more'): go('Corn Bread')
    finally: app.job = old
def test_corrections_are_kept(tmp_path):
    import app; app.start(); (tmp_path / 'a.txt').write_text(f'Plain Cake\n{BODY}'); j = look(tmp_path); old, app.job = app.job, j
    try:
        r = {**j.found[0]['recipe'], 'title': 'Better Cake', 'author': 'Marian Holt'}; app.api('decide', {'id': 0, 'status': 'new', 'recipe': r}); assert j.found[0]['title'] == 'Better Cake' and j.found[0]['status'] == 'new' and 'recipeId' not in j.found[0]
        i = app.api('decide', {'id': 0, 'status': 'accepted'})['recipeId']; assert next(x for x in app.recipes() if x['id'] == i)['author'] == 'Marian Holt'
    finally: app.job = old
