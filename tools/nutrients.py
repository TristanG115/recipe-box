"""Writes app/web/nutrients.json: what is in 100 grams of each food in app/foods.txt. It comes with the app, so nobody has to ask the USDA for these.
Run it after changing foods.txt or nutrients.txt:  python tools/nutrients.py FoodData_Central_sr_legacy_food_json_2018-04.json
That file is on https://fdc.nal.usda.gov/download-datasets under SR Legacy. The numbers are in the public domain."""
import json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
def lines(p):
    with open(os.path.join(ROOT, p), encoding='utf-8') as f: return [[x.strip() for x in l.split('|')] for l in f if l.strip() and l[0] != '#']
def wanted():
    with open(os.path.join(ROOT, 'app/web/nutrition.js'), encoding='utf-8') as f: s = f.read()
    return re.findall(r"\['(\d+)','", s.split('const NUTR=')[1].split(';')[0])
def main(source):
    with open(source, encoding='utf-8') as f: D = next(iter(json.load(f).values()))
    S = sorted(((d['description'], {n['nutrient']['number']: n['amount'] for n in d['foodNutrients'] if n.get('amount') is not None and n.get('nutrient', {}).get('number')}) for d in D), key=lambda x: (len(x[0]), x[0]))
    keys = wanted(); kcal = {n.strip(): float(p[1]) for p in lines('app/foods.txt') for n in p[0].split(',')}; out = {}; bad = []
    for names, start in lines('tools/nutrients.txt'):
        hit = next(((d, n) for d, n in S if d.startswith(start)), None)
        if not hit: bad.append(f'no listing: {start}'); continue
        d, n = hit
        for x in names.split(', '):
            if x not in kcal: bad.append(f'not in foods.txt: {x}'); continue
            if abs(n['208'] - kcal[x]) > max(30, kcal[x] * .3): print(f"far apart: {x} {kcal[x]:g}, {d} {n['208']:g}")
            if '-v' in sys.argv: print(f'{x}: {d}')
            out[x] = [round(n[k], 3) if k in n else None for k in keys]
    for p in lines('app/foods.txt'):
        if p[0].split(',')[0].strip() not in out: print('none for:', p[0])
    if bad: sys.exit('\n'.join(bad))
    with open(os.path.join(ROOT, 'app/web/nutrients.json'), 'w', encoding='utf-8', newline='\n') as f: f.write('{"keys":' + json.dumps(keys) + ',\n"foods":{\n' + ',\n'.join(json.dumps(k) + ':' + json.dumps(v, separators=(',', ':')) for k, v in sorted(out.items())) + '\n}}\n')
    print(len(out), 'foods')
if __name__ == '__main__': main(sys.argv[1])
