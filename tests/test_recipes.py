import pytest, rparser as P

@pytest.mark.parametrize('line,want', [
    ('2 cups flour', ('2', 'cup', 'flour')), ('1½ T. butter', ('1 1/2', 'tablespoon', 'butter')),
    ('10 each Apples', ('10', 'each', 'Apples')), ('3 eggs', ('3', '', 'eggs')), ('2 to 3 lbs beef', ('2-3', 'pound', 'beef')),
    ('3 L tablespoons Tapioca', ('3', 'tablespoon', 'Tapioca')), ('9.5 in glass pan', ('', '', '9.5 in glass pan')), ('100g sugar', ('100', 'gram', 'sugar')),
    ('1/3 c. oil', ('1/3', 'cup', 'oil')), ('2 C sugar', ('2', 'cup', 'sugar')), ('350 F oven', ('', '', '350 F oven')), ('3 dl cream', ('3', 'dl', 'cream')), ('5 cl rum', ('5', 'cl', 'rum'))])
def test_line(line, want):
    r = P.parse_line(line); assert (r['amount'], r['unit'], r['item']) == want

MXP = '''                     *  Exported from  MasterCook  *

                           PIE CRUST - DOUBLE

Serving Size  : 8     Preparation Time :0:00
Categories    : Pies

  Amount  Measure       Ingredient -- Preparation Method
--------  ------------  --------------------------------
   3 3/4  cups          flour
   1 1/2  cups          lard -- cold

Mix it
well.

Bake it.

                   - - - - - - - - - - - - - - - - - - - 

Per Serving (excluding unknown items): 4474 Calories
'''
def test_mastercook():
    r, = P.parse_any(MXP)
    assert r['title'] == 'Pie Crust - Double' and r['steps'] == ['Mix it well.', 'Bake it.'] and r['nutrition'].startswith('Per Serving')
    assert r['ingredients'][1] == {'amount': '1 1/2', 'unit': 'cup', 'item': 'lard, cold'}

def test_cookbook_splits():
    t = 'Meat Loaf\n\n2 lbs beef\n1 cup crumbs\n\nMix and bake at 350F.\n\nCorn Bread\n\n1 cup cornmeal\n1 cup milk\n\nFor the topping:\n2 tbsp butter\n1 tbsp honey\n\nMix and pour into a pan. Bake.\n'
    assert [r['title'] for r in P.parse_any(t)] == ['Meat Loaf', 'Corn Bread']

def test_letter_is_not_a_recipe():
    assert P.parse_any('Dear Bob,\nWe had 3 cups of coffee and 2 slices of pie.\nMix up the kids.\n') == []

def test_plural():
    assert [P.plural('cup', a) for a in ('1/2', '1', '2', '1 1/2')] == ['cup', 'cup', 'cups', 'cups'] and P.plural('pinch', '2') == 'pinches'
def test_a_label_is_not_the_name_and_serves_0_says_nothing():
    import rparser as P; r, = P.parse_any('Recipe Name: PIZZA CRUST\nCategory: MAIN DISH\nServes: 0\n\n2 Pack Dry yeast\n4 1/2 Cup Flour\n1 1/2 Cup Warm water\n\nMix water and yeast. Knead for 5 minutes.\n', '', True)
    assert (r['title'], r['category'], r['servings']) == ('Pizza Crust', 'Main dish', '')
