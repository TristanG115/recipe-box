"""Recipes that are only a picture: screenshots in a Word file, scans, and PDF files whose letters say nothing. All recipes are made up."""
import json, os, time, zipfile
import pytest
import picture_files as F, readers as R, scan as S
from test_find import look
WORDS = '2 cups flour\n1 cup sugar\n3 eggs\n1 teaspoon salt\n\nMix it all well.\nBake at 350 for 40 minutes.\n'
OLD = time.mktime((2009, 3, 4, 12, 0, 0, 0, 0, -1))
def put(d, name, b): p = d / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b); os.utime(p, (OLD, OLD)); return p
@pytest.fixture
def on(tmp_path):
    """Looks through the folder, and lets the app work with what was found."""
    import app; app.start(); old = app.job
    def go(d=tmp_path): app.job = look(d); return app.job
    go.api = app.api; go.app = app; yield go; app.job = old

A, B = F.png(shade=200), F.png(shade=90)
def test_pictures_come_out_of_every_kind_of_document():
    assert [R.picture('a.docx', F.docx([A, B]), k) for k in range(R.pictures('a.docx', F.docx([A, B])))] == [('image/png', A), ('image/png', B)]      # in the order in which they stand on the page
    junk = b'\xd0\xcf\x11\xe0' + bytes(5000); assert R.pictures('a.doc', junk + A + junk + B) == 2 and R.picture('a.doc', junk + A + junk + B, 1) == ('image/png', B)
    assert R.picture('a.rtf', b'{\\rtf1 {\\pict\\pngblip\\picw10 ' + A.hex().encode() + b'}}', 0) == ('image/png', A) and R.picture('a.png', A, 0) == ('image/png', A)
    assert R.pictures('a.docx', F.docx([b'\x89PNG\r\n\x1a\n tiny'])) == 0 and R.pictures('a.docx', b'broken') == 0 and R.pictures('a.pdf', b'broken') == 0
def test_a_page_of_a_pdf_can_be_shown():
    b = F.pdf([(None, ['Hello']), (F.scan(), [])]); assert R.pictures('a.pdf', b) == 2; k, p = R.picture('a.pdf', b, 0); assert k == 'image/png' and p[:4] == b'\x89PNG' and int.from_bytes(p[16:20], 'big') > 1200
    with pytest.raises(ValueError): R.picture('a.pdf', b, 7)
@pytest.mark.parametrize('name,b', [('Corn_Pudding.docx', F.docx([A])), ('corn pudding recipe.docx', F.docx([A], ['Corn Pudding'])), ('Corn Pudding.pdf', F.pdf([(F.scan(), [])])), ('Corn Pudding.png', A), ('Corn Pudding.pdf', F.pdf([(None, ['/0/1/2/1/0 /5/6/7/8/9 /11/12/6/6/9 /13/6/8/9'] * 9)]))])
def test_a_picture_becomes_a_recipe(on, tmp_path, name, b):
    """It can be looked at, corrected and accepted like any other one."""
    put(tmp_path / 'Recipes', name, b); f, = on().found; assert f['type'] == 'picture' and f['title'] == 'Corn Pudding' and f['pics'] == 1 and not f.get('quiet')
    on.api('scan/read', {'id': 0, 'text': WORDS + 'Came from: Marian Holt'}); r = f['recipe']; assert (r['title'], r['author'], r['made'], len(r['ingredients'])) == ('Corn Pudding', 'Marian Holt', 'March 4, 2009', 4) and 'picture' in r['unsure'][0] and f['dated']
    o = on.api('scan/original', {'id': 0}); assert o['pics'] == 1 and '3 eggs' in o['text']
    i = on.api('decide', {'id': 0, 'status': 'accepted'})['recipeId']; assert next(x for x in on.app.recipes() if x['id'] == i)['title'] == 'Corn Pudding'; f['status'] = 'new'
def test_a_picture_without_words_can_still_be_typed_in(on, tmp_path):
    put(tmp_path / 'Recipes', 'Corn Pudding.docx', F.docx([A])); f, = on().found; on.api('scan/read', {'id': 0, 'text': 'zz'}); assert f['poor'] and f['recipe']['title'] == 'Corn Pudding' and f['recipe']['ingredients'] == [] and not f.get('quiet')
def test_the_name_of_a_camera_is_not_the_name_of_a_dish(on, tmp_path):
    put(tmp_path / 'Recipes', 'IMG_2041.png', A); f, = on().found; on.api('scan/read', {'id': 0, 'text': 'Corn Pudding\n\n' + WORDS}); assert f['title'] == 'Corn Pudding'
def test_documents_elsewhere_only_show_up_when_they_are_a_recipe(on, tmp_path):
    """A Word file with nothing but a picture could be anything, so its words are read first."""
    put(tmp_path / 'Old', 'Sweet Rub.docx', F.docx([A, B])); put(tmp_path / 'Old', 'tax.pdf', F.pdf([(F.scan(), [])])); put(tmp_path / 'Old', 'holiday.png', A); j = on(); assert len(j.found) == 2 and all(f['quiet'] for f in j.found) and j.state()['shown'] == 0
    for f in j.found: on.api('scan/read', {'id': f['id'], 'text': WORDS if f['title'] == 'Sweet Rub' else 'Form 1040\nWages 200\nMail it before April 15 to the address below'})
    assert [f['title'] for f in j.found if not f['quiet']] == ['Sweet Rub'] and all(f['read'] for f in j.found) and j.state()['shown'] == 1
def test_words_under_a_scan_that_are_full_of_mistakes(on, tmp_path):
    """A scanner wrote its own words into the file, and got many of them wrong. The picture is read again, and the better one counts."""
    bad = ['Lemon Loaf', "2cups fl0ur sift'ed", "1cup sug'J,ar whi1e", '3 tableJpoons butter', '1 teaspoon gar/it salt!y', '1 teaspoon salt', '2 eggs', 'Preheat the oven and mix', '2 cups fl!our', 'Mixthe butterand', "Bakeit inthe oven,J'at350", 'S1ice i!t and serveit']
    put(tmp_path / 'Recipes', 'Lemon Loaf.pdf', F.pdf([(F.scan(), bad)])); f, = on().found; assert f['type'] == 'recipe' and f['reread']; on.api('scan/read', {'id': 0, 'text': 'Lemon Loaf\n' + WORDS}); assert f['recipe']['ingredients'][0] == {'amount': '2', 'unit': 'cup', 'item': 'flour'} and f['read']
    f['recipe']['title'] = 'Kept'; on.api('scan/read', {'id': 0, 'text': 'x'}); assert f['recipe']['title'] == 'Kept'
def test_two_recipes_on_scanned_pages(on, tmp_path):
    put(tmp_path / 'Recipes', 'scan0001.pdf', F.pdf([(F.scan(), []), (F.scan(), [])])); j = on(); assert j.found[0]['pics'] == 2; on.api('scan/read', {'id': 0, 'text': f'Corn Pudding\n\n{WORDS}\n\nPlum Cake\n\n{WORDS}'}); assert [f['title'] for f in j.found] == ['Corn Pudding', 'Plum Cake'] and j.found[1]['pics'] == 2
    on.api('scan/read', {'id': 0, 'text': f'Corn Pudding\n\n{WORDS}\n\nPlum Cake\n\n{WORDS}'}); assert len(j.found) == 2
def test_pictures_in_a_zip(on, tmp_path):
    with zipfile.ZipFile(tmp_path / 'Recipes.zip', 'w') as z:
        for n, b in (('a/Corn Pudding.docx', F.docx([A])), ('a/Plum Cake.png', B)): z.writestr(zipfile.ZipInfo(n, (2009, 3, 4, 12, 0, 0)), b)
    j = on(); assert sorted(f['title'] for f in j.found) == ['Corn Pudding', 'Plum Cake']; f = next(f for f in j.found if f['title'] == 'Plum Cake'); assert j.picture(f, 0) == ('image/png', B); on.api('scan/read', {'id': f['id'], 'text': WORDS}); assert f['recipe']['made'] == 'March 4, 2009'
def test_the_same_scan_twice_is_shown_once(on, tmp_path):
    for d in 'ab': put(tmp_path / 'Recipes' / d, 'Corn Pudding.docx', F.docx([A]))
    j = on(); assert len(j.found) == 1 and j.already == 1
def test_a_list_from_before_the_update(on):
    """Scans were called 'Needs help' until now, with nothing to press."""
    f = {'id': 0, 'hash': 'x', 'status': 'new', 'type': 'other', 'title': 'Scanned PDF, may be a recipe', 'path': 'C:\\Recipes\\corn_pudding.pdf', 'file': 'corn_pudding.pdf', 'folder': 'C:\\Recipes'}; j = S.Scan.saved([f]); assert j.found[0]['type'] == 'picture' and j.found[0]['title'] == 'Corn Pudding'

import rparser as P
def test_a_group_of_ingredients_that_share_one_amount():
    r, = P.parse_any('Bean Salad\nFrom Marian Holt\n1 cup each\nChopped onion\nCelery\nVinegar\n1 can drained\nGreen beans\nKidney beans\nMix and eat!\n', 'x', True); assert [(i['amount'], i['unit'], i['item']) for i in r['ingredients']] == [('1', 'cup', 'chopped onion'), ('1', 'cup', 'celery'), ('1', 'cup', 'vinegar'), ('1', 'can', 'green beans, drained'), ('1', 'can', 'kidney beans, drained')]
    assert r['steps'] == ['Mix and eat!'] and r['title'] == 'Bean Salad'
def test_other_words_above_the_lists():
    r, = P.parse_any('Egg Rolls\nIngrediants:\n1 package egg roll skins\n2 cups cooked meat\nOil for frying\nCooking:\nSlice everything small\nuse about 1 tbsp of oil\nFry until brown\nSauce:\n1 part sesame oil\n2 parts soy sauce\n'); I = [i['item'] for i in r['ingredients']]; assert I[:3] == ['egg roll skins', 'cooked meat', 'Oil for frying'] and 'Sauce:' in I and I.index('Sauce:') < len(I) - 2; assert 'Slice everything small' in ' '.join(r['steps']) and 'Fry until brown' in ' '.join(r['steps'])
def test_a_short_direction_above_the_ingredients_is_kept():
    r, = P.parse_any('Sloppy Joes\nFrom: Marian Holt\nCook in skillet.\n2 lb hamburger\n1/2 cup onion\nDrain grease and add:\n1 Tbsp vinegar\nSimmer until thick.\n'); assert r['steps'][0] == 'Cook in skillet.' and r['title'] == 'Sloppy Joes' and r['author'] == 'Marian Holt'
def test_directions_that_each_have_their_own_line():
    r, = P.parse_any('Egg Rolls\nIngredients:\n1 package egg roll skins\n2 cups cooked meat\nCooking:\nSlice everything small\nStir fry and set aside\nadd vegetables to the meat, stir it well, and let it all cool to room temperature\nFry until brown\n'); assert r['steps'] == ['Slice everything small', 'Stir fry and set aside add vegetables to the meat, stir it well, and let it all cool to room temperature', 'Fry until brown']
    r, = P.parse_any('Plain Cake\n2 cups flour\n1 cup sugar\n1 tsp salt\nStir the flour and the sugar together in a large\nbowl. Bake it in a hot oven until the top of the\nCake is brown.\n'); assert r['steps'] == ['Stir the flour and the sugar together in a large bowl. Bake it in a hot oven until the top of the Cake is brown.']       # lines that only end because the page is narrow
def test_everything_under_ingredients_is_one():
    r, = P.parse_any('Wilted Salad\nIngrediants:\nUse 1 quart of spinach, lettuce or any other greens (Aunt Bea always used dandelions)\n4 slices of bacon\nThinly sliced onion to taste\n2 Bags of Chocolate Wafers (I use the store brand, but any other one works just as well)\nCooking:\nFry bacon slowly.\nHeat and pour over salad.\n'); assert [(i['amount'], i['unit']) for i in r['ingredients']] == [('1', 'quart'), ('4', 'slice'), ('', ''), ('2', '')] and r['ingredients'][0]['item'].startswith('spinach, lettuce') and r['steps'][0].startswith('Fry')
def test_facts_have_their_own_place():
    r, = P.parse_any('Pesto\nServes: 6\nPrep Time: 8 Minutes\nTotal Time 3 Hours 18 Minutes\n1 cup basil\n2 cups oil\nSodium: 94 mg (without salt)\nMix it well and serve it.\nServing Size: 1/2 cup sauce\n'); assert (r['servings'], r['time']) == ('6', '3 Hours 18 Minutes') and 'Sodium' in r['nutrition'] and '1/2 cup sauce' in r['nutrition'] and r['steps'] == ['Mix it well and serve it.'] and '8 Minutes' in r['notes']
def test_a_word_at_the_end_of_a_sentence_is_not_a_heading():
    r, = P.parse_any('Chicken Soup\nThe slow cooker gently brings out simple\ningredients.\nThis soup is right for fall.\n2 cups leek\n1 cup celery\nCook it for an hour and serve.\n'); assert len(r['ingredients']) == 2
def test_dashes_right_before_the_amount():
    r, = P.parse_any('Sweet Rub\n+ 1/4 cup brown sugar\n-2 8oz packages of cream cheese\n-1.5 pounds cheese\n•1 tablespoon salt\n- 2 teaspoons pepper\n', 'Sweet Rub', True); assert [(i['amount'], i['unit']) for i in r['ingredients']] == [('1/4', 'cup'), ('2', ''), ('1.5', 'pound'), ('1', 'tablespoon'), ('2', 'teaspoon')]
def test_an_ingredient_that_goes_on_in_the_next_line():
    """A narrow column in a cookbook."""
    r, = P.parse_any('Lettuce Rolls\n1 pound boneless, skinless turkey\nbreasts\n8 ounces canned bamboo shoots,\nrinsed and drained\n1 tablespoon cornstarch mixed with\n2 tablespoons water\n2 cups thinly sliced green leek\n(from 2 large leeks)\n1 teaspoon sesame oil\nStir fry it all and serve.\n'); assert [i['item'] for i in r['ingredients']] == ['boneless, skinless turkey breasts', 'canned bamboo shoots, rinsed and drained', 'cornstarch mixed with 2 tablespoons water', 'thinly sliced green leek (from 2 large leeks)', 'sesame oil'] and r['steps'] == ['Stir fry it all and serve.']
    r, = P.parse_any('Rolls\nIngredients:\n2 cups cooked meat (leftover chicken, ham, beef or pork)\nseveral mushrooms\n1/2 cup sprouts\nDirections:\nMix it.\n'); assert [i['item'] for i in r['ingredients']][1] == 'several mushrooms'
def test_remarks_between_the_ingredients():
    r, = P.parse_any('Pretzel Rods\nIngredients:\n2 Bags of Caramel Bits\nThe caramel bits are softer when they harden up, other than that there is no huge difference.\n1 Bag of Pretzel Rods\n1 cup coconut\n2 tbsp oil\nWax Paper\nDirections:\nMelt the caramel and dip the rods.\n', 'x', True); assert [i['item'] for i in r['ingredients']] == ['Bags of Caramel Bits', 'Bag of Pretzel Rods', 'coconut', 'oil', 'Wax Paper'] and 'softer' in r['notes'] and r['steps'] == ['Melt the caramel and dip the rods.']
def test_the_title_in_the_middle_of_the_page_is_not_a_direction():
    r, = P.parse_any('2 cups flour\n1 cup sugar\n1 tsp salt\n\nPlain Cake\n\nMix it all well.\nBake it until brown.\n', 'Plain Cake'); assert r['title'] == 'Plain Cake' and r['steps'] == ['Mix it all well. Bake it until brown.']
def test_a_message_is_read_as_a_story_and_a_page_as_a_page(on, tmp_path):
    """The screen also sends what it makes of the words as a post. That only counts when it saw more amounts. Which file is found first depends on the disk."""
    for n in 'ab': put(tmp_path / 'Recipes', f'Baked {n} Fish.png', F.png(shade=90 if n == 'a' else 200))
    j = on(); A, B = sorted(j.found, key=lambda f: f['path']); I = [{'amount': '1/4', 'unit': 'cup', 'item': 'cheese'}, {'amount': '1/2', 'unit': 'cup', 'item': 'cream'}, {'amount': '1', 'unit': 'teaspoon', 'item': 'salt'}]; post = {'title': 'x', 'servings': '6\nPrep', 'ingredients': I, 'steps': ['Baked a Fish', 'Broil it for 8 minutes.', 'Serve it.', 'Love, Dad']}
    on.api('scan/read', {'id': A['id'], 'text': 'It needs 1/4 cup cheese, 1/2 cup cream and\n1 teaspoon salt. Broil it for 8 minutes. Serve it. Love, Dad', 'post': post}); r = A['recipe']; assert r['ingredients'] == I and r['servings'] == '6' and r['author'] == 'Dad' and r['steps'] == ['Broil it for 8 minutes.', 'Serve it.']
    on.api('scan/read', {'id': B['id'], 'text': WORDS, 'post': post}); assert len(B['recipe']['ingredients']) == 4
