import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
import webimport as W
for u in ('https://www.allrecipes.com/recipe/10813/best-chocolate-chip-cookies/',
          'https://www.budgetbytes.com/dragon-noodles/',
          'https://www.kingarthurbaking.com/recipes/chocolate-chip-cookies-recipe',
          'https://sallysbakingaddiction.com/chewy-chocolate-chip-cookies/',
          'https://www.foodnetwork.com/recipes/alton-brown/the-chewy-recipe-1909046',
          'https://www.bettycrocker.com/recipes/ultimate-chocolate-chip-cookies/77c14e03-d8b0-4844-846d-f19304f61c57'):
    try:
        r = W.get(u); print('OK  ', r['title'], '|', r['servings'], '|', len(r['ingredients']), 'ingredients,', len(r['steps']), 'steps | first:', r['ingredients'][0])
    except ValueError as e: print('MISS', u, '|', e)

import calories as C, tempfile
f = C.Finder(os.path.join(tempfile.mkdtemp(), 'f.json'))
for n in ('dragon fruit', 'quinoa', 'tempeh', 'kohlrabi'): print('FOOD', n, '->', f.find(n))
