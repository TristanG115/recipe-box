"""Odd recipe files, the way they really turn up on old computers: strange layouts, forgotten programs, wrong names. Everything in them is made up."""
import base64, gzip, io, json, struct, tarfile, zipfile
import picture_files as F

# ---- the same few words in many layouts: name of the file -> what is in it, the dish, how many ingredients at least, and one ingredient that has to be right
def T(s): return s.strip('\n') + '\n'
LAYOUTS = {
 'dashes.txt': (T("""
Plum Pudding

-2 cups plums
-1 cup sugar
-6 eggs
-1 tsp salt

Mix the plums and the sugar. Bake for an hour.
"""), 'Plum Pudding', 4, ('1', 'cup', 'sugar')),
 'words for numbers.txt': (T("""
Walnut Loaf

One cup sugar
Two cups flour
Half a cup of milk
Three eggs
One and a half teaspoons baking powder

Beat the eggs and the sugar. Stir in the rest and bake in a slow oven until done.
"""), 'Walnut Loaf', 5, ('1/2', 'cup', 'milk')),
 'amounts behind.txt': (T("""
Oat Scones

Flour ........ 2 cups
Oats ......... 1 cup
Butter ....... 1/2 cup
Baking powder  2 tsp
Milk ......... 3/4 cup

Rub the butter into the flour. Add the rest, cut in rounds and bake 12 minutes.
"""), 'Oat Scones', 5, ('2', 'cup', 'Flour')),
 'amounts behind a dash.txt': (T("""
Leek Soup
Leeks - 4
Potatoes - 3 large
Stock - 2 quarts
Cream - 1/2 cup
Boil the leeks and potatoes in the stock until soft. Stir in the cream and serve.
"""), 'Leek Soup', 4, ('1/2', 'cup', 'Cream')),
 'all in one paragraph.txt': (T("""
Soda Cake

Take 2 cups flour, 1 cup sugar, 2 eggs, 1/2 cup butter and 1 tsp soda. Mix it all well, pour in a greased pan and bake at 350 for 30 minutes. Cool before you cut it.
"""), 'Soda Cake', 5, ('1/2', 'cup', 'butter')),
 'no spaces.txt': (T("""
Date Squares

2c flour
1/2c. sugar
1tsp vanilla
200g dates
2T butter
350F oven

Mix, spread in a pan and bake 25 minutes.
"""), 'Date Squares', 5, ('200', 'gram', 'dates')),
 'numbered list.txt': (T("""
Bean Casserole

Ingredients
1. 2 cans beans
2. 1 cup cheese
3. 1/2 cup milk
4. 1 small onion, chopped

Directions
1. Mix everything.
2. Bake at 350 for 40 minutes.
"""), 'Bean Casserole', 4, ('1', 'cup', 'cheese')),
 'directions first.txt': (T("""
Berry Shortcake

Directions
Whip the cream with the sugar. Slice the cakes and pile on the berries. Chill and serve.

Ingredients
2 cups berries
1 cup cream
2 tbsp sugar
6 small cakes
"""), 'Berry Shortcake', 4, ('1', 'cup', 'cream')),
 'what you need.txt': (T("""
Porch Lemonade

What you need:
6 lemons
1 cup sugar
2 quarts water
a pinch of salt

What you do:
Heat the sugar with a little of the water until it is gone. Add the juice and the rest of the water. Chill.
"""), 'Porch Lemonade', 4, ('1', 'cup', 'sugar')),
 'things youll need.txt': (T("""
Campfire Corn

You'll need
Corn on the cob
Butter
Salt
Foil

Here's how
Spread the butter on the corn. Wrap it in foil and roast it in the coals for 20 minutes.
"""), 'Campfire Corn', 3, ('', '', 'Butter')),
 'two columns.txt': (T("""
Pepper Relish

12 red peppers              1 quart vinegar
12 green peppers            2 cups sugar
10 small onions             3 tbsp salt

Chop the peppers and onions. Add the rest and boil for 20 minutes. Pour in jars.
"""), 'Pepper Relish', 6, ('3', 'tablespoon', 'salt')),
 'ingredients on one line.txt': (T("""
Quick Noodles

Ingredients: 8 oz noodles, 2 tbsp butter, 1/2 cup cream, 1 cup peas
Directions: Boil the noodles. Melt the butter with the cream, add the peas and stir it all together.
"""), 'Quick Noodles', 4, ('2', 'tablespoon', 'butter')),
 'no amounts at all.txt': (T("""
Garden Salad

Ingredients: lettuce, tomatoes, cucumber, radishes, oil and vinegar

Wash and chop everything. Toss with the oil and vinegar just before you serve it.
"""), 'Garden Salad', 5, ('', '', 'cucumber')),
 'capitals.txt': (T("""
SAUSAGE GRAVY

1 LB. SAUSAGE
1/3 C. FLOUR
3 C. MILK
1 TSP. PEPPER

BROWN THE SAUSAGE. STIR IN THE FLOUR. ADD THE MILK AND COOK UNTIL THICK.
"""), 'Sausage Gravy', 4, ('3', 'cup', 'MILK')),
 'boxes to tick.txt': (T("""
Trail Bars

[ ] 2 cups oats
[ ] 1 cup honey
[x] 1/2 cup raisins
o  1 cup nuts
o  1 tsp cinnamon

Warm the honey, mix with the rest, press in a pan and chill.
"""), 'Trail Bars', 5, ('1/2', 'cup', 'raisins')),
 'dashes in fractions.txt': (T("""
Buttermilk Biscuits

2-1/2 cups flour
1-1/2 tsp. baking powder
2 (8 oz.) pkgs. cream cheese
1 lg. egg
3/4 c. buttermilk

Cut the cheese into the flour. Stir in the egg and buttermilk. Bake at 425 for 12 minutes.
"""), 'Buttermilk Biscuits', 5, ('2 1/2', 'cup', 'flour')),
 'a forwarded mail.txt': (T("""
> > Subject: that squash bake
> >
> > Squash Bake
> >
> > 4 cups squash, sliced
> > 1 cup cheese
> > 1/2 cup cracker crumbs
> > 2 tbsp butter
> >
> > Layer the squash and the cheese. Top with crumbs and butter and bake at
> > 350 for 35 minutes.
"""), 'Squash Bake', 4, ('1', 'cup', 'cheese')),
 'a drink.txt': (T("""
Harbor Punch

2 oz rum
1 oz lime juice
4 oz ginger ale
1 dash bitters

Shake the rum and the lime juice with ice. Strain into a tall glass and top with the ginger ale. Garnish with a lime wheel.
"""), 'Harbor Punch', 4, ('1', 'ounce', 'lime juice')),
 'aus deutschland.txt': (T("""
Apfelkuchen

Zutaten
500 g Mehl
2 EL Zucker
1 TL Salz
250 ml Milch
3 Eier
1 Prise Zimt

Zubereitung
Das Mehl mit dem Zucker und dem Salz verrühren. Die Milch und die Eier dazugeben. Bei 180 Grad 40 Minuten backen.
"""), 'Apfelkuchen', 6, ('2', 'tablespoon', 'Zucker')),
 'de france.txt': (T("""
Tarte aux poires

Ingrédients :
- 250 g de farine
- 125 g de beurre
- 2 c. à soupe de sucre
- 1 c. à café de sel
- 4 poires

Préparation :
Mélanger la farine et le beurre. Ajouter le sucre et le sel. Étaler la pâte, poser les poires et cuire 35 minutes.
"""), 'Tarte aux poires', 5, ('2', 'tablespoon', 'sucre')),
 'de la abuela.txt': (T("""
Arroz con leche

Ingredientes
1 taza de arroz
4 tazas de leche
3/4 taza de azúcar
1 cucharadita de canela

Preparación
Hervir el arroz con la leche. Agregar el azúcar y la canela y cocinar 20 minutos.
"""), 'Arroz con leche', 4, ('4', 'cup', 'leche')),
 'della nonna.txt': (T("""
Torta di mele

Ingredienti
300 g di farina
150 g di zucchero
3 uova
2 cucchiai di burro

Preparazione
Mescolare la farina con lo zucchero. Aggiungere le uova e il burro e cuocere in forno per 40 minuti.
"""), 'Torta di mele', 4, ('2', 'tablespoon', 'burro')),
 'amounts on their own line.txt': (T("""
Beet Dip

Ingredients
2 cups
cooked beets
1/2 cup
yogurt
1 clove
garlic
1 tsp
salt

Directions
Blend everything until smooth. Chill and serve.
"""), 'Beet Dip', 4, ('1/2', 'cup', 'yogurt')),
 'tabs.txt': ('Rye Rounds\n\nQty\tMeasure\tIngredient\n2\tcups\trye flour\n1\tcup\twarm water\n1\ttbsp\tmolasses\n2\ttsp\tyeast\n\nMethod\nMix and knead the dough. Let it rise, shape it in rounds and bake 30 minutes.\n', 'Rye Rounds', 4, ('1', 'tablespoon', 'molasses')),
 'name and label.txt': (T("""
Recipe Name: Tomato Jam
Submitted by: Orla Finch
Prep Time: 10 min
Ingredients:
 4 lbs tomatoes
 3 cups sugar
 2 tbsp lemon juice
Instructions:
 Peel and chop the tomatoes. Cook with the rest for 2 hours. Pour in jars.
"""), 'Tomato Jam', 3, ('3', 'cup', 'sugar')),
 'a letter from an aunt.txt': (T("""
Dear Pim,

It was so good to see you all in June. Here is the recipe for the rhubarb pie you asked for.

3 cups rhubarb
1 1/4 cups sugar
3 tbsp flour
1 egg
2 pie crusts

Mix the rhubarb, the sugar, the flour and the egg. Fill the crust, cover it and bake at 400 for 45 minutes.

Give my love to the boys.
Aunt Orla
"""), 'Rhubarb Pie', 5, ('3', 'tablespoon', 'flour')),
}
def text(name): return LAYOUTS[name][0]
def simple(title, *more): return [title, '', '2 cups flour', '1 cup sugar', '3 eggs', '1/2 tsp nutmeg', *more, '', 'Beat the eggs and the sugar.', 'Fold in the flour and bake at 350 for 40 minutes.']
IS = ('1/2', 'teaspoon', 'nutmeg')

# ---- forgotten kinds of files
def zipped(files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, d in files.items(): z.writestr(n, d)
    return b.getvalue()
WORD = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
def word(lines, wrap='{}'): return zipped({'word/document.xml': f'<w:document {WORD}><w:body>' + wrap.format(''.join(f'<w:p><w:r><w:t>{l}</w:t></w:r></w:p>' for l in lines)) + '</w:body></w:document>'})
def word_table(title, rows, steps):
    p = lambda t: f'<w:p><w:r><w:t>{t}</w:t></w:r></w:p>'
    return zipped({'word/document.xml': f'<w:document {WORD}><w:body>' + p(title) + '<w:tbl>' + ''.join('<w:tr>' + ''.join(f'<w:tc>{p(c)}</w:tc>' for c in r) + '</w:tr>' for r in rows) + '</w:tbl>' + ''.join(map(p, steps)) + '</w:body></w:document>'})
def slides(title, a, b):
    A = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'; s = lambda L: f'<p:sld xmlns:p="p" {A}>' + ''.join(f'<a:p><a:r><a:t>{l}</a:t></a:r></a:p>' for l in L) + '</p:sld>'
    return zipped({'ppt/slides/slide1.xml': s([title]), 'ppt/slides/slide2.xml': s(a), 'ppt/slides/slide10.xml': s(b)})
def ods(rows):
    return zipped({'mimetype': 'application/vnd.oasis.opendocument.spreadsheet', 'content.xml': '<office:document-content xmlns:office="o" xmlns:table="t" xmlns:text="x">' + ''.join('<table:table-row>' + ''.join(f'<table:table-cell><text:p>{c}</text:p></table:table-cell>' for c in r) + '</table:table-row>' for r in rows) + '</office:document-content>'})
def ole(parts):
    """A file with parts in it, the way Office wrote them until 2003."""
    S = 512; fat = []; data = b''; dirs = []; pad = lambda d: d + b'\0' * (-len(d) % S)
    for n, d in parts.items():
        d = d + b'\0' * max(0, 4096 - len(d)); a = len(fat); k = len(pad(d)) // S; fat += [*range(a + 1, a + k), 0xFFFFFFFE]; data += pad(d); dirs.append((n, a, len(d)))
    def entry(n, kind, a, size, child=0xFFFFFFFF, right=0xFFFFFFFF):
        u = n.encode('utf-16-le') + b'\0\0'; return u.ljust(64, b'\0') + struct.pack('<HBBIII', len(u), kind, 1, 0xFFFFFFFF, right, child) + b'\0' * 36 + struct.pack('<III', a, size, 0)
    e = entry('Root Entry', 5, 0xFFFFFFFE, 0, 1) + b''.join(entry(n, 2, a, z, right=k + 2 if k + 1 < len(dirs) else 0xFFFFFFFF) for k, (n, a, z) in enumerate(dirs)); e = pad(e)
    at = len(fat); k = len(e) // S; fat += [*range(at + 1, at + k), 0xFFFFFFFE]; f = len(fat); fat.append(0xFFFFFFFD); assert len(fat) <= 128
    head = b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1' + b'\0' * 16 + struct.pack('<HHHHH', 62, 3, 0xFFFE, 9, 6) + b'\0' * 10 + struct.pack('<IIIIIIII', 1, at, 0, 4096, 0xFFFFFFFE, 0, 0xFFFFFFFE, 0) + struct.pack('<109I', f, *[0xFFFFFFFF] * 108)
    return head + data + e + struct.pack('<128I', *fat, *[0xFFFFFFFF] * (128 - len(fat)))
def old_excel(rows):
    """Words are kept in one list, numbers in the cells."""
    words = []; cells = b''; rec = lambda k, d: struct.pack('<HH', k, len(d)) + d
    for y, r in enumerate(rows):
        for x, c in enumerate(r):
            if isinstance(c, str):
                if c: words.append(c); cells += rec(0xFD, struct.pack('<HHHI', y, x, 0, len(words) - 1))
            elif c == int(c): cells += rec(0x27E, struct.pack('<HHHI', y, x, 0, int(c) << 2 | 2))
            else: cells += rec(0x203, struct.pack('<HHHd', y, x, 0, c))
    sst = struct.pack('<II', len(words), len(words)) + b''.join(struct.pack('<HB', len(w), 0) + w.encode('latin-1') for w in words)
    bof = rec(0x809, struct.pack('<HHHHII', 0x600, 5, 0, 0, 0, 0)); return ole({'Workbook': bof + rec(0xFC, sst) + rec(0x0A, b'') + bof.replace(b'\x05\0', b'\x10\0', 1) + cells + rec(0x0A, b'')})
def old_slides(lines):
    a = lambda k, d: struct.pack('<HHI', 0, k, len(d)) + d; return ole({'PowerPoint Document': a(4000, '\r'.join(lines[:6]).encode('utf-16-le')) + a(4008, '\r'.join(lines[6:]).encode('cp1252'))})
def outlook(subject, lines): return ole({'__substg1.0_0037001F': subject.encode('utf-16-le'), '__substg1.0_1000001F': '\r\n'.join(lines).encode('utf-16-le')})
def mail(subject, body='See the file.', attach=None):
    s = f'From: a@example.com\nTo: b@example.com\nSubject: {subject}\nMIME-Version: 1.0\nContent-Type: multipart/mixed; boundary="xx"\n\n--xx\nContent-Type: text/plain\n\n{body}\n'
    if attach: n, d = attach; s += f'--xx\nContent-Type: application/octet-stream; name="{n}"\nContent-Transfer-Encoding: base64\nContent-Disposition: attachment; filename="{n}"\n\n{base64.encodebytes(d).decode()}\n'
    return (s + '--xx--\n').encode()
def mbox(*mails): return b''.join(b'From x@example.com Sat Jan  3 01:05:34 2009\n' + m + b'\n' for m in mails)
def saved_page(lines): return ('From: <Saved by a browser>\nSubject: x\nMIME-Version: 1.0\nContent-Type: multipart/related; type="text/html"; boundary="yy"\n\n--yy\nContent-Type: text/html; charset="utf-8"\nContent-Transfer-Encoding: quoted-printable\n\n<html><body>' + ''.join(f'<p>{l}</p>=\n' for l in lines) + '</body></html>\n--yy--\n').encode()
def schema(title): return {'@context': 'https://schema.org', '@type': 'Recipe', 'name': title, 'author': {'@type': 'Person', 'name': 'Orla Finch'}, 'recipeYield': '8', 'totalTime': 'PT1H10M', 'recipeIngredient': simple(title)[2:6], 'recipeInstructions': [{'@type': 'HowToStep', 'text': s} for s in simple(title)[-2:]]}
def paprika(title): return gzip.compress(json.dumps({'name': title, 'ingredients': '\n'.join(simple(title)[2:6]), 'directions': '\n\n'.join(simple(title)[-2:]), 'notes': 'Good warm.', 'servings': '8', 'source': 'Orla Finch', 'photo_data': None}).encode())
def tiff(w=400, h=500):
    """One grey page, not packed."""
    import random; r = random.Random(2); d = bytes(200 + r.randrange(40) for _ in range(w * h)); T = [(256, 4, 1, w), (257, 4, 1, h), (258, 3, 1, 8), (259, 3, 1, 1), (262, 3, 1, 1), (273, 4, 1, 8), (277, 3, 1, 1), (278, 4, 1, h), (279, 4, 1, len(d))]
    return b'II*\0' + struct.pack('<I', 8 + len(d)) + d + struct.pack('<H', len(T)) + b''.join(struct.pack('<HHII', *t) for t in T) + b'\0' * 4
def lines_pdf(lines): return F.pdf([(None, lines)])
def tar(files):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode='w:gz') as t:
        for n, d in files.items(): i = tarfile.TarInfo(n); i.size = len(d); t.addfile(i, io.BytesIO(d))
    return b.getvalue()
def kinds():
    """name of the file -> what is in it and the dish"""
    s = lambda t, *m: '\r\n'.join(simple(t, *m)).encode(); web = lambda t: '<html><body>' + ''.join(f'<p>{l}</p>' for l in simple(t)) + '</body></html>'
    rows = lambda t: [[t], ['Amount', 'Unit', 'Ingredient'], ['2', 'cups', 'flour'], ['1', 'cup', 'sugar'], ['3', '', 'eggs'], ['1/2', 'tsp', 'nutmeg'], ['Beat the eggs and the sugar. Fold in the flour and bake at 350 for 40 minutes.']]
    return {
     'word template.dotx': (word(simple('Template Cake')), 'Template Cake'), 'macro template.dotm': (word(simple('Macro Cake')), 'Macro Cake'),
     'table.docx': (word_table('Table Cake', rows('')[2:6], simple('')[-2:]), 'Table Cake'),
     'text box.docx': (word(simple('Boxed Cake'), '<w:p><w:r><w:pict><w:txbxContent>{}</w:txbxContent></w:pict></w:r></w:p>'), 'Boxed Cake'),
     'new word with an old name.doc': (word(simple('Misnamed Cake')), 'Misnamed Cake'), 'web page called word.doc': (web('Webby Cake').encode(), 'Webby Cake'), 'pdf without a name': (lines_pdf(simple('Nameless Cake')), 'Nameless Cake'), 'plain without a name': (s('Endless Cake'), 'Endless Cake'),
     'open template.ott': (zipped({'content.xml': ''.join(f'<text:p>{l}</text:p>' for l in simple('Ott Cake'))}), 'Ott Cake'), 'old open office.sxw': (zipped({'content.xml': ''.join(f'<text:p>{l}</text:p>' for l in simple('Star Cake'))}), 'Star Cake'),
     'flat.fodt': (('<?xml version="1.0"?><office:document xmlns:office="o" xmlns:text="x"><office:body>' + ''.join(f'<text:p>{l}</text:p>' for l in simple('Flat Cake')) + '</office:body></office:document>').encode(), 'Flat Cake'),
     'abi.abw': (('<?xml version="1.0"?><abiword><section>' + ''.join(f'<p>{l}</p>' for l in simple('Abi Cake')) + '</section></abiword>').encode(), 'Abi Cake'),
     'show.pptx': (slides('Slide Cake', simple('')[2:6], simple('')[-2:]), 'Slide Cake'), 'old show.ppt': (old_slides(simple('Projector Cake')), 'Projector Cake'),
     'card.pub': (ole({'Contents': b'\1\2' * 40, 'Quill': '\r'.join(simple('Printshop Cake')).encode('utf-16-le')}), 'Printshop Cake'), 'notebook.one': (b'\xe4\x52\x5c\x7b' + b'\0\1' * 50 + '\n'.join(simple('Notebook Cake')).encode('utf-16-le') + b'\1\2' * 40, 'Notebook Cake'),
     'old sheet.xls': (old_excel([['Sheet Cake'], [2, 'cups', 'flour'], [1, 'cup', 'sugar'], [3, '', 'eggs'], [.5, 'tsp', 'nutmeg'], ['Beat the eggs and the sugar. Fold in the flour and bake at 350 for 40 minutes.']]), 'Sheet Cake'),
     'works sheet.xlr': (old_excel([['Works Cake'], [2, 'cups', 'flour'], [1, 'cup', 'sugar'], [3, '', 'eggs'], [.5, 'tsp', 'nutmeg'], ['Beat the eggs and the sugar. Fold in the flour and bake at 350 for 40 minutes.']]), 'Works Cake'),
     'free sheet.ods': (ods(rows('Calc Cake')), 'Calc Cake'), 'sheet.tsv': ('\n'.join('\t'.join(r) for r in rows('Tab Cake')).encode(), 'Tab Cake'),
     'message.msg': (outlook('Fwd: cake', simple('Outlook Cake')), 'Outlook Cake'), 'with a file.eml': (mail('for you', attach=('cake.docx', word(simple('Attached Cake')))), 'Attached Cake'),
     'Inbox': (mbox(mail('lunch?', 'Are you free on Monday? Bring the boys.'), mail('that cake', '\n'.join(simple('Mailbox Cake')))), 'Mailbox Cake'), 'archive.mbox': (mbox(mail('old cake', '\n'.join(simple('Archive Cake')))), 'Archive Cake'),
     'saved.mht': (saved_page(simple('Saved Cake')), 'Saved Cake'), 'saved.mhtml': (saved_page(simple('Chrome Cake')), 'Chrome Cake'), 'page.xhtml': (web('Strict Cake').encode(), 'Strict Cake'), 'page.shtml': (web('Server Cake').encode(), 'Server Cake'),
     'hidden data.html': (('<html><head><script type="application/ld+json">' + json.dumps({'@graph': [{'@type': 'WebSite', 'name': 'x'}, schema('Hidden Cake')]}) + '</script></head><body><div id="app">Turn on scripts to see this page.</div></body></html>').encode(), 'Hidden Cake'),
     'recipe.json': (json.dumps(schema('Json Cake')).encode(), 'Json Cake'), 'all.paprikarecipes': (zipped({'a.paprikarecipe': paprika('Paprika Cake')}), 'Paprika Cake'), 'one.melarecipe': (json.dumps({'title': 'Mela Cake', 'ingredients': '\n'.join(simple('')[2:6]), 'instructions': '\n'.join(simple('')[-2:]), 'yield': '8'}).encode(), 'Mela Cake'),
     'cake.cook': (b'---\ntitle: Cooklang Cake\nservings: 8\n---\nBeat the @eggs{3} and the @sugar{1%cup}.\n\nFold in the @flour{2%cups} and the @nutmeg{1/2%tsp} and bake in a #pan{} for ~{40%minutes}.\n', 'Cooklang Cake'),
     'cookbook.fdx': (b'<?xml version="1.0"?><fdx source="Living Cookbook" fileversion="1.1"><Recipes><Recipe Name="Living Cake" Servings="8" Source="Orla Finch"><RecipeIngredients><RecipeIngredient Quantity="2" Unit="cups" Ingredient="flour"/><RecipeIngredient Quantity="1" Unit="cup" Ingredient="sugar"/><RecipeIngredient Quantity="3" Unit="" Ingredient="eggs"/><RecipeIngredient Quantity="0.5" Unit="teaspoon" Ingredient="nutmeg"/></RecipeIngredients><RecipeProcedures><RecipeProcedure><ProcedureText>Beat the eggs and the sugar.</ProcedureText></RecipeProcedure><RecipeProcedure><ProcedureText>Fold in the flour and bake.</ProcedureText></RecipeProcedure></RecipeProcedures></Recipe></Recipes></fdx>', 'Living Cake'),
     'export.xml': (b'<?xml version="1.0"?><cookbook><recipe><title>Gourmet Cake</title><servings>8</servings><ingredients><li>2 cups flour</li><li>1 cup sugar</li><li>3 eggs</li><li>1/2 tsp nutmeg</li></ingredients><directions>Beat the eggs and the sugar. Fold in the flour and bake.</directions></recipe></cookbook>', 'Gourmet Cake'),
     'book.epub': (zipped({'mimetype': 'application/epub+zip', 'OEBPS/ch1.xhtml': '<html><body><h1>Foreword</h1><p>Food is love.</p></body></html>', 'OEBPS/ch2.xhtml': web('Reader Cake')}), 'Reader Cake'),
     'printed.xps': (zipped({'Documents/1/Pages/1.fpage': '<FixedPage>' + ''.join(f'<Glyphs OriginX="50" OriginY="{60 + 20 * n}" UnicodeString="{l}"/>' for n, l in enumerate(simple('Printed Cake')) if l) + '</FixedPage>'}), 'Printed Cake'),
     'from a mac.pages': (zipped({'Index/Document.iwa': b'x', 'QuickLook/Preview.pdf': lines_pdf(simple('Mac Cake'))}), 'Mac Cake'),
     'spare copy.bak': (s('Backup Cake'), 'Backup Cake'), 'cake.txt.old': (s('Older Cake'), 'Older Cake'), 'notes.text': (s('Text Cake'), 'Text Cake'), 'notes.asc': (s('Ascii Cake'), 'Ascii Cake'), 'cake.markdown': (s('Marked Cake'), 'Marked Cake'),
     'old mac.txt': (s('Apple Two Cake').replace(b'\r\n', b'\r'), 'Apple Two Cake'), 'dos letters.txt': (s('Dos Cake', '1\xab cups milk').replace(b'\xc2\xab', b'\xab'), 'Dos Cake'), 'two bytes.txt': ('\r\n'.join(simple('Wide Cake')).encode('utf-16-le'), 'Wide Cake'),
     'zip in a zip.zip': (zipped({'more/inside.zip': zipped({'cake.txt': s('Deep Cake')})}), 'Deep Cake'), 'packed.tar.gz': (tar({'home/cake.txt': s('Tar Cake')}), 'Tar Cake'), 'packed.txt.gz': (gzip.compress(s('Gzip Cake')), 'Gzip Cake'),
     'rows.csv': (('Title,Ingredients,Directions,Servings\n"Row Cake","' + '\n'.join(simple('')[2:6]) + '","' + '\n'.join(simple('')[-2:]) + '",8\n"Column Cake","' + '; '.join(simple('')[2:6]) + '","Beat the eggs. Fold in the rest and bake.",6\n').encode(), 'Row Cake'),
    }

# ---- files that are no recipes, however much they talk about cups and mixing
OTHERS = {
 'shopping list.txt': 'Shopping\n\n2 cans beans\n1 lb hamburger\n3 cups yogurt\n1 box cereal\n12 eggs\ntoilet paper\nbatteries\n',
 'receipt.txt': 'VALLEY MARKET\n2 Milk 1 gal 7.98\n1 Bread 2.49\n3 lb Apples 5.67\n1 Dog food 14.99\nSUBTOTAL 31.13\nTAX 1.20\nTOTAL 32.33\nThank you, come again\n',
 'concrete.txt': 'Mixing concrete\n\n1 part cement\n2 parts sand\n3 parts gravel\n1/2 bucket water\n\nMix the dry parts first. Add the water slowly and stir until it holds its shape. Pour in the form and cover for a week.\n',
 'lab.txt': 'Experiment 4\n\nMaterials\n50 ml hydrochloric acid\n10 g zinc\n2 beakers\n\nProcedure\nPour the acid in the beaker. Add the zinc and heat gently. Record the temperature every 2 minutes.\n',
 'pills.txt': 'Medicine\n\n1 tablet morning\n2 tablets evening\n5 ml syrup at bedtime\n\nTake with a glass of water. Call the doctor before you change anything.\n',
 'paint.txt': 'Porch paint\n\n2 gallons white\n1 quart grey\n1 pint thinner\n\nStir the paint well. Pour it in the tray and roll it on. Cover the cans when you are done.\n',
 'letter.txt': 'Dear all,\n\nWe had 2 cups of coffee and a slice of cake at the station. The boys want to bake a pie on Sunday. Bring the tent, the stove and a pan.\n\nLove, Pim\n',
 'menu.txt': 'HARBOR CAFE\n\nSoup of the day 4.50\nChicken pie 11.00\nFish and chips 12.50\nCup of coffee 2.00\nSlice of pie 4.00\n\nWe serve breakfast all day.\n',
 'license.txt': 'Permission is granted to copy, combine, add, remove and cover this work. 2 copies of the notice must be placed in every package. Serve notice by mail.\n' * 6,
 'knitting.txt': 'Baby hat\n\n1 ball wool\n4 needles\n2 buttons\n\nCast on 72 stitches. Knit 2, purl 2 for 10 rows. Place a marker. Fold the brim and cut the yarn.\n',
 'todo.md': '- 2 cans of paint\n- 1 box of screws\n- call Pim\n- cut the grass\n- drain the pool\n',
 'settings.json': '{"name": "mix", "ingredients": 3, "steps": ["cut", "place"], "author": "x"}',
 'data.xml': '<?xml version="1.0"?><project><item name="cup" size="2"/><step>place the cover and remove the old one</step></project>',
 'garden.txt': 'Tomatoes\n\nPlant in May. 2 feet apart. Add 1 cup of fertilizer to 1 gallon of water and pour it on the roots every 2 weeks. Cover the plants when it is cold.\n',
 'soap.log': '10:22 add 2 packages\n10:23 remove 1 package\n10:24 mix level 4\n10:25 heat 3\n' * 20,
 'numbers.csv': 'date,place,amount\n2020-01-02,Head office,20\n2020-01-03,Can factory,35\n',
}
def put(folder, files):
    for n, b in files.items(): folder.mkdir(parents=True, exist_ok=True); (folder / n).write_bytes(b if isinstance(b, bytes) else b.encode())

# ---- two more batches, written after the reader, to see how it does with what it was not made for: the text, the dish, how many ingredients at least
MORE = [
 ('Pear Butter\n\n8 pears; 2 cups sugar; 1 tsp cinnamon; 1/2 cup cider\n\nCook the pears in the cider until soft. Mash, add the rest and simmer until thick.\n', 'Pear Butter', 4),
 ("MOM'S GOULASH -- serves 6\n1# ground beef\n1 med onion\n2 cans tomatoes\n2 C macaroni (cooked)\nsalt + pepper\nBrown beef & onion. Add rest. Simmer 20 min.\n", "Mom's Goulash", 5),
 ('Peach Crumble\n=============\n* 6 peaches\n* 3/4 cup oats\n* 1/2 cup brown sugar\n* 1/4 cup butter\n\n1) Slice peaches into dish.\n2) Rub the rest together, sprinkle on top.\n3) Bake 375F 30 min.\n', 'Peach Crumble', 4),
 ('Cabbage rolls. You need a head of cabbage, 1 lb. of ground pork, 1 cup of rice, 2 cups of tomato juice and an egg. Boil the cabbage till the leaves come off. Mix the pork, rice and egg, roll it in the leaves. Pour the juice over and bake 2 hours at 325.\n', 'Cabbage rolls', 4),
 ('Corn Fritters\n\nCorn, fresh ............ 2 cups\nEggs, beaten ........... 2\nFlour .................. 1/2 cup\nSalt ................... 1/2 tsp\n\nMix. Drop by spoonfuls in hot fat and fry until brown on both sides.\n', 'Corn Fritters', 4),
 ('Molasses Taffy\n\n  2 cups  molasses\n  1 cup   sugar\n  2 T.    butter\n  1/8 t.  soda\n\n Boil molasses, sugar and butter to 260 degrees. Stir in soda.\n Pour on a greased plate. Pull when cool.\n', 'Molasses Taffy', 4),
 ('RECIPE FOR: Dill Bread\nFROM THE KITCHEN OF: Marian Holt\n\n1 pkg yeast\n1/4 c warm water\n1 c cottage cheese\n2 T sugar\n2 1/4 c flour\n\nDissolve yeast in water. Mix all, knead, let rise. Bake 40 min at 350.\n', 'Dill Bread', 5),
 ('Onion Dip (makes 2 cups)\n1 envelope onion soup mix, 1 pint sour cream\nStir together. Chill 2 hours. Serve with chips.\n', 'Onion Dip', 2),
 ('Crockpot Carnitas\n\nPork shoulder (4 lbs)\nOrange juice (1 cup)\nCumin (2 tsp)\nGarlic (4 cloves)\n\nPut it all in the slow cooker on low for 8 hours. Shred and crisp it in a hot pan.\n', 'Crockpot Carnitas', 4),
 ('Blintzes\n\nFOR THE BATTER:\n1 cup flour\n3 eggs\n1 cup milk\nFOR THE FILLING:\n1 lb farmers cheese\n2 tbsp sugar\n\nBlend the batter and let it rest. Fry thin pancakes. Fill, fold, and brown in butter.\n', 'Blintzes', 5),
 ('Lemon ice\n\nJuice of 4 lemons\nRind of 1 lemon\n1 1/2 cups sugar\n1 quart water\n\nBoil the sugar and water 5 minutes. Cool, add juice and rind. Freeze.\n', 'Lemon ice', 4),
 ('Oyster Stew\r\r1 pint oysters\r1 quart milk\r2 tablespoons butter\r\rHeat oysters in butter until the edges curl. Add hot milk. Serve at once.\r', 'Oyster Stew', 3),
 ('Ingredients\n-----------\nFlour, 2 cups\nLard, 2/3 cup\nSalt, 1 teaspoon\nCold water, 5 tablespoons\n\nMethod\n------\nCut the lard into the flour and salt. Add water. Roll out thin.\n', 'Untitled recipe', 4),
 ('Microwave Mug Brownie\n4 Tbsp flour, 4 Tbsp sugar, 2 Tbsp cocoa\n2 Tbsp oil, 2 Tbsp water\nMix in a mug and microwave 1 minute.\n', 'Microwave Mug Brownie', 5),
 ('Gnocchi\n\n1 kg potatoes\n300g flour\n1 egg\nsalt\n\nBoil the potatoes, mash them, knead with flour, egg and salt. Roll, cut, and cook in salted water until they float.\n', 'Gnocchi', 3),
 ('Köttbullar\n\nIngredienser\n500 g köttfärs\n1 dl ströbröd\n2 dl mjölk\n1 tsk salt\n1 ägg\n\nGör så här\nBlanda allt. Rulla små bollar och stek dem i smör.\n', 'Köttbullar', 5),
 ('Date: 3/4/98\nTo: Pim\nFrom: Marian\nSubject: Fig Bars\n\n1 lb figs\n1 cup sugar\n1 cup water\n2 cups oats\n1 3/4 cups flour\n\nCook figs, sugar and water till thick. Mix the oats and flour, press half in a pan, spread figs, cover with the rest. Bake 30 min 350.\n', 'Fig Bars', 5),
 ('Hot Cocoa Mix\n\nmix together:\n2 cups dry milk\n1 cup cocoa\n1 cup sugar\npinch salt\n\nto use: put 1/4 cup in a mug, fill up with hot water, stir\n', 'Hot Cocoa Mix', 4),
 ('Venison Jerky\n\n3 lbs. venison\n\nMarinade\n1/2 c. soy sauce\n1/4 c. worcestershire\n1 tsp. garlic powder\n1 tsp. pepper\n\nSlice meat thin across the grain. Soak overnight. Dry in oven at 160 with the door open 6 hours.\n', 'Venison Jerky', 5),
 ('1 can cream of chicken soup\n1 can green beans\n1 cup french fried onions\n\nmix soup and beans, top w/ onions, bake 350 30 min\n', 'Untitled recipe', 3),
 ('Turnip Mash\n\n3 lbs turnips (peeled)\nknob of butter\nsplash of cream\nnutmeg to taste\n\nBoil turnips till soft, drain, mash with everything else.\n', 'Turnip Mash', 1),
 ('Spiced Nuts\nMakes about 4 cups.\n1 lb. mixed nuts, 1 egg white, 1/2 c. sugar, 1 tsp. salt, 1 tsp. cinnamon\nBeat egg white till frothy, toss with nuts, then sugar and spices. Bake at 300, stirring often, 45 min.\n', 'Spiced Nuts', 5),
 ('Zucchini Relish\n\nGrind:\n10 cups zucchini\n4 cups onions\n5 tbsp salt\nLet stand overnight. Rinse and drain.\nAdd:\n2 1/4 cups vinegar\n6 cups sugar\n1 tbsp nutmeg\nCook 30 min. Seal in jars.\n', 'Zucchini Relish', 6),
 ('Split Pea\n\npeas 1 lb\nham bone 1\ncarrots 3\nonion 1 large\nwater 2 qt\n\nSimmer all of it 3 hours.  Take out the bone, put the meat back in, season.\n', 'Split Pea', 4),
 ('PEANUT BUTTER FUDGE----------------\n\n   3 c. white sugar            1 c. evaporated milk\n   1/2 c. butter               12 oz. peanut butter\n   7 oz. marshmallow creme     1 tsp. vanilla\n\n   Boil sugar, milk and butter 5 minutes, stirring. Remove from\nheat, stir in the rest. Pour in a buttered pan.\n', 'Peanut Butter Fudge', 6),
 ('Tortilla de patatas\n\nINGREDIENTES:\n- 4 patatas\n- 6 huevos\n- 1 cebolla\n- Sal\n- 1/2 taza de aceite\n\nPREPARACIÓN:\nFreír las patatas con la cebolla. Batir los huevos, mezclar y cuajar por los dos lados.\n', 'Tortilla de patatas', 4),
 ('Sun Tea\n\n8 tea bags\n1 gallon cold water\n\nPut the bags and the water in a jar. Leave it in the sun for 4 hours. Serve over ice.\n', 'Sun Tea', 2),
 ('Recipe: Beer Batter\nServes: 4\nTime: 20 minutes\nIngredients: 1 cup flour; 1 bottle beer; 1 tsp salt\nPreparation: Whisk until smooth. Dip the fish and fry it.\n', 'Beer Batter', 3),
 ('QUICK PICKLES\n\ncucumbers, sliced\nvinegar\nsugar\ndill\n\nHeat equal parts vinegar and water with a spoon of sugar. Pour over cucumbers and dill. Chill a day.\n', 'QUICK PICKLES', 3),
 ('To make noodles: take 2 cups of flour, 3 eggs, a teaspoon of salt and two tablespoons of water. Knead it, let it rest, roll it thin and cut it. Boil 3 minutes.\n', 'Noodles', 4),
 ('Pot Roast\n1 chuck roast (3-4 lbs)\n1 can (10 oz) mushroom soup\n1 envelope onion soup mix\n4-5 potatoes\n6 carrots\nPut roast in pan. Spread soup over. Sprinkle w/ onion mix. Cover. 325 for 3 hrs. Add veg last hour.\n', 'Pot Roast', 5),
 ('Haferkekse\nZutaten: 250 g Haferflocken, 125 g Butter, 100 g Zucker, 1 Ei, 1 TL Backpulver\nZubereitung: Butter schmelzen, alles verrühren, kleine Häufchen aufs Blech setzen und 12 Minuten bei 180 Grad backen.\n', 'Haferkekse', 5),
]
NOT_FOOD = [
 'Trip list\n\n2 tents\n4 sleeping bags\n1 stove\n1 cooler\n6 cups\n\nPack the car on Friday. Place the cooler on top and cover it.\n',
 'HOW TO CLEAN BRASS\n\n1 cup vinegar\n2 tbsp salt\n\nMix and spread it on the brass. Rinse, dry and polish.\n',
 'Meeting notes\n- 3 new hires\n- 2 packages came from the head office\n- cut the budget by 5 g\n- add one more server\n',
 'Name,Qty,Unit\nBolts,20,box\nPipe,3,ft\nTape,2,roll\n',
 'Cat feeding\n\n1/2 cup dry food morning\n1 can wet food evening\nfresh water\n\nCover the can and place it in the fridge.\n',
 'We ate at the harbor. I had 2 cups of chowder, 1 pound of shrimp and 3 slices of bread, and Pim cut the cake. We should cook more at home.\n',
 'Shampoo for dogs\n\n1 cup water\n1/2 cup vinegar\n1/4 cup dish detergent\n\nMix and pour in a spray bottle.\n',
 'Homework\n\n1. Read 2 pages\n2. Cut 3 pieces of paper\n3. Add 4 cups to the picture\n4. Cover the box\n',
 'Parts for the shelf: 4 boards, 12 screws, 1 can varnish and 2 sheets of sandpaper. Cut the boards, sand them and brush on the varnish. Dry 1 day.\n',
 'Prices per pound: ham 3 lb 12.00, turkey 2 lb 9.50, bread 1.25. Orders over 4 lb get a free pie. Place your order by Friday and we will cut and wrap it.\n',
 'Grandpa told me that he drank 3 cups of coffee, 2 quarts of milk and 1 pint of cream in one day. We laughed. Then we had to cook and serve everyone.\n',
 'Science fair volcano\n\n1/2 cup vinegar\n2 tbsp baking soda\nred color\n\nPour the vinegar in the cone and add the soda. Stand back.\n',
]

def packed_tiff(how, w=320, h=320):
    """A page with a dark corner at the top left and one at the bottom right, packed the way a scanner or a fax does it."""
    import zlib
    dark = lambda x, y: (x < w // 2) == (y < h // 2); two = how in (2, 4); B = lambda bits: bytes(int(bits[i:i + 8].ljust(8, '0'), 2) for i in range(0, len(bits), 8))
    if two:                                                # one bit for a dot. The codes for 160 dots of white and of black.
        white = {64: '11011', 128: '10010', 32: '00011011', 0: '00110101'}; black = {64: '0000001111', 128: '000011001000', 32: '000001101010', 0: '0000110111'}; run = lambda n, T: (T[128] if n >= 128 else '') + T[n - 128 if n >= 128 else n]; rows = []
        for y in range(h):
            a = [run(0, white) + run(160, black), run(160, white)] if y < h // 2 else [run(160, white), run(160, black)]
            if how == 2: x = ''.join(a) if y >= h // 2 else a[0] + a[1]; rows.append(x.ljust(-(-len(x) // 8) * 8, '0'))
            elif y == 0: rows.append('001' + run(0, white) + run(160, black) + '1')
            elif y == h // 2: rows.append('001' + run(160, white) + run(160, black))
            else: rows.append('111' if y < h // 2 else '11')
        d = B(''.join(rows)) + (B('000000000001' * 2) if how == 4 else b'')
    else:
        d = b''.join(bytes(30 if dark(x, y) else 220 for x in range(w)) for y in range(h))
        if how == 8: d = zlib.compress(d)
        elif how == 32773: d = b''.join(bytes([257 - 128, c1]) + bytes([257 - 32, c1]) + bytes([257 - 128, c2]) + bytes([257 - 32, c2]) for y in range(h) for c1, c2 in [((30, 220) if y < h // 2 else (220, 30))])
        else:                                              # LZW that never makes a long word: it starts anew before the table grows
            bits = ''
            for i in range(0, len(d), 200): bits += f'{256:09b}' + ''.join(f'{c:09b}' for c in d[i:i + 200])
            d = B(bits + f'{257:09b}')
    T = [(256, 4, 1, w), (257, 4, 1, h), (258, 3, 1, 1 if two else 8), (259, 3, 1, how), (262, 3, 1, 0 if two else 1), (273, 4, 1, 8), (277, 3, 1, 1), (278, 4, 1, h), (279, 4, 1, len(d))]
    return b'II*\0' + struct.pack('<I', 8 + len(d)) + d + struct.pack('<H', len(T)) + b''.join(struct.pack('<HHII', *t) for t in T) + b'\0' * 4
def pixels(png):
    """Width, height and the rows of a PNG that Recipe Box drew."""
    import zlib
    w, h = struct.unpack('>II', png[16:24]); d = b''; at = 8
    while at < len(png): n = struct.unpack('>I', png[at:at + 4])[0]; d += png[at + 8:at + 8 + n] if png[at + 4:at + 8] == b'IDAT' else b''; at += 12 + n
    d = zlib.decompress(d); z = len(d) // h; return w, h, [d[y * z + 1:(y + 1) * z] for y in range(h)]
