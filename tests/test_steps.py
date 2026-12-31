"""Directions that came as one long block become clear steps, without changing a word. All recipes are made up."""
import json, os, pytest
import scan as S, steps as T, rparser as P
CROCK = ("Cut the cabbage into thin strips. Put it in a big stone crock. Cover with cold water and let stand 2 days, changing the water every day. Drain the cabbage and rinse it well. Wash the crock. Sprinkle the bottom with coarse salt. "
         "Add a layer of cabbage and sprinkle with salt. Continue with layers of cabbage and salt. Put a plate on top to keep it under. Let stand 5-7 days until it is soft. Remove the cabbage from the crock. Rinse it and return it to the crock. "
         "Cover with cold water. Bake at 350F 35 minutes in a single layer. Serve with cream sauce.")
NOTE = 'Notes from the baker next door: If the crock were tin instead of stone, the salt would eat it!'
ROLLS = "Dissolve the yeast in 1/4 c. warm water. Scald the milk and add 2 tbsp. sugar, 1 tsp. salt and the butter. Let it cool until lukewarm. Add the yeast and 2 eggs. Beat in half the flour (about 3 c. or so). Knead in the rest until it is smooth. Cover and let rise 1 1/2 hrs. Punch down. Shape into 24 rolls. Bake at 375 deg. F for 20 min. Mrs. Holt always made two pans."
SMALL = "brown the beef and drain it. add the onion, the celery and 2 cans of tomatoes. simmer for 30 min. stirring now and then. cook the macaroni in salted water. drain it well and mix it with the beef. put it all in a big baking dish. cover it with cheese and bake at 350 for 25 minutes. it is even better the next day if there is any left."
RUNON = 'Mix the flour with ' + 'the butter and ' * 30 + 'bake.'
ALL = [CROCK, ROLLS, SMALL, RUNON, 'Mix it all. Bake 40 minutes. Cool. Serve.', '', CROCK + ' ' + ROLLS, CROCK.replace('. ', '! ')]

def test_a_long_block_becomes_steps():
    for t in (CROCK, ROLLS, SMALL):
        got = T.split(t); assert len(got) > 1 and ' '.join(got) == t and all(len(x) <= T.LONG for x in got), got
    got = T.split(CROCK); assert 4 <= len(got) <= 9 and got[0].endswith('every day.') and any(x.startswith('Bake at 350F') for x in got) and not any(x.startswith('Continue') for x in got)
def test_a_step_never_ends_at_a_short_word():
    for x in T.split(ROLLS)[:-1]: assert not x.endswith((' c.', 'tbsp.', 'tsp.', 'deg.', 'Mrs.')), x
    assert not any(x.startswith('stirring') for x in T.split(SMALL))
def test_ordinary_steps_stay():
    L = ['Mix the flour and the sugar.', 'Bake at 350 for 40 minutes. Cool on a rack.']; assert T.apart(L) == L
    assert T.split(RUNON) == [RUNON] and T.apart([CROCK, 'Repeat step 1 with the rest.']) == [CROCK, 'Repeat step 1 with the rest.']      # the numbers have to stay
def test_twice_is_the_same_as_once():
    for t in ALL: assert T.apart(T.apart([t])) == T.apart([t])
def test_a_note_goes_to_the_notes():
    r = T.clear({'steps': [CROCK, NOTE], 'notes': 'Good.'}); assert r['notes'] == 'Good.\n' + NOTE and len(r['steps']) > 3 and NOTE not in r['steps']
    assert T.clear({'steps': ['Mix.', 'Note: Good cold.'], 'notes': ''}) == {'steps': ['Mix.'], 'notes': 'Good cold.'}
    assert T.clear({'steps': [NOTE], 'notes': ''})['steps'] == [NOTE]                                                              # all there is stays where it is
def test_found_recipes_have_them_and_are_still_known(tmp_path):
    """A recipe that was found, or turned down, by an earlier version must be recognised: what it is known by does not change."""
    text = f'Stone Crock Cabbage\n\n5 pounds cabbage\n1 cup coarse salt\n\n{CROCK}\n\n{NOTE}\n'; old = P.parse_text(text); assert len(old['steps']) == 2
    f = tmp_path / 'cabbage.txt'; f.write_text(text); s = S.Scan([str(tmp_path)], str(tmp_path / 'own')); s.run(); got, = s.found; r = got['recipe']
    assert len(r['steps']) > 3 and NOTE in r['notes'] and ' '.join(r['steps']) == CROCK
    import hashlib; was = json.dumps([old['title'].lower(), old['ingredients'], old['steps']]); assert hashlib.md5(was.encode()).hexdigest() in json.dumps(got)
def test_the_web_version_does_the_same():
    pw = pytest.importorskip('playwright.sync_api'); import sys
    with pw.sync_playwright() as w:
        g = w.chromium.launch(channel='msedge' if sys.platform == 'win32' else 'chrome').new_page()
        with open(os.path.join(os.path.dirname(__file__), '..', 'app', 'web', 'text.js'), encoding='utf-8') as f: g.add_script_tag(content=f.read() + ';window.Txt=Txt')
        for t in ALL: assert g.evaluate('t=>Txt.split(t)', t) == T.split(t), t
        for L in ([CROCK, NOTE], ['Mix.', 'Note: Good cold.'], [NOTE], [CROCK, 'Repeat step 1.'], [], ['Mix.', '']): assert g.evaluate("s=>Txt.clear({steps:s,notes:'x'})", L) == T.clear({'steps': L, 'notes': 'x'}), L
